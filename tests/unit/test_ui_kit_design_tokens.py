"""Colours set with customize_for_project() must reach the generated components."""

import re

from eostudio.codegen.ui_kit import UIKitGenerator


def _files(**variables):
    generator = UIKitGenerator()
    generator.customize_for_project({"design_spec": {"variables": variables}})
    return generator.generate_all()


def test_primary_and_secondary_buttons_use_the_theme_colours():
    button = _files(primary_color="#e11d48")["src/components/ui/button.tsx"]

    assert re.search(r'primary: "bg-primary text-primary-foreground ', button)
    assert re.search(r'secondary: "bg-secondary text-secondary-foreground ', button)


def test_focus_ring_follows_the_primary_colour():
    config = _files(primary_color="#e11d48")["tailwind.config.js"]

    assert 'primary: { DEFAULT: "#e11d48"' in config
    assert 'ring: "#e11d48"' in config


def test_no_component_has_the_default_brand_blue_built_in():
    brand_blue = re.compile(r"\b(?:bg|border|ring)-blue-(?:100|500|600|700)\b")

    assert [path for path, source in _files().items() if brand_blue.search(source)] == []


def test_default_colours_are_unchanged():
    config = UIKitGenerator().generate_all()["tailwind.config.js"]

    assert 'primary: { DEFAULT: "#2563eb", foreground: "#ffffff" }' in config
    assert 'ring: "#2563eb"' in config
