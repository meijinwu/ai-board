import json

from ai_board.cli import app


def test_init_creates_run(runner, idea, ws, rundir):
    r = runner.invoke(app, ["init", str(idea)])
    assert r.exit_code == 0, r.output
    d = rundir()
    assert (d / "state.json").exists()
    st = json.loads((d / "state.json").read_text(encoding="utf-8"))
    assert st["state"] == "DRAFT"
    assert st["rounds"] == 1
    assert (d / "idea.md").read_text(encoding="utf-8") == idea.read_text(encoding="utf-8")
    assert (d / "prompts" / "task_prompt.md").exists()
    assert (d / "prompts" / "seats" / "product.md").exists()
    assert (d / "prompts" / "debate" / "round-01.md").exists()
    # CURRENT 指向该 run
    assert (ws / "runs" / "CURRENT").read_text(encoding="utf-8").strip() == st["run_id"]


def test_init_missing_idea(runner, ws):
    r = runner.invoke(app, ["init", "nope.md"])
    assert r.exit_code == 2


def test_no_tmp_leftover(runner, idea, rundir):
    runner.invoke(app, ["init", str(idea)])
    leftovers = list(rundir().rglob(".tmp-*"))
    assert leftovers == []


def test_runid_collision(runner, idea, ws):
    assert runner.invoke(app, ["init", str(idea)]).exit_code == 0
    assert runner.invoke(app, ["init", str(idea)]).exit_code == 0
    ids = sorted(p.name for p in (ws / "runs").iterdir() if p.is_dir())
    assert len(ids) == 2
    assert any(i.endswith("-02") for i in ids)
