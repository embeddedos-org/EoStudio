"""Text is escaped in the strings of the SwiftUI export."""

import ast
import re
import shutil
import subprocess

import pytest

from eostudio.codegen.mobile import MobileAppGenerator

TEXT = 'Say "hi" to \\(name)\nnow'
COMPONENTS = [
    {"type": "Button", "label": TEXT},
    {"type": "Heading", "label": TEXT},
    {"type": "Text", "text": TEXT},
    {"type": "Input", "label": TEXT},
    {"type": "Input", "placeholder": TEXT},
    {"type": "Image", "src": TEXT},
    {"type": "Card", "label": TEXT},
    {"type": "Switch", "label": TEXT},
    {"type": "Container", "children": [{"type": "Badge", "label": TEXT}]},
]


def _view():
    screens = [{"name": "Home", "components": COMPONENTS}]
    return MobileAppGenerator("swift").generate(screens)["Views/HomeView.swift"]


def test_strings_read_back():
    strings = re.findall(r'"(?:[^"\\\n]|\\.)*"', _view())
    # These escapes mean the same in Python and Swift.
    assert [ast.literal_eval(s) for s in strings].count(TEXT) == len(COMPONENTS)


@pytest.mark.skipif(shutil.which("swiftc") is None, reason="Swift is not installed")
def test_swift_accepts_the_view(tmp_path):
    path = tmp_path / "HomeView.swift"
    path.write_text(_view(), encoding="utf-8")
    result = subprocess.run(["swiftc", "-parse", str(path)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
