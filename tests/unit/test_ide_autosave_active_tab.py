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


def test_auto_save_writes_the_text_in_the_editor(root, tmp_path, monkeypatch):
    path = tmp_path / "a.txt"
    path.write_text("old\n", encoding="utf-8")
    ide = IDEEditor(root, workspace=str(tmp_path))
    ide.open_file(str(path))
    ide._editor.insert("1.0", "new text, ")
    tab = ide._tabs[ide._active_tab]
    tab.modified = True  # what the <<Modified>> event does once the event loop runs

    pending = []
    monkeypatch.setattr(ide, "after", lambda ms, callback: pending.append(callback))
    ide._start_auto_save()
    pending[0]()

    assert path.read_text(encoding="utf-8") == "new text, old\n"
    assert tab.modified is False
