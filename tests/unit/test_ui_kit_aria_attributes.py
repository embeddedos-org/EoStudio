"""UI kit components must render the ARIA roles and states their definitions declare."""

import pytest

from eostudio.codegen.ui_kit import COMPONENT_LIBRARY, UIKitGenerator

FIXED = [(name, attr) for name, comp in COMPONENT_LIBRARY.items() for attr in comp.aria_attributes if "=" in attr]


def _element(name):
    source = UIKitGenerator().generate_component(name)
    return source.split("  return (\n")[1].split("      {children}")[0].splitlines()


@pytest.mark.parametrize("name, attr", FIXED)
def test_fixed_attributes_are_rendered(name, attr):
    key, value = attr.split("=")

    assert f'      {key}="{value}"' in _element(name)


@pytest.mark.parametrize("name, attr", FIXED)
def test_props_can_override_them(name, attr):
    lines = _element(name)

    assert lines.index("      {...props}") > lines.index('      {}="{}"'.format(*attr.split("=")))


def test_button_exposes_its_disabled_state():
    assert "      aria-disabled={disabled}" in _element("Button")


def test_attributes_that_need_a_value_are_left_to_the_caller():
    assert not any(line.strip() in ("aria-label", "aria-invalid", "aria-describedby") for line in _element("Input"))
