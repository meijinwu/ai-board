"""职责 1 · Run 管理。

- run id / slug（本地时区日期 + idea 文件名）
- runs/CURRENT 指针
- state.json 读 / 校验 / 写
- run 解析 + 路径安全（--run 只接受 run ID）
- init 脚手架 + init --force 逐文件
契约见 docs/blueprint/03_AGENT_WORKFLOW.md。
"""

from __future__ import annotations

import json
import re
import shutil
from datetime import datetime
from pathlib import Path

from . import render
from .atomic import write_atomic
from .errors import general_error, input_error, state_error

SCHEMA_VERSION = 1
VALID_STATES = ("DRAFT", "DECIDED", "EXPORTED")
STATE_FIELDS = {
    "schema_version",
    "state",
    "run_id",
    "idea_file",
    "rounds",
    "created_at",
    "updated_at",
}
_RUN_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def runs_root() -> Path:
    """runs 根目录 = 当前工作目录下 ./runs。"""
    return Path.cwd() / "runs"


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


# ---------- run id / slug ----------

def slug(stem: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-")
    return s or "idea"


def base_run_id(idea_path: Path) -> str:
    date = datetime.now().strftime("%Y-%m-%d")
    return f"{date}-{slug(idea_path.stem)}"


def allocate_run_id(idea_path: Path) -> str:
    """分配空闲 run id：base 未占用则 base，否则 -02/-03…"""
    root = runs_root()
    base = base_run_id(idea_path)
    if not (root / base).exists():
        return base
    n = 2
    while (root / f"{base}-{n:02d}").exists():
        n += 1
    return f"{base}-{n:02d}"


# ---------- CURRENT 指针 ----------

def current_pointer() -> Path:
    return runs_root() / "CURRENT"


def write_current(run_id: str) -> None:
    write_atomic(current_pointer(), run_id + "\n")


def read_current() -> str | None:
    p = current_pointer()
    if not p.exists():
        return None
    val = p.read_text(encoding="utf-8").strip()
    return val or None


# ---------- 路径安全 + run 解析 ----------

def _validate_run_id_token(run_id: str) -> None:
    """--run 只接受纯 run ID：拒绝 /、..、绝对路径等。"""
    if not run_id or "/" in run_id or "\\" in run_id or ".." in run_id:
        raise input_error(f"--run 只接受 run ID，非法值: {run_id!r}")
    if Path(run_id).is_absolute():
        raise input_error(f"--run 不接受绝对路径: {run_id!r}")
    if not _RUN_ID_RE.match(run_id):
        raise input_error(f"run ID 含非法字符: {run_id!r}")


def run_dir(run_id: str) -> Path:
    """构造并校验 run 目录：必须是 runs/ 的直接子目录，禁止符号链接逃逸。"""
    _validate_run_id_token(run_id)
    root = runs_root()
    target = root / run_id
    root_resolved = root.resolve()
    target_resolved = target.resolve()
    if target_resolved.parent != root_resolved:
        raise input_error(f"run 必须是 runs/ 的直接子目录: {run_id!r}")
    return target


def resolve_run_id(run_opt: str | None) -> str:
    """解析目标 run id：--run > CURRENT；皆无 → 退出码 2。"""
    if run_opt is not None:
        _validate_run_id_token(run_opt)
        d = run_dir(run_opt)
        if not d.is_dir():
            raise input_error(f"指定的 run 不存在: {run_opt}")
        return run_opt
    cur = read_current()
    if cur is None:
        raise input_error("无法解析 run：缺少 --run 且 runs/CURRENT 不存在或为空")
    d = run_dir(cur)
    if not d.is_dir():
        raise input_error(f"runs/CURRENT 指向不存在的 run: {cur}")
    return cur


# ---------- state.json ----------

def state_path(run_id: str) -> Path:
    return run_dir(run_id) / "state.json"


def read_state(run_id: str) -> dict:
    """读并严格校验 state.json；任何结构问题 → 退出码 1。"""
    p = state_path(run_id)
    if not p.exists():
        raise general_error(f"state.json 缺失: {run_id}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, ValueError):
        raise general_error(f"state.json 解析失败: {run_id}")
    if not isinstance(data, dict):
        raise general_error("state.json 顶层必须是对象")
    keys = set(data.keys())
    if keys != STATE_FIELDS:
        raise general_error(f"state.json 字段不符（未知或缺失字段）: {sorted(keys)}")
    if data["schema_version"] != SCHEMA_VERSION:
        raise general_error(f"未知 schema_version: {data['schema_version']!r}")
    if data["state"] not in VALID_STATES:
        raise general_error(f"非法 state: {data['state']!r}")
    if not isinstance(data["rounds"], int) or isinstance(data["rounds"], bool) or data["rounds"] < 1:
        raise general_error(f"rounds 必须为 >=1 的整数: {data['rounds']!r}")
    for f in ("run_id", "idea_file", "created_at", "updated_at"):
        if not isinstance(data[f], str) or not data[f]:
            raise general_error(f"字段 {f} 必须为非空字符串")
    if data["run_id"] != run_id:
        raise general_error(f"run_id({data['run_id']!r}) 与目录名({run_id!r}) 不一致")
    return data


def write_state(run_id: str, state: dict) -> None:
    state = dict(state)
    state["updated_at"] = now_iso()
    write_atomic(state_path(run_id), json.dumps(state, ensure_ascii=False, indent=2) + "\n")


def new_state(run_id: str, idea_file: str) -> dict:
    ts = now_iso()
    return {
        "schema_version": SCHEMA_VERSION,
        "state": "DRAFT",
        "run_id": run_id,
        "idea_file": idea_file,
        "rounds": 1,
        "created_at": ts,
        "updated_at": ts,
    }


# ---------- init ----------

def _scaffold_prompts(target: Path, idea_text: str, run_id: str) -> None:
    """生成/覆盖纯 CLI 产物：seats、round-01、task_prompt。"""
    (target / "prompts" / "seats").mkdir(parents=True, exist_ok=True)
    (target / "prompts" / "debate").mkdir(parents=True, exist_ok=True)
    for name, text in render.render_seats(idea_text).items():
        write_atomic(target / "prompts" / "seats" / name, text)
    write_atomic(target / "prompts" / "debate" / "round-01.md", render.render_round(idea_text, 1))
    write_atomic(target / "prompts" / "task_prompt.md", render.task_prompt_template())


def init_run(idea_path: Path, force: bool, run_opt: str | None) -> str:
    """init 命令核心。返回 run_id。"""
    if not idea_path.is_file():
        raise input_error(f"idea 文件不存在: {idea_path}")
    idea_text = idea_path.read_text(encoding="utf-8")

    if force:
        return _init_force(idea_path, idea_text, run_opt)

    run_id = allocate_run_id(idea_path)
    target = run_dir(run_id)
    target.mkdir(parents=True, exist_ok=False)
    try:
        write_atomic(target / "idea.md", idea_text)
        _scaffold_prompts(target, idea_text, run_id)
        write_atomic(target / "spec.md", render.render_spec(run_id))
        write_atomic(target / "tasks.md", render.render_tasks(run_id))
        write_atomic(target / "decisions.jsonl", "")
        write_state(run_id, new_state(run_id, "idea.md"))
        # 全部成功后最后写 CURRENT（原子）
        write_current(run_id)
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        raise
    return run_id


def _init_force(idea_path: Path, idea_text: str, run_opt: str | None) -> str:
    """init --force：仅 DRAFT，从 run 内 idea 重渲染纯 CLI 产物。"""
    run_id = run_opt if run_opt is not None else base_run_id(idea_path)
    if run_opt is not None:
        _validate_run_id_token(run_opt)
    target = run_dir(run_id)
    if not target.is_dir():
        raise input_error(f"--force 目标 run 不存在: {run_id}")
    st = read_state(run_id)
    if st["state"] != "DRAFT":
        raise state_error(f"init --force 仅允许 DRAFT，当前: {st['state']}")
    existing_idea = (target / "idea.md").read_text(encoding="utf-8")
    if existing_idea != idea_text:
        raise input_error("新输入与 run 内 idea.md 不一致，--force 拒绝")
    # 覆盖纯 CLI 产物；保留 round-02+/spec/tasks/decisions/idea
    _scaffold_prompts(target, existing_idea, run_id)
    if not (target / "spec.md").exists():
        write_atomic(target / "spec.md", render.render_spec(run_id))
    if not (target / "tasks.md").exists():
        write_atomic(target / "tasks.md", render.render_tasks(run_id))
    write_current(run_id)
    return run_id
