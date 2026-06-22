import json

from ai_board.cli import app
from tests.conftest import make_decided_run


def _state(rundir):
    return json.loads((rundir() / "state.json").read_text(encoding="utf-8"))["state"]


def test_export_requires_confirm_content(runner, idea):
    make_decided_run(runner, idea)
    assert runner.invoke(app, ["export"]).exit_code == 2


def test_export_success(runner, idea, rundir):
    make_decided_run(runner, idea)
    r = runner.invoke(app, ["export", "--confirm-content"])
    assert r.exit_code == 0, r.output
    d = rundir()
    assert (d / "export" / "bundle-claude.md").exists()
    assert (d / "export" / "bundle-codex.md").exists()
    assert (d / "export" / "decisions.md").exists()
    assert _state(rundir) == "EXPORTED"


def test_reexport_without_force(runner, idea):
    make_decided_run(runner, idea)
    runner.invoke(app, ["export", "--confirm-content"])
    assert runner.invoke(app, ["export", "--confirm-content"]).exit_code == 3


def test_reexport_with_force(runner, idea, rundir):
    make_decided_run(runner, idea)
    runner.invoke(app, ["export", "--confirm-content"])
    r = runner.invoke(app, ["export", "--confirm-content", "--force"])
    assert r.exit_code == 0, r.output
    assert _state(rundir) == "EXPORTED"


def test_export_blocked_in_draft(runner, idea):
    runner.invoke(app, ["init", str(idea)])
    assert runner.invoke(app, ["export", "--confirm-content"]).exit_code == 3
