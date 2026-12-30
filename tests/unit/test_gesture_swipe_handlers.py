"""Handlers generated for several gestures can stand in one script."""

import re
import shutil
import subprocess

import pytest

from eostudio.core.prototyping.gestures import GestureRecognizer, GestureType

GESTURES = [
    GestureType.LONG_PRESS,
    GestureType.LONG_PRESS,
    GestureType.SWIPE_LEFT,
    GestureType.SWIPE_RIGHT,
    GestureType.SWIPE_UP,
    GestureType.SWIPE_DOWN,
]


def _script():
    recognizer = GestureRecognizer()
    return "\n".join(recognizer.generate_js_handler(gesture, "go();") for gesture in GESTURES)


def test_every_declaration_is_inside_its_own_block():
    depth, scope, declared = 0, 0, []
    for token in re.findall(r"[{}]|\blet (?:pressTimer|startX)", _script()):
        if token == "{":
            scope += depth == 0
            depth += 1
        elif token == "}":
            depth -= 1
        else:
            assert depth == 1, token
            declared.append(scope)
    assert depth == 0
    assert len(declared) == len(set(declared)) == len(GESTURES)


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_node_accepts_the_combined_script(tmp_path):
    script = tmp_path / "handlers.js"
    script.write_text(_script(), encoding="utf-8")
    result = subprocess.run(["node", "--check", str(script)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
