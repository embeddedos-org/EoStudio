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


def test_theme_switch_keeps_the_open_file_and_unsaved_edits(root, tmp_path):
    path = tmp_path / "a.txt"
    path.write_text("important\n", encoding="utf-8")
    ide = IDEEditor(root, workspace=str(tmp_path))
    ide.open_file(str(path))
    ide._editor.insert("1.0", "very ")

    ide.switch_theme()

    assert ide._editor.get("1.0", "end-1c") == "very important"
    ide.save()
    assert path.read_text(encoding="utf-8") == "very important\n"
