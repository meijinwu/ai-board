import json

from ai_board.cli import app


def _records(rundir):
    lines = (rundir() / "decisions.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(x) for x in lines if x.strip()]


def test_auto_id_and_defaults(runner, idea, rundir):
    runner.invoke(app, ["init", str(idea)])
    assert runner.invoke(app, ["decision", "add", "--decision", "A", "--decided-by", "human"]).exit_code == 0
    assert runner.invoke(app, ["decision", "add", "--decision", "B", "--decided-by", "human"]).exit_code == 0
    recs = _records(rundir)
    assert [r["id"] for r in recs] == ["D1", "D2"]
    assert recs[0]["status"] == "accepted"          # 默认 accepted
    assert recs[0]["decided_by"] == "human"
    assert recs[0]["timestamp"]                       # CLI 自动生成


def test_explicit_id(runner, idea, rundir):
    runner.invoke(app, ["init", str(idea)])
    runner.invoke(app, ["decision", "add", "--decision", "A", "--decided-by", "h", "--id", "D5"])
    assert _records(rundir)[0]["id"] == "D5"


def test_missing_required_option(runner, idea):
    runner.invoke(app, ["init", str(idea)])
    assert runner.invoke(app, ["decision", "add", "--decided-by", "h"]).exit_code == 2


def test_duplicate_id(runner, idea):
    runner.invoke(app, ["init", str(idea)])
    runner.invoke(app, ["decision", "add", "--decision", "A", "--decided-by", "h", "--id", "D1"])
    r = runner.invoke(app, ["decision", "add", "--decision", "B", "--decided-by", "h", "--id", "D1"])
    assert r.exit_code == 4


def test_bad_id_formats(runner, idea):
    runner.invoke(app, ["init", str(idea)])
    for bad in ("D0", "D01", "X1"):
        r = runner.invoke(app, ["decision", "add", "--decision", "A", "--decided-by", "h", "--id", bad])
        assert r.exit_code == 4, bad


def test_write_superseded_rejected(runner, idea):
    runner.invoke(app, ["init", str(idea)])
    r = runner.invoke(app, ["decision", "add", "--decision", "A", "--decided-by", "h", "--status", "superseded"])
    assert r.exit_code == 4


def test_add_requires_draft(runner, idea, current):
    from tests.conftest import make_decided_run

    make_decided_run(runner, idea)
    r = runner.invoke(app, ["decision", "add", "--decision", "X", "--decided-by", "h"])
    assert r.exit_code == 3
