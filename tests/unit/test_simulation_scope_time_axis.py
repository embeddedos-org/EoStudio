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
    widget = SimulationEditor(root)
    widget._scope_cv.winfo_width = lambda: 450  # the window is hidden; the axis is 400 pixels long
    widget._scope_cv.winfo_height = lambda: 150
    widget._dt_var.set("0.5")
    widget._set_tool("step")
    widget._click(SimpleNamespace(x=10, y=10))
    return widget


def _seconds(editor):
    scope = editor._scope_cv
    lines = [i for i in scope.find_all() if scope.type(i) == "line" and scope.itemcget(i, "fill") == "#89b4fa"]
    return [(x - 40) / 400 * editor._sim_dur for x in scope.coords(lines[0])[::2]]


def test_samples_are_drawn_at_their_time(editor):
    for _ in range(4):
        editor._step()
    assert _seconds(editor) == pytest.approx([0.0, 0.5, 1.0, 1.5])


def test_a_full_run_fills_the_axis_and_later_samples_stay_out(editor):
    for _ in range(14):
        editor._step()
    assert _seconds(editor) == pytest.approx([n * 0.5 for n in range(11)])
