"""Cards use an element that exists in the target framework."""

import xml.etree.ElementTree as ET

from eostudio.codegen.dotnet import DotNetAppGenerator

INNER = {"type": "Card", "label": "Inner", "children": [{"type": "Text", "label": "Name"}]}
SCREENS = [{"name": "Home", "components": [{"type": "Card", "label": "Outer", "children": [INNER]}]}]


def _cards(target, path):
    root = ET.fromstring(DotNetAppGenerator(target).generate(SCREENS)[path].encode("utf-8"))
    return [e for e in root.iter() if e.get("Header") in ("Outer", "Inner")]


def test_winui_uses_an_open_expander():
    cards = _cards("winui", "Views/HomePage.xaml")
    assert [c.tag.split("}")[1] for c in cards] == ["Expander", "Expander"]
    assert [c.get("IsExpanded") for c in cards] == ["True", "True"]


def test_wpf_keeps_groupbox():
    cards = _cards("wpf", "MainWindow.xaml")
    assert [c.tag.split("}")[1] for c in cards] == ["GroupBox", "GroupBox"]
    assert [c.get("IsExpanded") for c in cards] == [None, None]
