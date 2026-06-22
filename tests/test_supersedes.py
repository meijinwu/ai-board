from ai_board.cli import app


def _add(runner, **kw):
    args = ["decision", "add", "--decision", kw.get("decision", "X"), "--decided-by", "h"]
    if "status" in kw:
        args += ["--status", kw["status"]]
    if "id" in kw:
        args += ["--id", kw["id"]]
    if "supersedes" in kw:
        args += ["--supersedes", kw["supersedes"]]
    return runner.invoke(app, args)


def test_valid_supersede_derives_superseded(runner, idea, rundir):
    runner.invoke(app, ["init", str(idea)])
    assert _add(runner, id="D1").exit_code == 0
    assert _add(runner, id="D2", supersedes="D1").exit_code == 0
    md = runner.invoke(app, ["decision", "list"]).output
    # D1 行被派生为 superseded
    d1_line = [ln for ln in md.splitlines() if ln.startswith("| D1 ")][0]
    assert "superseded" in d1_line


def test_open_with_supersedes_rejected(runner, idea):
    runner.invoke(app, ["init", str(idea)])
    _add(runner, id="D1")
    r = _add(runner, id="D2", status="open", supersedes="D1")
    assert r.exit_code == 4


def test_supersede_nonexistent(runner, idea):
    runner.invoke(app, ["init", str(idea)])
    assert _add(runner, id="D1", supersedes="D99").exit_code == 4


def test_double_supersede_same_target(runner, idea):
    runner.invoke(app, ["init", str(idea)])
    _add(runner, id="D1")
    _add(runner, id="D2", supersedes="D1")
    assert _add(runner, id="D3", supersedes="D1").exit_code == 4


def test_self_supersede(runner, idea):
    runner.invoke(app, ["init", str(idea)])
    assert _add(runner, id="D1", supersedes="D1").exit_code == 4
