import gc
import os
import sys
from types import SimpleNamespace

import pytest

tk = pytest.importorskip("tkinter", reason="the simulation editor needs tkinter")

from eostudio.gui.editors.simulation_editor import BLOCK_CATALOG, SimulationEditor  # noqa: E402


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


def test_lookup_table_points_can_be_edited(root):
    editor = SimulationEditor(root)
    editor._set_tool("lookup")
    editor._click(SimpleNamespace(x=30, y=40))
    block = editor._blocks[0]
    labels = [row.winfo_children()[0].cget("text") for row in editor._pw if row.winfo_class() == "Frame"]
    assert labels == ["Type", "Label", "X", "Y", "Inputs", "Outputs"]

    editor._pchg("inputs", "0 5 9")
    editor._pchg("outputs", "1 2 3")
    assert block["params"] == {"inputs": "0 5 9", "outputs": "1 2 3"}
    assert (block["x"], block["y"]) == (30, 40)


def test_no_block_parameter_shares_a_name_with_a_block_field():
    for _, label, _, _, params in BLOCK_CATALOG:
        assert not {name.lower() for name in params} & {"type", "label", "x", "y"}, label
