"""Inputs in the Jetpack Compose export have unique, valid state variables."""

import re

from eostudio.codegen.compose import ComposeGenerator


def _names(components):
    source = ComposeGenerator().generate(components, [])["screens/HomeScreen.kt"]
    declared = re.findall(r"var (\w+) by remember", source)
    used = re.findall(r"value = (\w+),\s+onValueChange = \{ (\w+) = it \}", source)
    assert used == [(name, name) for name in declared]
    return declared


def test_same_label_twice():
    assert _names([{"type": "Input", "label": "Email"}, {"type": "TextArea", "label": "Email"}]) == ["email", "email2"]


def test_nested_inputs():
    card = {"type": "Card", "children": [{"type": "Input", "label": "Email"}]}
    row = {"type": "Container", "direction": "row", "children": [{"type": "Input", "label": "Email"}]}
    assert _names([card, row]) == ["email", "email2"]


def test_inputs_without_a_label():
    assert _names([{"type": "Input", "placeholder": "Search"}, {"type": "Input"}]) == ["field", "field2"]


def test_keywords_and_digits():
    assert _names([{"type": "Input", "label": "Class"}, {"type": "Input", "label": "2nd line"}]) == [
        "class2",
        "field2ndLine",
    ]


def test_different_labels_keep_their_names():
    assert _names([{"type": "Input", "label": "First name"}, {"type": "Input", "label": "Email"}]) == [
        "firstName",
        "email",
    ]


def test_one_component_used_twice_shares_its_state():
    field = {"type": "Input", "label": "Email"}
    source = ComposeGenerator().generate([field, field], [])["screens/HomeScreen.kt"]
    assert source.count("var email by remember") == 1
    assert source.count("value = email,") == 2
