import gc
import os
import sys

import pytest

tk = pytest.importorskip("tkinter", reason="the IDE editor needs tkinter")

from eostudio.gui.editors import ide_editor  # noqa: E402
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


@pytest.fixture
def ide(root, tmp_path):
    editor = IDEEditor(root, workspace=str(tmp_path))
    for name in ("a", "b", "c"):
        path = tmp_path / f"{name}.txt"
        path.write_text(f"text of {name}\n", encoding="utf-8")
        editor.open_file(str(path))
    return editor


def _shown(ide):
    return ide._tabs[ide._active_tab].title, ide._editor.get("1.0", "end-1c")


def test_closing_the_active_tab_shows_the_neighbours_own_text(ide, tmp_path):
    ide.close_tab()
    assert _shown(ide) == ("b.txt", "text of b")
    ide.save()
    assert (tmp_path / "b.txt").read_text(encoding="utf-8") == "text of b\n"


def test_closing_a_background_tab_keeps_the_active_text(ide):
    ide._editor.insert("1.0", "edited ")
    ide.close_tab(0)
    assert _shown(ide) == ("c.txt", "edited text of c")


def test_saving_a_background_tab_on_close_writes_its_own_text(ide, tmp_path, monkeypatch):
    ide._tabs[0].content = "edited a\n"
    ide._tabs[0].modified = True
    monkeypatch.setattr(ide_editor.messagebox, "askyesnocancel", lambda *a, **k: True)
    ide.close_tab(0)
    assert (tmp_path / "a.txt").read_text(encoding="utf-8") == "edited a\n"
    assert ide._tabs[ide._active_tab].title == "b.txt"
    assert [tab.content.strip() for tab in ide._tabs] == ["text of b", "text of c"]
