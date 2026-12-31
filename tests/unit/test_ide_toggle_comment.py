import gc
import os
import sys

import pytest

tk = pytest.importorskip("tkinter", reason="the IDE editor needs tkinter")

from eostudio.gui.editors.ide_editor import IDEEditor  # noqa: E402


@pytest.fixture
def root():
    if sys.platform == "darwin" and os.environ.get("CI"):
        pytest.skip("no window server on macOS CI runners")
    try:
        r = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"no display available: {exc}")
    r.withdraw()
    yield r
    r.destroy()
    gc.collect()  # free the interpreter here: Tcl aborts if another thread's collection does it


@pytest.mark.parametrize(
    "name, before, after",
    [
        ("a.py", "    x = 1", "    # x = 1"),
        ("a.py", "    # x = 1", "    x = 1"),
        ("a.py", "#x = 1", "x = 1"),
        ("a.js", "let x;", "// let x;"),
        ("a.css", "a { color: red }", "a { color: red }"),
        ("a.html", "<p>hi</p>", "<p>hi</p>"),
    ],
)
def test_toggle_comment(root, tmp_path, name, before, after):
    path = tmp_path / name
    path.write_text(before, encoding="utf-8")
    ide = IDEEditor(root, workspace=str(tmp_path))
    ide.open_file(str(path))
    ide._editor.mark_set("insert", "1.0")
    ide.toggle_comment()
    assert ide._editor.get("1.0", "end-1c") == after
