"""The UI kit's Textarea must be a multi-line field."""

import pytest

from eostudio.codegen.ui_kit import UIKitGenerator


@pytest.mark.parametrize("name, tag", [("Textarea", "textarea"), ("Input", "input"), ("Button", "button")])
def test_element_without_animation(name, tag):
    source = UIKitGenerator().generate_component(name)

    assert f"    <{tag}\n" in source
    assert f"    </{tag}>\n" in source


def test_animated_textarea_uses_the_same_element():
    source = UIKitGenerator().generate_all()["src/components/ui/textarea.tsx"]

    assert 'const Comp: React.ElementType = animated ? motion.textarea : "textarea";' in source
