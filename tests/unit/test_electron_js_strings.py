"""App and screen names are escaped in the JavaScript of the Electron export."""

import ast
import re
import shutil
import subprocess

import pytest

from eostudio.codegen.desktop import DesktopAppGenerator

SCREEN = "What's \\ new"
FILES = DesktopAppGenerator("electron").generate([{"name": SCREEN, "components": []}], "Tom's Notes")
STRING = r"('(?:[^'\\\n]|\\.)*')"


def _strings(pattern, source):
    # These escapes mean the same in Python and JavaScript.
    return [ast.literal_eval(s) for s in re.findall(pattern + STRING, source)]


def test_names_read_back_from_main_js():
    main = FILES["main.js"]
    assert SCREEN in _strings("label: ", main)
    assert "About Tom's Notes" in _strings("label: ", main)
    assert _strings("title: ", main) == ["Tom's Notes"]
    assert _strings(r"setToolTip\(", main) == ["Tom's Notes"]
    assert _strings("return { screen: ", main) == [SCREEN]


def test_menu_and_page_use_the_same_screen_id():
    sent = _strings("'navigate', ", FILES["main.js"])
    assert sent == _strings(r"const screens = \[", FILES["renderer.js"])


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
@pytest.mark.parametrize("name", ["main.js", "renderer.js"])
def test_node_accepts_the_file(tmp_path, name):
    path = tmp_path / name
    path.write_text(FILES[name], encoding="utf-8")
    result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
