import os

from ai_board.cli import app


def test_no_current_no_run(runner, ws):
    # 全新工作目录，无 init、无 CURRENT
    assert runner.invoke(app, ["status"]).exit_code == 2


def test_run_overrides_current(runner, idea, ws):
    r1 = runner.invoke(app, ["init", str(idea)])
    first = (ws / "runs" / "CURRENT").read_text(encoding="utf-8").strip()
    runner.invoke(app, ["init", str(idea)])  # 第二次 → CURRENT 指向 -02
    # 用 --run 指回第一个
    r = runner.invoke(app, ["status", "--run", first])
    assert r.exit_code == 0
    assert first in r.output


def test_path_escape_rejected(runner, idea):
    runner.invoke(app, ["init", str(idea)])
    for bad in ["../etc", "/abs/path", "a/b", ".."]:
        assert runner.invoke(app, ["status", "--run", bad]).exit_code == 2, bad


def test_symlink_escape_rejected(runner, idea, ws, tmp_path):
    runner.invoke(app, ["init", str(idea)])
    outside = tmp_path.parent / "outside_target"
    outside.mkdir(exist_ok=True)
    link = ws / "runs" / "evil"
    os.symlink(outside, link)
    assert runner.invoke(app, ["status", "--run", "evil"]).exit_code == 2
