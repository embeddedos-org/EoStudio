import gc
import os
import sys
import math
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
    widget._draw_scope = lambda: None  # not under test
    return widget


def _simulate(editor, blocks, wires, steps):
    editor._blocks.clear()
    for i, (tool, params) in enumerate(blocks):
        editor._set_tool(tool)
        editor._click(SimpleNamespace(x=100 * i, y=50))
        editor._blocks[-1]["params"].update(params)
    editor._conns = list(wires)
    editor._reset()
    for _ in range(steps):
        editor._step()
    return editor._sim_data


def test_a_signal_passes_through_a_chain_in_any_block_order(editor):
    data = _simulate(editor, [("scope", {}), ("gain", {"gain": 3.0}), ("sine", {})], [(1, 0), (2, 1)], 20)
    sine = [math.sin(2 * math.pi * n * 0.01) for n in range(20)]
    assert data[2] == pytest.approx(sine)
    assert data[1] == data[0] == pytest.approx([3 * v for v in sine])


def test_block_output(editor):
    for tool, params, inputs, expected in (
        ("sum", {"signs": "+-"}, [5.0, 2.0], 3.0),
        ("product", {}, [5.0, 2.0], 10.0),
        ("comparator", {"op": "<", "threshold": 1.0}, [0.5], 1.0),
        ("comparator", {}, [-0.5], 0.0),
        ("switch", {"threshold": 0.0}, [7.0, 1.0, 9.0], 7.0),
        ("switch", {"threshold": 0.0}, [7.0, -1.0, 9.0], 9.0),
        ("saturation", {}, [4.0], 1.0),
        ("dead_zone", {}, [0.05], 0.0),
        ("dead_zone", {}, [1.1], 1.0),
        ("lookup", {}, [1.5], 2.5),
        ("lookup", {}, [8.0], 4.0),
        ("gain", {}, [], 0.0),
        ("transfer_fn", {"den": "a b"}, [1.0], 0.0),
    ):
        blocks = [("constant", {"value": v}) for v in inputs] + [(tool, params)]
        wires = [(i, len(inputs)) for i in range(len(inputs))]
        assert _simulate(editor, blocks, wires, 1)[len(inputs)] == [pytest.approx(expected)], (tool, params, inputs)


def test_integrator_derivative_and_delay(editor):
    blocks = [("constant", {"value": 2.0}), ("integrator", {"ic": 1.0}), ("derivative", {}), ("delay", {"delay": 0.03})]
    data = _simulate(editor, blocks, [(0, 1), (1, 2), (1, 3)], 6)
    assert data[1] == pytest.approx([1.0, 1.02, 1.04, 1.06, 1.08, 1.10])
    assert data[2] == pytest.approx([0.0, 2.0, 2.0, 2.0, 2.0, 2.0])
    assert data[3] == pytest.approx([0.0, 0.0, 0.0, 1.0, 1.02, 1.04])


def test_first_order_transfer_function_follows_the_exact_step_response(editor):
    data = _simulate(editor, [("constant", {}), ("transfer_fn", {})], [(0, 1)], 301)
    assert data[1][300] == pytest.approx(1 - math.exp(-3.0), abs=0.001)


def test_feedback_loop(editor):
    # y' = -y with y(0) = 1, for both placement orders
    for blocks, wires in (
        ([("integrator", {"ic": 1.0}), ("gain", {"gain": -1.0})], [(0, 1), (1, 0)]),
        ([("gain", {"gain": -1.0}), ("integrator", {"ic": 1.0})], [(0, 1), (1, 0)]),
    ):
        data = _simulate(editor, blocks, wires, 101)
        y = data[0 if blocks[0][0] == "integrator" else 1]
        assert y[100] == pytest.approx(math.exp(-1.0), abs=0.003)


def test_a_loop_of_gains_uses_the_previous_sample(editor):
    blocks = [("constant", {}), ("sum", {}), ("gain", {"gain": 0.5})]
    assert _simulate(editor, blocks, [(0, 1), (2, 1), (1, 2)], 3)[1] == pytest.approx([1.0, 1.5, 1.75])
