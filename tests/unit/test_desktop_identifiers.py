"""Names with punctuation or a leading digit become valid identifiers in the desktop exports."""

import re

from eostudio.codegen.desktop import DesktopAppGenerator

INPUTS = [
    {"type": "Input", "label": "E-mail:"},
    {"type": "Input", "label": "2nd line"},
    {"type": "Input", "label": "?"},
]
SCREENS = [{"name": n, "components": INPUTS} for n in ("Q&A", "2FA setup", "What's new?", "Home")]


def _generate(target):
    return DesktopAppGenerator(target).generate(SCREENS, "Tom's App")


def test_kotlin_names():
    source = _generate("compose_desktop")["src/main/kotlin/Main.kt"]
    assert re.findall(r"^fun (.+Screen)\(\)", source, re.M) == [
        "QAScreen",
        "_2faSetupScreen",
        "WhatSNewScreen",
        "HomeScreen",
    ]
    assert re.findall(r"\d -> (.+)\(\)", source) == ["QAScreen", "_2faSetupScreen", "WhatSNewScreen", "HomeScreen"]
    assert set(re.findall(r"    var (.+) by remember", source)) == {"currentScreen", "eMail", "_2ndLine", "field"}


def test_tauri_commands_and_state():
    files = _generate("tauri")
    commands = re.findall(r"^fn (get_.+)\(\)", files["src-tauri/src/main.rs"], re.M)
    assert commands == ["get_q_a_data", "get_2fa_setup_data", "get_what_s_new__data", "get_home_data"]
    assert re.findall(r"invoke<string>\('(.+)'\)", files["src/App.tsx"]) == commands
    state = re.findall(r"const \[(.+), (.+)\] = useState<string", files["src/App.tsx"])
    assert state[:2] == [("qAData", "setQAData"), ("_2faSetupData", "set_2faSetupData")]


def test_plain_names_are_unchanged():
    gen = DesktopAppGenerator("tauri")
    names = [f("Order details-page_two") for f in (gen._pascal, gen._snake, gen._kebab, gen._camel)]
    assert names == ["OrderDetailsPageTwo", "order_details_page_two", "order-details-page-two", "orderDetailsPageTwo"]
