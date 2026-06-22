"""共享 fixtures：CliRunner + 隔离工作目录（runs/ 落在 tmp cwd）。"""

from __future__ import annotations

import pytest
from typer.testing import CliRunner

from ai_board.cli import app


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


@pytest.fixture
def ws(tmp_path, monkeypatch):
    """切到隔离工作目录；runs/ 即落在此处。"""
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture
def idea(ws):
    p = ws / "idea.md"
    p.write_text("# 想法\n做一个 AI 工具快捷键聚合插件\n", encoding="utf-8")
    return p


@pytest.fixture
def current(ws):
    def _current() -> str:
        return (ws / "runs" / "CURRENT").read_text(encoding="utf-8").strip()

    return _current


@pytest.fixture
def rundir(ws, current):
    def _rundir():
        return ws / "runs" / _current_value()

    def _current_value():
        return (ws / "runs" / "CURRENT").read_text(encoding="utf-8").strip()

    return _rundir


def make_decided_run(runner, idea):
    """init → 加一条 accepted 决策 → finalize，返回 run 处于 DECIDED。"""
    assert runner.invoke(app, ["init", str(idea)]).exit_code == 0
    assert runner.invoke(
        app, ["decision", "add", "--decision", "做 Chrome 插件", "--decided-by", "human"]
    ).exit_code == 0
    assert runner.invoke(app, ["decision", "finalize", "--confirm"]).exit_code == 0
