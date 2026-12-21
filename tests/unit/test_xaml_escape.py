"""The .NET exports write well-formed XAML whatever text the design contains."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

import pytest

from eostudio.codegen.dotnet import DotNetAppGenerator

TEXT = 'Q&A <new> "hi" it\'s'
TYPES = ["Button", "Text", "Input", "Card", "Image", "Unknown"]


def _generate(target):
    components = [{"type": t, "label": TEXT, "src": "a&b.png"} for t in TYPES]
    components.append({"type": "Container", "children": [{"type": "Button", "label": TEXT}]})
    return DotNetAppGenerator(target).generate([{"name": TEXT, "components": components}], app_name="R&D")


@pytest.mark.parametrize("target", DotNetAppGenerator.SUPPORTED_TARGETS)
def test_xaml_parses_and_keeps_the_text(target):
    values = []
    for path, source in _generate(target).items():
        if path.endswith((".xaml", ".csproj")):
            values += [v for e in ET.fromstring(source.encode("utf-8")).iter() for v in e.attrib.values()]
    assert values.count(TEXT) >= 4
    assert "R&D" in values


@pytest.mark.parametrize("target", DotNetAppGenerator.SUPPORTED_TARGETS)
def test_class_names_are_identifiers(target):
    for source in _generate(target).values():
        for name in re.findall(r"partial class (\S+)", source) + re.findall(r'x:Class="([^"]+)"', source):
            assert all(part.isidentifier() for part in name.split("."))


def test_plain_labels_are_written_as_before():
    screens = [{"name": "Home", "components": [{"type": "Button", "label": "Save"}]}]
    files = DotNetAppGenerator("maui").generate(screens)
    assert '<Button Text="Save" />' in files["Views/HomePage.xaml"]
