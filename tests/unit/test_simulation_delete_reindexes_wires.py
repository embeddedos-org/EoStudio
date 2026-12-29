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


def test_deleting_a_block_keeps_the_other_wires_and_signals(root):
    editor = SimulationEditor(root)
    for i, tool in enumerate(("noise", "sine", "gain", "scope")):
        editor._set_tool(tool)
        editor._click(SimpleNamespace(x=100 * i, y=50))
    editor._conns = [(0, 3), (1, 2), (2, 3)]
    editor._sim_data = {0: [0.0], 1: [1.0], 2: [2.0], 3: [3.0]}

    editor._sel = 0
    editor._del_block()

    label = [block["label"] for block in editor._blocks]
    assert [(label[f], label[t]) for f, t in editor._conns] == [("Sine", "Gain"), ("Gain", "Scope")]
    assert {label[i]: data for i, data in editor._sim_data.items()} == {"Sine": [1.0], "Gain": [2.0], "Scope": [3.0]}
