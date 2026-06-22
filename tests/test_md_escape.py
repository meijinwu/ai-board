from ai_board.cli import app


def test_pipe_and_newline_escaped(runner, idea, rundir):
    runner.invoke(app, ["init", str(idea)])
    runner.invoke(
        app,
        ["decision", "add", "--decision", "a|b\nc", "--decided-by", "human", "--rationale", "x|y"],
    )
    out = runner.invoke(app, ["decision", "list"]).output
    assert "a\\|b<br>c" in out
    assert "x\\|y" in out
    # 派生表写入了 decisions.md
    md = (rundir() / "decisions.md").read_text(encoding="utf-8")
    assert "a\\|b<br>c" in md
