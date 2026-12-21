import ast

import pytest

from eostudio.promo.templates.demo_template import create_quick_demo


def _strings(tree):
    return {node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str)}


@pytest.mark.parametrize("name", ["Acme", "Acme 2.0", "3D Studio", "node.js", 'The "Best" App', "C:\\new\nline", "\u00c9clair"])
def test_script_is_valid_python_and_keeps_the_text(name):
    feature = 'Quote """ and \\ backslash'
    tree = ast.parse(create_quick_demo(name, [feature]).to_manim_script())
    strings = _strings(tree)
    assert {name, f"Introducing {name}", feature} <= strings
    assert any(s.startswith(f"// {feature} implementation\n") for s in strings)


def test_plain_names_keep_their_class_name():
    tree = ast.parse(create_quick_demo("my product", []).to_manim_script())
    assert [node.name for node in tree.body if isinstance(node, ast.ClassDef)] == ["MyProductDemo"]


def test_emoji_is_kept():
    # json.dumps() writes "\ud83d\ude80" by default, which Python reads as two lone surrogates.
    assert "Launch 🚀" in _strings(ast.parse(create_quick_demo("Launch 🚀", []).to_manim_script()))
