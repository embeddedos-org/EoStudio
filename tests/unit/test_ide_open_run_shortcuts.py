import gc
import os
import sys

import pytest

tk = pytest.importorskip("tkinter", reason="the IDE editor needs tkinter")

from eostudio.gui.editors import ide_editor  # noqa: E402
from eostudio.gui.editors.ide_editor import SHORTCUTS, IDEEditor  # noqa: E402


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


@pytest.fixture
def handlers(root, tmp_path, monkeypatch):
    bound = {}
    monkeypatch.setattr(root, "bind", lambda sequence, handler: bound.__setitem__(sequence, handler))
    bound["ide"] = IDEEditor(root, workspace=str(tmp_path))
    return bound


def test_every_shortcut_is_bound(handlers):
    assert set(SHORTCUTS) - set(handlers) == set()


def test_ctrl_o_asks_for_a_file_and_opens_it(handlers, tmp_path, monkeypatch):
    path = tmp_path / "a.txt"
    path.write_text("hello\n", encoding="utf-8")
    monkeypatch.setattr(ide_editor.filedialog, "askopenfilename", lambda **k: str(path))
    handlers["<Control-o>"](None)
    ide = handlers["ide"]
    assert ide._tabs[ide._active_tab].path == str(path)


def test_f5_runs_the_current_file(handlers, monkeypatch):
    shown = []
    monkeypatch.setattr(ide_editor.messagebox, "showinfo", lambda title, text, **k: shown.append(text))
    handlers["<F5>"](None)  # the welcome tab has no file yet
    assert shown == ["Save the file first."]
