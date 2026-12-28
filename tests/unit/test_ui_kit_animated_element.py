"""Animated UI kit components must render a motion element."""

import re

import pytest
from eostudio.codegen.ui_kit import COMPONENT_LIBRARY, UIKitGenerator

FILES = UIKitGenerator().generate_all()
TAGS = {"Button": "button", "Input": "input", "Card": "div", "Tabs": "nav"}


@pytest.mark.parametrize("name", sorted(COMPONENT_LIBRARY))
def test_animation_props_go_to_the_motion_element(name):
    path = "src/components/ui/" + re.sub(r"(?<!^)(?=[A-Z])", "-", name).lower() + ".tsx"
    source = FILES[path]
    opening = source[: source.index("{...animationProps}")].rindex("<")

    assert source[opening:].startswith("<Comp\n")
    assert "</Comp>" in source


@pytest.mark.parametrize("name,tag", sorted(TAGS.items()))
def test_motion_element_keeps_the_component_tag(name, tag):
    source = FILES[f"src/components/ui/{name.lower()}.tsx"]

    assert f'const Comp: React.ElementType = animated ? motion.{tag} : "{tag}";' in source


def test_components_without_animation_render_the_plain_tag():
    source = UIKitGenerator().generate_component("Button")

    assert "<button\n" in source
    assert "</button>" in source
    assert "<Comp" not in source
