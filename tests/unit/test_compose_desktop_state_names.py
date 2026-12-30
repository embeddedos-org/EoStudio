"""State variables in the Compose Desktop export have unique, valid names."""

import re

from eostudio.codegen.desktop import DesktopAppGenerator


def _screen(components):
    screens = [{"name": "Home", "components": components}]
    source = DesktopAppGenerator("compose_desktop").generate(screens)["src/main/kotlin/Main.kt"]
    return source.split("fun HomeScreen")[1]


def _declared(source):
    return re.findall(r"var (\w+) by remember", source)


def test_inputs_with_the_same_label():
    email = {"type": "Input", "label": "Email"}
    source = _screen([email, {"type": "Container", "children": [email]}, {"type": "Input"}, {"type": "Input"}])
    assert _declared(source) == ["email", "email2", "field", "field2"]
    assert "value = email2, onValueChange = { email2 = it }" in source


def test_two_tab_bars_switch_separately():
    source = _screen([{"type": "TabBar", "tabs": [{"label": "A"}]}, {"type": "TabBar", "tabs": [{"label": "B"}]}])
    assert _declared(source) == ["selectedTab", "selectedTab2"]
    assert "TabRow(selectedTabIndex = selectedTab2)" in source
    assert "onClick = { selectedTab2 = 0 }" in source
    assert "if (selectedTab2 == 0)" in source


def test_two_dialogs_with_the_same_label():
    source = _screen([{"type": "Dialog", "label": "Help"}, {"type": "Dialog", "label": "Help"}])
    assert _declared(source) == ["showHelp", "showHelp2"]
    assert "if (showHelp2)" in source


def test_keywords_are_not_used_as_names():
    assert _declared(_screen([{"type": "Input", "label": "Class"}, {"type": "Input", "label": "In"}])) == [
        "class2",
        "in2",
    ]


def test_names_start_again_on_each_screen():
    screens = [{"name": n, "components": [{"type": "Input", "label": "Email"}]} for n in ("One", "Two")]
    source = DesktopAppGenerator("compose_desktop").generate(screens)["src/main/kotlin/Main.kt"]
    assert "email2" not in source
