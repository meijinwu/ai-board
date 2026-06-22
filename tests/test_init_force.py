from ai_board.cli import app
from tests.conftest import make_decided_run


def test_force_rerenders_and_preserves(runner, idea, current, rundir):
    runner.invoke(app, ["init", str(idea)])
    run_id = current()
    d = rundir()
    (d / "spec.md").write_text("HUMAN SPEC", encoding="utf-8")  # 人工成果
    (d / "prompts" / "seats" / "product.md").write_text("STALE", encoding="utf-8")
    r = runner.invoke(app, ["init", str(idea), "--force", "--run", run_id])
    assert r.exit_code == 0, r.output
    assert (d / "spec.md").read_text(encoding="utf-8") == "HUMAN SPEC"  # 保留
    assert "STALE" not in (d / "prompts" / "seats" / "product.md").read_text(encoding="utf-8")  # 覆盖


def test_force_idea_mismatch(runner, idea, ws, current):
    runner.invoke(app, ["init", str(idea)])
    run_id = current()
    other = ws / "other.md"
    other.write_text("完全不同的想法内容\n", encoding="utf-8")
    r = runner.invoke(app, ["init", str(other), "--force", "--run", run_id])
    assert r.exit_code == 2


def test_force_nonexistent_run(runner, idea):
    r = runner.invoke(app, ["init", str(idea), "--force", "--run", "2000-01-01-nope"])
    assert r.exit_code == 2


def test_force_rejected_when_not_draft(runner, idea, current):
    make_decided_run(runner, idea)
    run_id = current()
    r = runner.invoke(app, ["init", str(idea), "--force", "--run", run_id])
    assert r.exit_code == 3
