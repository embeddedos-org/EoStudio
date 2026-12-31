"""Children of lists, grids and unknown components reach every export."""

import pytest

from eostudio.codegen.compose import ComposeGenerator
from eostudio.codegen.dotnet import DotNetAppGenerator
from eostudio.codegen.flutter import FlutterGenerator
from eostudio.codegen.gtk import GTKAppGenerator
from eostudio.codegen.mobile import MobileAppGenerator

GENERATORS = {
    "flutter": lambda screens: FlutterGenerator().generate([], screens),
    "compose": lambda screens: ComposeGenerator().generate([], screens),
    "gtk-python": GTKAppGenerator("gtk-python").generate,
    **{f"mobile-{t}": MobileAppGenerator(t).generate for t in MobileAppGenerator.SUPPORTED_TARGETS},
    **{t: DotNetAppGenerator(t).generate for t in DotNetAppGenerator.SUPPORTED_TARGETS},
}


def _source(name, component):
    return "\n".join(GENERATORS[name]([{"name": "Home", "components": [component]}]).values())


@pytest.mark.parametrize("name", GENERATORS)
@pytest.mark.parametrize("ctype", ["List", "Grid", "Navbar"])
def test_children_are_exported(name, ctype):
    source = _source(name, {"type": ctype, "label": "Tasks", "children": [{"type": "Button", "label": "Groceries"}]})
    assert "Groceries" in source


@pytest.mark.parametrize("name", GENERATORS)
def test_deeper_nesting(name):
    item = {"type": "ListItem", "children": [{"type": "Text", "label": "Groceries"}]}
    assert "Groceries" in _source(name, {"type": "List", "children": [item]})


@pytest.mark.parametrize("name", GENERATORS)
def test_component_without_children_shows_its_label(name):
    assert "Tasks" in _source(name, {"type": "List", "label": "Tasks"})
