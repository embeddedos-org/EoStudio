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


@pytest.mark.parametrize("data, eol", [(b"one\r\ntwo\r\n", "CRLF"), (b"one\ntwo\n", "LF")])
def test_saving_keeps_the_line_endings(root, tmp_path, data, eol):
    path = tmp_path / "a.txt"
    path.write_bytes(data)
    ide = IDEEditor(root, workspace=str(tmp_path))
    ide.open_file(str(path))

    assert ide._tabs[ide._active_tab].eol == eol
    assert ide._editor.get("1.0", "end-1c") == "one\ntwo"
    ide.save()
    assert path.read_bytes() == data
