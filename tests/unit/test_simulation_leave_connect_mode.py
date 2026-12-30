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


def test_the_button_switches_connect_mode_on_and_off(root):
    editor = SimulationEditor(root)
    for i, tool in enumerate(("sine", "gain", "scope")):
        editor._set_tool(tool)
        editor._click(SimpleNamespace(x=100 * i, y=50))

    button = editor._connect_btn
    button.invoke()
    assert button.cget("text") == "Leave Connect Mode"
    for x in (10, 110, 110, 210):
        editor._click(SimpleNamespace(x=x, y=60))
    assert editor._conns == [(0, 1), (1, 2)]

    button.invoke()
    assert button.cget("text") == "Connect Mode"
    editor._click(SimpleNamespace(x=10, y=60))
    editor._drag(SimpleNamespace(x=60, y=160))
    assert editor._sel == 0
    assert (editor._blocks[0]["x"], editor._blocks[0]["y"]) == (50, 150)

    button.invoke()
    editor._set_tool("sum")
    assert button.cget("text") == "Connect Mode"
