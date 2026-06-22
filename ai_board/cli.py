"""typer 入口：init / status / round / decision / export（恰 5 个顶层命令）。

CLI 全程无网络/模型/DB 调用，只做 run 管理、决策台账、模板渲染。
"""

from __future__ import annotations

import functools
from pathlib import Path
from typing import Optional

import typer

from . import decisions, runs, workflow
from .errors import AiBoardError

app = typer.Typer(add_completion=False, help="AI Board — 本地脚手架 + 决策台账 CLI")
round_app = typer.Typer(help="辩论轮次")
decision_app = typer.Typer(help="决策台账")
app.add_typer(round_app, name="round")
app.add_typer(decision_app, name="decision")


def guarded(fn):
    """捕获 AiBoardError，打到 stderr 并以其退出码退出。"""

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except AiBoardError as e:
            typer.echo(f"[ai-board] 错误: {e.message}", err=True)
            raise typer.Exit(e.code)

    return wrapper


_NEXT = {
    "DRAFT": "下一步：贴 prompts/ 跑辩论并写 spec.md/tasks.md → ai-board decision add → ai-board decision finalize --confirm",
    "DECIDED": "下一步：ai-board export --confirm-content",
    "EXPORTED": "已导出：见 export/ 下的 bundle-claude.md / bundle-codex.md / decisions.md",
}


@app.command()
@guarded
def init(
    idea: Path = typer.Argument(..., help="想法文件路径"),
    force: bool = typer.Option(False, "--force", help="重渲染已有 DRAFT run"),
    run: Optional[str] = typer.Option(None, "--run", help="--force 时精确指定 run ID"),
):
    """从想法初始化 run（同日同名自动 -02/-03）。"""
    run_id = runs.init_run(idea, force=force, run_opt=run)
    typer.echo(f"已初始化 run: {run_id}（state=DRAFT）")


@app.command()
@guarded
def status(run: Optional[str] = typer.Option(None, "--run", help="run ID")):
    """打印当前 run 状态与下一步。"""
    run_id = runs.resolve_run_id(run)
    st = runs.read_state(run_id)
    typer.echo(f"run_id: {st['run_id']}")
    typer.echo(f"state : {st['state']}")
    typer.echo(f"rounds: {st['rounds']}")
    typer.echo(_NEXT.get(st["state"], ""))


@app.command()
@guarded
def export(
    confirm_content: bool = typer.Option(False, "--confirm-content", help="确认已检查 spec/tasks"),
    run: Optional[str] = typer.Option(None, "--run", help="run ID"),
    force: bool = typer.Option(False, "--force", help="EXPORTED 时重建 export/"),
):
    """打包 spec + 决策 + tasks 为执行 bundle。"""
    run_id = runs.resolve_run_id(run)
    workflow.export(run_id, confirm_content=confirm_content, force=force)
    typer.echo(f"已导出 run: {run_id}（state=EXPORTED）")


@round_app.command("new")
@guarded
def round_new(run: Optional[str] = typer.Option(None, "--run", help="run ID")):
    """生成下一辩论轮次 prompt。"""
    run_id = runs.resolve_run_id(run)
    nn = workflow.round_new(run_id)
    typer.echo(f"已生成 round-{nn:02d}.md（rounds={nn}）")


@decision_app.command("add")
@guarded
def decision_add(
    decision: str = typer.Option(..., "--decision", help="决策内容"),
    decided_by: str = typer.Option(..., "--decided-by", help="谁拍的"),
    status: str = typer.Option("accepted", "--status", help="open / accepted"),
    id: Optional[str] = typer.Option(None, "--id", help="显式 D<n>，缺省自动分配"),
    supersedes: Optional[str] = typer.Option(None, "--supersedes", help="更正引用的旧决策 id"),
    rationale: Optional[str] = typer.Option(None, "--rationale", help="理由"),
    run: Optional[str] = typer.Option(None, "--run", help="run ID"),
):
    """追加一条结构化决策（自动 Dn/timestamp，结构校验）。"""
    run_id = runs.resolve_run_id(run)
    st = runs.read_state(run_id)
    if st["state"] != "DRAFT":
        from .errors import state_error

        raise state_error(f"decision add 仅允许 DRAFT，当前: {st['state']}")
    rec = decisions.add_decision(
        run_id, decision=decision, decided_by=decided_by, status=status,
        id_opt=id, supersedes=supersedes, rationale=rationale,
    )
    typer.echo(f"已记录决策: {rec['id']}（status={rec['status']}）")


@decision_app.command("list")
@guarded
def decision_list(run: Optional[str] = typer.Option(None, "--run", help="run ID")):
    """渲染决策台账（派生 superseded、Markdown 转义）。"""
    run_id = runs.resolve_run_id(run)
    decisions.write_decisions_md(run_id)
    typer.echo(decisions.render_md(run_id))


@decision_app.command("finalize")
@guarded
def decision_finalize(
    confirm: bool = typer.Option(False, "--confirm", help="显式拍板确认"),
    run: Optional[str] = typer.Option(None, "--run", help="run ID"),
):
    """显式 DRAFT→DECIDED（需 --confirm 与 ≥1 生效 accepted 决策）。"""
    run_id = runs.resolve_run_id(run)
    workflow.finalize(run_id, confirm=confirm)
    typer.echo(f"已拍板 run: {run_id}（state=DECIDED）")


if __name__ == "__main__":
    app()
