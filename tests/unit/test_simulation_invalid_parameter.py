import gc
import os
import sys
from types import SimpleNamespace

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


@pytest.fixture
def editor(root):
    return SimulationEditor(root)


def _place(editor, tool):
    editor._set_tool(tool)
    editor._click(SimpleNamespace(x=10, y=10))
    return editor._blocks[-1]["params"]


def test_text_in_a_numeric_parameter_is_ignored(editor):
    params = _place(editor, "sine")
    editor._pchg("freq", "3")
    for text in ("2 Hz", "", "abc"):
        editor._pchg("freq", text)
        assert params["freq"] == 3.0
    editor._step()
    assert editor._sim_data[0] == [0.0]


def test_text_parameters_are_stored_as_typed(editor):
    assert _place(editor, "sum") == {"signs": "++"}
    editor._pchg("signs", "+-")
    assert editor._blocks[-1]["params"] == {"signs": "+-"}
    _place(editor, "transfer_fn")
    editor._pchg("den", "1 2 1")
    assert editor._blocks[-1]["params"]["den"] == "1 2 1"
