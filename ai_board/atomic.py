"""原子写入工具（临时文件 + os.replace）。

保证落盘无半成品；export 目录交换失败时保留原 export。
契约见 docs/blueprint/03_AGENT_WORKFLOW.md「原子写入」。
"""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path


def write_atomic(path: Path, text: str) -> None:
    """把 text 原子写入 path：写同目录临时文件后 os.replace。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp-", suffix=path.suffix)
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        # 失败时清理临时文件，不留半成品
        if tmp.exists():
            tmp.unlink()
        raise


def swap_dir(staging: Path, target: Path) -> None:
    """用 staging 目录原子替换 target；失败保留原 target。

    步骤：target 存在则先移到 target.old；staging→target；删除 target.old。
    任一步失败尽力回滚，确保原 target 不被破坏。
    """
    staging = Path(staging)
    target = Path(target)
    backup = target.with_name(target.name + ".old")

    if backup.exists():
        shutil.rmtree(backup)

    had_target = target.exists()
    if had_target:
        os.replace(target, backup)
    try:
        os.replace(staging, target)
    except BaseException:
        # 回滚：恢复原 target
        if had_target and backup.exists() and not target.exists():
            os.replace(backup, target)
        raise
    else:
        if backup.exists():
            shutil.rmtree(backup)
