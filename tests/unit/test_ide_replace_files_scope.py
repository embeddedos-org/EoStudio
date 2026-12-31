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


def test_replace_only_edits_files_that_search_lists(ide, tmp_path):
    names = ["app.py", "pkg/mod.py", ".venv/lib.py", ".github/ci.py", "node_modules/dep.py"]
    for name in names:
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        path.write_text("old_name", encoding="utf-8")
    ide._srch_var.set("old_name")
    ide._repl_var.set("new_name")

    ide._do_search_files()
    listed = {path for path, _line in ide._search_match_data}
    ide._do_replace_files()

    changed = {str(tmp_path / n) for n in names if (tmp_path / n).read_text(encoding="utf-8") == "new_name"}
    assert {os.path.normpath(p) for p in listed} == {os.path.normpath(p) for p in changed}
    assert len(changed) == 2
