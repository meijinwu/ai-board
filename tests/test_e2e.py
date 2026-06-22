import json

from ai_board.cli import app


def test_full_loop_no_external_calls(runner, idea, rundir, monkeypatch):
    # 禁止任何网络/子进程调用：若 CLI 尝试外部调用则立即失败
    import socket
    import subprocess

    def no_net(*a, **k):
        raise AssertionError("不允许网络调用")

    def no_proc(*a, **k):
        raise AssertionError("不允许子进程调用")

    monkeypatch.setattr(socket, "socket", no_net)
    monkeypatch.setattr(subprocess, "Popen", no_proc)
    monkeypatch.setattr(subprocess, "run", no_proc)

    assert runner.invoke(app, ["init", str(idea)]).exit_code == 0
    assert runner.invoke(app, ["round", "new"]).exit_code == 0
    assert runner.invoke(
        app, ["decision", "add", "--decision", "做 Chrome 插件", "--decided-by", "human"]
    ).exit_code == 0
    assert runner.invoke(app, ["decision", "finalize", "--confirm"]).exit_code == 0
    assert runner.invoke(app, ["export", "--confirm-content"]).exit_code == 0

    d = rundir()
    st = json.loads((d / "state.json").read_text(encoding="utf-8"))
    assert st["state"] == "EXPORTED"
    assert st["rounds"] == 2
    assert (d / "prompts" / "debate" / "round-02.md").exists()
    assert (d / "export" / "bundle-codex.md").exists()


def test_round_new_requires_draft(runner, idea):
    from tests.conftest import make_decided_run

    make_decided_run(runner, idea)
    assert runner.invoke(app, ["round", "new"]).exit_code == 3


def test_round_conflict(runner, idea, rundir):
    runner.invoke(app, ["init", str(idea)])
    # 预先占位 round-02.md，制造计数与文件漂移
    (rundir() / "prompts" / "debate" / "round-02.md").write_text("x", encoding="utf-8")
    assert runner.invoke(app, ["round", "new"]).exit_code == 1
