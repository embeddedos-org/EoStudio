"""Text is escaped in the Kotlin strings of the Compose Desktop export."""

import re

from eostudio.codegen.desktop import DesktopAppGenerator

TEXT = 'Pay "$total" \\ now'
ESCAPED = 'Pay \\"\\$total\\" \\\\ now'
COMPONENTS = [
    {"type": "Button", "label": TEXT},
    {"type": "Text", "text": TEXT},
    {"type": "Card", "label": TEXT},
    {"type": "AppBar", "label": TEXT},
    {"type": "BottomNav", "children": [{"label": TEXT}]},
    {"type": "List", "items": [TEXT]},
    {"type": "Grid", "children": [{"label": TEXT}]},
    {"type": "Image", "label": TEXT},
    {"type": "TabBar", "tabs": [{"label": TEXT}]},
    {"type": "Chart", "label": TEXT},
]


def test_every_text_is_escaped():
    screens = [{"name": "Home", "components": COMPONENTS}]
    source = DesktopAppGenerator("compose_desktop").generate(screens, TEXT)["src/main/kotlin/Main.kt"]
    found = re.findall(r"Pay .*? now", source)
    assert len(found) >= len(COMPONENTS)
    assert set(found) == {ESCAPED}


def test_input_and_dialog_labels_are_escaped():
    components = [{"type": "Input", "label": "Price $"}, {"type": "Dialog", "label": "Price $"}]
    screens = [{"name": "Home", "components": components}]
    source = DesktopAppGenerator("compose_desktop").generate(screens)["src/main/kotlin/Main.kt"]
    assert 'label = { Text("Price \\$") }' in source
    assert 'Text("Open Price \\$")' in source
    assert 'title = { Text("Price \\$") }' in source


def test_screen_name_is_escaped():
    screens = [{"name": 'My "best" list', "components": []}]
    source = DesktopAppGenerator("compose_desktop").generate(screens)["src/main/kotlin/Main.kt"]
    assert 'label = { Text("My \\"best\\" list") }' in source
