"""The demo script shows the description of every scene."""

import ast

from eostudio.promo.templates.demo_template import DemoTemplate, create_quick_demo


def _shown_texts(script):
    """The first argument of every Text(...) call."""
    calls = [node for node in ast.walk(ast.parse(script)) if isinstance(node, ast.Call)]
    return [ast.literal_eval(c.args[0]) for c in calls if getattr(c.func, "id", "") == "Text"]


def test_quick_demo_shows_the_url():
    script = create_quick_demo("Acme", ["Sync"], url="https://acme.example").to_manim_script()
    assert "https://acme.example" in _shown_texts(script)


def test_every_scene_description_is_shown():
    demo = DemoTemplate("Acme")
    demo.add_scene("Intro", 5.0, description="first")
    demo.add_scene("Search", 5.0, description='find "it"')
    demo.add_scene("Plain", 5.0)
    script = demo.to_manim_script()
    assert _shown_texts(script) == ["Acme", "first", "Search", 'find "it"', "Plain", "Try it now"]
    assert script.count("scene_text = ") == 1
