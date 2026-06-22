import json

from ai_board.cli import app


def _write_state(rundir, obj_or_text):
    p = rundir() / "state.json"
    if isinstance(obj_or_text, str):
        p.write_text(obj_or_text, encoding="utf-8")
    else:
        p.write_text(json.dumps(obj_or_text, ensure_ascii=False), encoding="utf-8")


def _valid(rundir):
    return json.loads((rundir() / "state.json").read_text(encoding="utf-8"))


def test_bad_json(runner, idea, rundir):
    runner.invoke(app, ["init", str(idea)])
    _write_state(rundir, "{ not json")
    assert runner.invoke(app, ["status"]).exit_code == 1


def test_unknown_schema_version(runner, idea, rundir):
    runner.invoke(app, ["init", str(idea)])
    st = _valid(rundir)
    st["schema_version"] = 2
    _write_state(rundir, st)
    assert runner.invoke(app, ["status"]).exit_code == 1


def test_illegal_state(runner, idea, rundir):
    runner.invoke(app, ["init", str(idea)])
    st = _valid(rundir)
    st["state"] = "WAT"
    _write_state(rundir, st)
    assert runner.invoke(app, ["status"]).exit_code == 1


def test_run_id_mismatch(runner, idea, rundir):
    runner.invoke(app, ["init", str(idea)])
    st = _valid(rundir)
    st["run_id"] = "different"
    _write_state(rundir, st)
    assert runner.invoke(app, ["status"]).exit_code == 1


def test_unknown_field(runner, idea, rundir):
    runner.invoke(app, ["init", str(idea)])
    st = _valid(rundir)
    st["extra"] = 1
    _write_state(rundir, st)
    assert runner.invoke(app, ["status"]).exit_code == 1


def test_current_points_nowhere(runner, idea, ws):
    runner.invoke(app, ["init", str(idea)])
    (ws / "runs" / "CURRENT").write_text("2000-01-01-ghost\n", encoding="utf-8")
    assert runner.invoke(app, ["status"]).exit_code == 2
