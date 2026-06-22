"""状态推进命令：round new / decision finalize / export。

守卫与退出码见 docs/blueprint/03_AGENT_WORKFLOW.md 权威表。
"""

from __future__ import annotations

import shutil

from . import decisions, render, runs
from .atomic import swap_dir, write_atomic
from .errors import general_error, input_error, state_error


def round_new(run_id: str) -> int:
    st = runs.read_state(run_id)
    if st["state"] != "DRAFT":
        raise state_error(f"round new 仅允许 DRAFT，当前: {st['state']}")
    nn = st["rounds"] + 1
    target = runs.run_dir(run_id) / "prompts" / "debate" / f"round-{nn:02d}.md"
    if target.exists():
        raise general_error(f"目标 round 文件已存在（计数与文件漂移）: {target.name}")
    idea_text = (runs.run_dir(run_id) / "idea.md").read_text(encoding="utf-8")
    write_atomic(target, render.render_round(idea_text, nn))  # 先安全写文件
    st["rounds"] = nn
    try:
        runs.write_state(run_id, st)  # 再原子更新计数
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    return nn


def finalize(run_id: str, confirm: bool) -> None:
    if not confirm:
        raise input_error("decision finalize 需要 --confirm")
    st = runs.read_state(run_id)
    if st["state"] != "DRAFT":
        raise state_error(f"finalize 仅允许 DRAFT，当前: {st['state']}")
    records = decisions.read_decisions(run_id)  # 损坏 → 退出码 4
    if not decisions.effective_accepted(records):
        raise state_error("无生效的 accepted 决策，无法 finalize")
    st["state"] = "DECIDED"
    runs.write_state(run_id, st)


def export(run_id: str, confirm_content: bool, force: bool) -> None:
    if not confirm_content:
        raise input_error("export 需要 --confirm-content（确认已检查 spec/tasks）")
    st = runs.read_state(run_id)
    state = st["state"]
    if state == "EXPORTED" and not force:
        raise state_error("已是 EXPORTED；如需重建请加 --force")
    if state not in ("DECIDED", "EXPORTED"):
        raise state_error(f"export 仅允许 DECIDED（或 EXPORTED --force），当前: {state}")

    rundir = runs.run_dir(run_id)
    staging = rundir / "export.tmp"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)

    try:
        # 先在 staging 渲染全部产物；任一步失败则原 export/ 不受影响
        decisions_rendered = decisions.render_md(run_id)
        spec_content = (rundir / "spec.md").read_text(encoding="utf-8")
        tasks_content = (rundir / "tasks.md").read_text(encoding="utf-8")
        for target in ("claude", "codex"):
            write_atomic(
                staging / f"bundle-{target}.md",
                render.render_export_bundle(target, decisions_rendered, spec_content, tasks_content),
            )
        write_atomic(staging / "decisions.md", decisions_rendered)
        swap_dir(staging, rundir / "export")  # 原子替换，失败保留原 export
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    st["state"] = "EXPORTED"
    runs.write_state(run_id, st)
