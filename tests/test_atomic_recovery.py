import json

from ai_board import runs, workflow
from ai_board.cli import app
from tests.conftest import make_decided_run


def test_export_force_failure_preserves_original(runner, idea, rundir, monkeypatch):
    make_decided_run(runner, idea)
    assert runner.invoke(app, ["export", "--confirm-content"]).exit_code == 0
    original = (rundir() / "export" / "bundle-claude.md").read_text(encoding="utf-8")

    # 让重建在写 staging 阶段失败（swap 之前）
    def boom(*a, **k):
        raise RuntimeError("render failed")

    monkeypatch.setattr(workflow.render, "render_export_bundle", boom)
    r = runner.invoke(app, ["export", "--confirm-content", "--force"])
    assert r.exit_code != 0
    # 原 export 仍在且内容未变
    assert (rundir() / "export" / "bundle-claude.md").read_text(encoding="utf-8") == original
    # 状态仍是 EXPORTED（未被破坏）
    st = json.loads((rundir() / "state.json").read_text(encoding="utf-8"))
    assert st["state"] == "EXPORTED"


def test_failed_export_leaves_no_stray_tmp(runner, idea, rundir, monkeypatch):
    make_decided_run(runner, idea)

    def boom(*a, **k):
        raise RuntimeError("render failed")

    monkeypatch.setattr(workflow.render, "render_export_bundle", boom)
    runner.invoke(app, ["export", "--confirm-content"])
    # staging 与最终 export 都不应留下半成品
    assert not (rundir() / "export.tmp").exists()
    assert not (rundir() / "export").exists()


def test_round_state_failure_removes_new_round(runner, idea, rundir, monkeypatch):
    assert runner.invoke(app, ["init", str(idea)]).exit_code == 0

    def boom(*args, **kwargs):
        raise RuntimeError("state write failed")

    monkeypatch.setattr(runs, "write_state", boom)
    result = runner.invoke(app, ["round", "new"])
    assert result.exit_code != 0
    assert not (rundir() / "prompts" / "debate" / "round-02.md").exists()
    state = json.loads((rundir() / "state.json").read_text(encoding="utf-8"))
    assert state["rounds"] == 1


def test_init_failure_cleans_partial_run_and_preserves_current(runner, idea, ws, monkeypatch):
    original = runs.write_current
    original("existing-run")

    def boom(*args, **kwargs):
        raise RuntimeError("render failed")

    monkeypatch.setattr(runs.render, "render_spec", boom)
    result = runner.invoke(app, ["init", str(idea)])
    assert result.exit_code != 0
    assert (ws / "runs" / "CURRENT").read_text(encoding="utf-8").strip() == "existing-run"
    assert [p for p in (ws / "runs").iterdir() if p.is_dir()] == []


def test_current_write_failure_cleans_completed_run(runner, idea, ws, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("current write failed")

    monkeypatch.setattr(runs, "write_current", boom)
    result = runner.invoke(app, ["init", str(idea)])
    assert result.exit_code != 0
    assert not (ws / "runs" / "CURRENT").exists()
    assert [p for p in (ws / "runs").iterdir() if p.is_dir()] == []
