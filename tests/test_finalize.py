import json

from ai_board.cli import app


def _state(rundir):
    return json.loads((rundir() / "state.json").read_text(encoding="utf-8"))["state"]


def test_finalize_without_confirm(runner, idea):
    runner.invoke(app, ["init", str(idea)])
    assert runner.invoke(app, ["decision", "finalize"]).exit_code == 2


def test_finalize_without_accepted(runner, idea):
    runner.invoke(app, ["init", str(idea)])
    assert runner.invoke(app, ["decision", "finalize", "--confirm"]).exit_code == 3


def test_finalize_open_only_insufficient(runner, idea):
    runner.invoke(app, ["init", str(idea)])
    runner.invoke(app, ["decision", "add", "--decision", "A", "--decided-by", "h", "--status", "open"])
    assert runner.invoke(app, ["decision", "finalize", "--confirm"]).exit_code == 3


def test_finalize_success(runner, idea, rundir):
    runner.invoke(app, ["init", str(idea)])
    runner.invoke(app, ["decision", "add", "--decision", "A", "--decided-by", "h"])
    assert runner.invoke(app, ["decision", "finalize", "--confirm"]).exit_code == 0
    assert _state(rundir) == "DECIDED"
