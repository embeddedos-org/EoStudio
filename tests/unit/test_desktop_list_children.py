"""The desktop targets export the children of a List as its entries."""

import copy

import pytest

from eostudio.codegen.desktop import DesktopAppGenerator

TASKS = {
    "type": "List",
    "label": "Tasks",
    "children": [
        {"type": "ListItem", "label": "Buy groceries"},
        {"type": "ListItem", "children": [{"type": "Checkbox", "label": ""}, {"type": "Text", "text": "Read a book"}]},
    ],
}


def _source(target, component):
    screens = [{"name": "Home", "components": [component]}]
    before = copy.deepcopy(screens)
    source = "\n".join(DesktopAppGenerator(target).generate(screens).values())
    assert screens == before
    return source


@pytest.mark.parametrize("target", DesktopAppGenerator.SUPPORTED_TARGETS)
def test_children_become_entries(target):
    source = _source(target, TASKS)
    assert "Buy groceries" in source
    assert "Read a book" in source


@pytest.mark.parametrize("target", DesktopAppGenerator.SUPPORTED_TARGETS)
def test_nested_lists(target):
    tabs = {"type": "TabBar", "tabs": [{"label": "Open", "children": [{"type": "Card", "children": [TASKS]}]}]}
    assert "Read a book" in _source(target, tabs)


@pytest.mark.parametrize("target", DesktopAppGenerator.SUPPORTED_TARGETS)
def test_explicit_items_are_kept(target):
    source = _source(target, {**TASKS, "items": ["One entry"]})
    assert "One entry" in source
    assert "Buy groceries" not in source


def test_list_without_children_shows_its_label():
    assert "<li>Tasks</li>" in _source("electron", {"type": "List", "label": "Tasks"})
