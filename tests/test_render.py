import re

from ai_board import render
from ai_board.cli import app

# 每个模板允许出现的 CLI 替换变量（防止 doc prose 误用 {{token}} 被替换）
_ALLOWED = {
    "seats/product.md": {"idea"},
    "seats/tech.md": {"idea"},
    "seats/risk.md": {"idea"},
    "debate/round.md": {"idea", "round_no"},
    "spec.md": {"idea_title"},
    "tasks.md": {"idea_title"},
    "decisions.md": {"idea_title", "rows"},
    "export_bundle.md": {"target", "decisions_rendered", "spec_content", "tasks_content"},
    "task_prompt.md": set(),
    "review_architecture.md": set(),
    "review_code.md": set(),
}


def test_templates_have_no_stray_variables():
    tdir = render.templates_dir()
    for rel, allowed in _ALLOWED.items():
        text = (tdir / rel).read_text(encoding="utf-8")
        found = set(re.findall(r"\{\{([a-z_]+)\}\}", text))
        assert found <= allowed, f"{rel} 含越界变量: {found - allowed}"


def test_no_residual_braces_and_idea_injected(runner, idea, rundir):
    runner.invoke(app, ["init", str(idea)])
    d = rundir()
    targets = [
        d / "prompts" / "seats" / "product.md",
        d / "prompts" / "seats" / "tech.md",
        d / "prompts" / "seats" / "risk.md",
        d / "prompts" / "debate" / "round-01.md",
        d / "spec.md",
        d / "tasks.md",
    ]
    for t in targets:
        text = t.read_text(encoding="utf-8")
        assert "{{" not in text, f"残留变量: {t}"
    # idea 注入了 seats
    assert "快捷键聚合" in (d / "prompts" / "seats" / "product.md").read_text(encoding="utf-8")
    # 人工 TODO 注释保留
    assert "<!-- TODO" in (d / "spec.md").read_text(encoding="utf-8")
    # task_prompt 原样复制，仅含 TODO，无 CLI 变量
    tp = (d / "prompts" / "task_prompt.md").read_text(encoding="utf-8")
    assert "{{" not in tp and "<!-- TODO" in tp
