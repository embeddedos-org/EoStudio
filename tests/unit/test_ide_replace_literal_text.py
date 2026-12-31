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
def ide(root, tmp_path, monkeypatch):
    monkeypatch.setattr(ide_editor.messagebox, "showinfo", lambda *a, **k: None)
    editor = IDEEditor(root, workspace=str(tmp_path))
    editor._on_activity_click("search")
    return editor


@pytest.mark.parametrize("replacement", [r"C:\new", r"C:\data", r"\1", r"\g<0>"])
def test_literal_replacement_is_inserted_as_typed(ide, tmp_path, replacement):
    path = tmp_path / "a.txt"
    path.write_text("path = HERE", encoding="utf-8")
    ide._srch_var.set("HERE")
    ide._repl_var.set(replacement)
    ide._do_replace_files()
    assert path.read_text(encoding="utf-8") == "path = " + replacement


def test_regex_replacement_still_expands_groups(ide, tmp_path):
    path = tmp_path / "a.txt"
    path.write_text("key=value", encoding="utf-8")
    ide._srch_regex.set(True)
    ide._srch_var.set(r"(\w+)=(\w+)")
    ide._repl_var.set(r"\2=\1")
    ide._do_replace_files()
    assert path.read_text(encoding="utf-8") == "value=key"
