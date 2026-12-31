"""Dialogs in the Electron and Tauri exports have a button that opens them."""

import re

from eostudio.codegen.desktop import DesktopAppGenerator

SCREENS = [
    {
        "name": "Home",
        "components": [
            {"type": "Dialog", "label": "Help"},
            {"type": "Container", "children": [{"type": "Dialog", "label": "About"}]},
        ],
    }
]
BUTTON_THEN_DIALOG = r"<button [^>]*data-opens-dialog[^>]*>Open (\w+)</button>\s*<dialog id=\"(\w+)\">"


def test_electron_buttons_open_the_next_dialog():
    files = DesktopAppGenerator("electron").generate(SCREENS)
    assert re.findall(BUTTON_THEN_DIALOG, files["index.html"]) == [("Help", "help"), ("About", "about")]
    assert "querySelectorAll('[data-opens-dialog]')" in files["renderer.js"]
    assert "btn.nextElementSibling.showModal()" in files["renderer.js"]


def test_tauri_buttons_open_the_next_dialog():
    source = DesktopAppGenerator("tauri").generate(SCREENS)["src/App.tsx"]
    assert re.findall(BUTTON_THEN_DIALOG, source) == [("Help", "help"), ("About", "about")]
    assert "onClick={openDialog}" in source
    assert ".closest('[data-opens-dialog]')" in source
    assert "showModal()" in source
