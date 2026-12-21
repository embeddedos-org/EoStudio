"""The Tauri frontend is TSX, so its markup must use React attribute names."""

import re

from eostudio.codegen.desktop import DesktopAppGenerator

COMPONENTS = [
    {"type": "Card", "label": "Total"},
    {"type": "Grid", "columns": 2, "children": [{"type": "Button", "label": "One"}]},
    {"type": "Dialog", "label": "Help"},
    {"type": "TabBar", "tabs": [{"label": "A"}, {"label": "B"}]},
]


def _app_tsx(components):
    files = DesktopAppGenerator("tauri").generate([{"name": "Home", "components": components}], "Shop")
    return files["src/App.tsx"]


def test_no_html_only_attributes_are_left():
    source = _app_tsx(COMPONENTS)

    assert not re.search(r' (class|onclick|style)="', source)


def test_attributes_are_converted():
    source = _app_tsx(COMPONENTS)

    assert '<div className="card">' in source
    assert "<div className=\"grid\" style={{ gridTemplateColumns: 'repeat(2,1fr)' }}>" in source
    assert "id=\"tab-b\" style={{ display: 'none' }}>" in source
    assert "onClick={(e) => e.currentTarget.closest('dialog')?.close()}>Close</button>" in source


def test_text_that_looks_like_an_attribute_is_kept():
    assert '<p>use class="x" here</p>' in _app_tsx([{"type": "Text", "label": 'use class="x" here'}])


def test_electron_markup_is_still_html():
    files = DesktopAppGenerator("electron").generate([{"name": "Home", "components": COMPONENTS}], "Shop")

    assert '<div class="card">' in files["index.html"]
    assert 'style="grid-template-columns:repeat(2,1fr)"' in files["index.html"]
