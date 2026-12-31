"""Text fields inside a row get a bounded width in the Flutter exports."""

import re

import pytest

from eostudio.codegen.flutter import FlutterGenerator
from eostudio.codegen.mobile import MobileAppGenerator
from eostudio.templates.samples import get_template


def _flutter(components):
    return FlutterGenerator().generate(components, [])["lib/screens/home_screen.dart"]


def _mobile(components):
    screens = [{"name": "Home", "components": components}]
    return MobileAppGenerator("flutter").generate(screens)["lib/screens/home_screen.dart"]


def _ancestors(source, widget):
    """Return the enclosing widgets, innermost first, for each use of *widget*."""
    stack, found = [], []
    for token in re.finditer(r"(\w*)\(|\)", source):
        if token.group() == ")":
            stack.pop()
            continue
        if token.group(1) == widget:
            found.append([name for name in reversed(stack) if name in ("Row", "Expanded", "Scaffold")])
        stack.append(token.group(1))
    assert not stack
    return found


@pytest.mark.parametrize("generate", [_flutter, _mobile])
def test_todo_template_row(generate):
    source = generate([get_template("todo-app").components[1]])
    assert _ancestors(source, "TextField") == [["Expanded", "Row", "Scaffold"]]
    assert _ancestors(source, "ElevatedButton") == [["Row", "Scaffold"]]


@pytest.mark.parametrize("generate", [_flutter, _mobile])
def test_text_field_deeper_in_a_row(generate):
    card = {"type": "Card", "children": [{"type": "Input", "label": "Name"}]}
    inner = {"type": "Container", "direction": "row", "children": [{"type": "TextArea", "label": "Notes"}]}
    source = generate([{"type": "Container", "direction": "row", "children": [card, inner]}])
    for parents in _ancestors(source, "TextField"):
        assert parents[0] == "Expanded"


@pytest.mark.parametrize("generate", [_flutter, _mobile])
def test_columns_are_unchanged(generate):
    source = generate([{"type": "Container", "children": [{"type": "Input", "label": "Name"}]}])
    assert "Expanded" not in source
