import gc
import os
import sys

import pytest

tk = pytest.importorskip("tkinter", reason="the simulation editor needs tkinter")

from eostudio.gui.editors.simulation_editor import SimulationEditor  # noqa: E402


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


def test_each_expression_is_evaluated_on_its_own(root):
    editor = SimulationEditor(root)
    for expression in ("1+1", "linspace(0, 1, 3)", "oops(", "max(3, 4)"):
        editor._console.insert("end", expression)
        assert editor._eval_console(None) == "break"
    lines = editor._console.get("1.0", "end-1c").split("\n")
    assert lines[:4] == [">> 1+1", "2", ">> linspace(0, 1, 3)", "[0.0, 0.5, 1.0]"]
    assert lines[5].startswith("Error: ")
    assert lines[-3:] == [">> max(3, 4)", "4", ">> "]
