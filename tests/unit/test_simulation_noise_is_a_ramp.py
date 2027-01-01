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


def test_noise_has_no_trend_and_can_be_repeated(root):
    editor = SimulationEditor(root)
    block = {"type": "noise", "params": {"amp": 0.5}}
    samples = [editor._eval_block(block, n * 0.01) for n in range(1000)]
    assert samples == [editor._eval_block(block, n * 0.01) for n in range(1000)]

    assert -0.5 <= min(samples) < -0.45 and 0.45 < max(samples) <= 0.5
    mean = sum(samples) / len(samples)
    variance = sum((v - mean) ** 2 for v in samples)
    for lag in range(1, 21):
        correlation = sum((a - mean) * (b - mean) for a, b in zip(samples, samples[lag:])) / variance
        assert abs(correlation) < 0.15, lag
