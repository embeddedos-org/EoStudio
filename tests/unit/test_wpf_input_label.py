"""Inputs keep their label in the WPF and WinUI exports."""

import xml.etree.ElementTree as ET

from eostudio.codegen.dotnet import DotNetAppGenerator


def _elements(target, path, *fields):
    screens = [{"name": "Home", "components": [{"type": "Input", **f} for f in fields]}]
    root = ET.fromstring(DotNetAppGenerator(target).generate(screens)[path].encode("utf-8"))
    elements = [(e.tag.split("}")[1], e.attrib) for e in root.iter()]
    # The first TextBlock is the page title.
    return [(tag, attrib) for tag, attrib in elements if tag in ("TextBlock", "TextBox")][1:]


def test_wpf_label_is_above_the_box():
    found = _elements("wpf", "MainWindow.xaml", {"label": "Q&A"}, {"placeholder": "Search"}, {})
    assert [tag for tag, _ in found] == ["TextBlock", "TextBox", "TextBlock", "TextBox", "TextBox"]
    assert [a["Text"] for tag, a in found if tag == "TextBlock"] == ["Q&A", "Search"]


def test_winui_uses_header_and_placeholder():
    found = _elements("winui", "Views/HomePage.xaml", {"label": "Email", "placeholder": "you@example.com"}, {})
    assert [tag for tag, _ in found] == ["TextBox", "TextBox"]
    assert found[0][1]["Header"] == "Email"
    assert found[0][1]["PlaceholderText"] == "you@example.com"
    assert set(found[1][1]) == {"Margin"}
