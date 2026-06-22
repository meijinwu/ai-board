"""职责 2 · 决策台账（唯一有真实校验逻辑的部分）。

decisions.jsonl 追加式真值；decisions.md 派生渲染。
契约见 docs/blueprint/06_DECISION_LOG_SCHEMA.md。
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from . import render, runs
from .atomic import write_atomic
from .errors import AiBoardError, decision_error

ID_RE = re.compile(r"^D[1-9]\d*$")
VALID_STATUS = ("open", "accepted")
REQUIRED_FIELDS = {"id", "decision", "decided_by", "status", "timestamp"}
OPTIONAL_FIELDS = {"supersedes", "rationale"}
ALLOWED_FIELDS = REQUIRED_FIELDS | OPTIONAL_FIELDS


def decisions_path(run_id: str) -> Path:
    return runs.run_dir(run_id) / "decisions.jsonl"


def read_decisions(run_id: str) -> list[dict]:
    """按行顺序读取；任何损坏行 → 退出码 4（决策校验失败）。"""
    p = decisions_path(run_id)
    if not p.exists():
        return []
    records: list[dict] = []
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except (json.JSONDecodeError, ValueError):
            raise decision_error(f"decisions.jsonl 第 {i} 行不是合法 JSON")
        if not isinstance(obj, dict):
            raise decision_error(f"decisions.jsonl 第 {i} 行不是对象")
        records.append(obj)
    validate_records(records)
    return records


def superseded_ids(records: list[dict]) -> set[str]:
    return {r["supersedes"] for r in records if r.get("supersedes")}


def effective_accepted(records: list[dict]) -> list[dict]:
    sup = superseded_ids(records)
    return [r for r in records if r.get("status") == "accepted" and r["id"] not in sup]


def next_auto_id(records: list[dict]) -> str:
    """历史最大数字 + 1，不复用缺口。"""
    max_n = 0
    for r in records:
        m = ID_RE.match(str(r.get("id", "")))
        if m:
            max_n = max(max_n, int(r["id"][1:]))
    return f"D{max_n + 1}"


def _require_nonempty_string(rec: dict, field: str) -> str:
    value = rec.get(field)
    if not isinstance(value, str) or not value.strip():
        raise decision_error(f"{field} 必须为非空字符串")
    return value


def _validate_timestamp(value: object) -> None:
    if not isinstance(value, str) or not value:
        raise decision_error("timestamp 必须为非空 ISO 8601 字符串")
    try:
        datetime.fromisoformat(value)
    except ValueError:
        raise decision_error(f"timestamp 不是合法 ISO 8601: {value!r}")


def _validate_record(records: list[dict], rec: dict) -> None:
    keys = set(rec)
    missing = REQUIRED_FIELDS - keys
    unknown = keys - ALLOWED_FIELDS
    if missing:
        raise decision_error(f"决策缺少必填字段: {sorted(missing)}")
    if unknown:
        raise decision_error(f"决策含未知字段: {sorted(unknown)}")

    rid = _require_nonempty_string(rec, "id")
    if not ID_RE.match(rid):
        raise decision_error(f"id 必须匹配 D[1-9]\\d*（禁 D0/D01）: {rid!r}")
    if any(r.get("id") == rid for r in records):
        raise decision_error(f"id 重复: {rid}")
    _require_nonempty_string(rec, "decision")
    _require_nonempty_string(rec, "decided_by")
    if not isinstance(rec["status"], str):
        raise decision_error("status 必须为字符串")
    if rec["status"] not in VALID_STATUS:
        raise decision_error(f"status 仅 open/accepted（禁止直接写 superseded）: {rec['status']!r}")
    _validate_timestamp(rec["timestamp"])

    rationale = rec.get("rationale")
    if rationale is not None and not isinstance(rationale, str):
        raise decision_error("rationale 必须为字符串")

    sup = rec.get("supersedes")
    if sup is not None:
        if not isinstance(sup, str) or not ID_RE.match(sup):
            raise decision_error(f"supersedes 必须是合法决策 ID: {sup!r}")
        if rec["status"] != "accepted":
            raise decision_error("只有 accepted 决策可携带 supersedes")
        if sup == rid:
            raise decision_error("supersedes 不得自引用")
        ids = {r.get("id") for r in records}
        if sup not in ids:
            raise decision_error(f"supersedes 目标不存在: {sup}")
        already = superseded_ids(records)
        if sup in already:
            raise decision_error(f"目标已被其它记录 supersede（不可重复）: {sup}")


def validate_records(records: list[dict]) -> None:
    """按 JSONL 行顺序校验整个台账，包括重复 ID 与引用顺序。"""
    validated: list[dict] = []
    for index, rec in enumerate(records, 1):
        try:
            _validate_record(validated, rec)
        except AiBoardError as exc:
            raise decision_error(f"decisions.jsonl 第 {index} 行无效: {exc.message}")
        validated.append(rec)


def add_decision(
    run_id: str,
    decision: str,
    decided_by: str,
    status: str = "accepted",
    id_opt: str | None = None,
    supersedes: str | None = None,
    rationale: str | None = None,
) -> dict:
    records = read_decisions(run_id)
    rec: dict = {
        "id": id_opt if id_opt is not None else next_auto_id(records),
        "decision": decision,
        "decided_by": decided_by,
        "status": status,
        "timestamp": runs.now_iso(),
    }
    if supersedes is not None:
        rec["supersedes"] = supersedes
    if rationale is not None:
        rec["rationale"] = rationale
    _validate_record(records, rec)

    p = decisions_path(run_id)
    raw = p.read_text(encoding="utf-8") if p.exists() else ""
    if raw and not raw.endswith("\n"):
        raw += "\n"
    raw += json.dumps(rec, ensure_ascii=False) + "\n"
    write_atomic(p, raw)  # 原子替换，杜绝半行
    return rec


# ---------- 渲染 ----------

def _escape(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", "<br>")


def render_rows(records: list[dict]) -> str:
    sup = superseded_ids(records)
    lines = []
    for r in records:
        status_display = "superseded" if r["id"] in sup else r.get("status", "")
        lines.append(
            "| {id} | {decision} | {by} | {status} | {sup} | {rationale} | {ts} |".format(
                id=r["id"],
                decision=_escape(str(r.get("decision", ""))),
                by=_escape(str(r.get("decided_by", ""))),
                status=status_display,
                sup=r.get("supersedes", ""),
                rationale=_escape(str(r.get("rationale", ""))),
                ts=r.get("timestamp", ""),
            )
        )
    return "\n".join(lines)


def render_md(run_id: str) -> str:
    records = read_decisions(run_id)
    return render.render_decisions_md(run_id, render_rows(records))


def write_decisions_md(run_id: str) -> Path:
    p = runs.run_dir(run_id) / "decisions.md"
    write_atomic(p, render_md(run_id))
    return p
