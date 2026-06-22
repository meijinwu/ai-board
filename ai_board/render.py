"""职责 3 · 模板渲染。

读包内 ai_board/templates/*，做 {{var}} 静态替换（渲染后断言无残留 {{），拼装 export bundle。
人工占位用 <!-- TODO -->，不参与替换、不计入残留。
"""

from __future__ import annotations

from pathlib import Path

from .errors import general_error


def templates_dir() -> Path:
    return Path(__file__).resolve().parent / "templates"


def _read_template(rel: str) -> str:
    return (templates_dir() / rel).read_text(encoding="utf-8")


def render_str(text: str, mapping: dict[str, str]) -> str:
    """替换 {{key}}；渲染后不得残留 {{（仅针对 CLI 模板）。"""
    out = text
    for key, val in mapping.items():
        out = out.replace("{{" + key + "}}", val)
    if "{{" in out:
        raise general_error("模板渲染后残留未替换变量 {{...}}")
    return out


def render_seats(idea_text: str) -> dict[str, str]:
    seats_dir = templates_dir() / "seats"
    result: dict[str, str] = {}
    for path in sorted(seats_dir.glob("*.md")):
        result[path.name] = render_str(path.read_text(encoding="utf-8"), {"idea": idea_text})
    return result


def render_round(idea_text: str, round_no: int) -> str:
    return render_str(_read_template("debate/round.md"), {"idea": idea_text, "round_no": str(round_no)})


def render_spec(run_id: str) -> str:
    return render_str(_read_template("spec.md"), {"idea_title": run_id})


def render_tasks(run_id: str) -> str:
    return render_str(_read_template("tasks.md"), {"idea_title": run_id})


def task_prompt_template() -> str:
    """原样复制（仅含 <!-- TODO -->，不替换）。"""
    return _read_template("task_prompt.md")


def render_decisions_md(run_id: str, rows: str) -> str:
    return render_str(_read_template("decisions.md"), {"idea_title": run_id, "rows": rows})


def render_export_bundle(target: str, decisions_rendered: str, spec_content: str, tasks_content: str) -> str:
    return render_str(
        _read_template("export_bundle.md"),
        {
            "target": target,
            "decisions_rendered": decisions_rendered,
            "spec_content": spec_content,
            "tasks_content": tasks_content,
        },
    )
