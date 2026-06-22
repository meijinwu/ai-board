from ai_board import render


def test_packaged_templates_are_inside_python_package():
    template_root = render.templates_dir()
    assert template_root.parent.name == "ai_board"
    assert (template_root / "spec.md").is_file()
    assert (template_root / "debate" / "round.md").is_file()
    assert (template_root / "seats" / "product.md").is_file()
