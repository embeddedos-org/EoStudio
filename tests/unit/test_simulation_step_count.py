"""SimulationModel.run() must take duration / dt steps, whatever float division gives."""

from __future__ import annotations

import pytest

from eostudio.core.simulation.engine import ScopeBlock, SimulationModel


@pytest.mark.parametrize(
    "dt, duration, steps",
    [(0.1, 0.3, 3), (0.01, 0.29, 29), (0.01, 0.57, 57), (0.01, 10.0, 1000), (0.1, 0.35, 3), (0.5, 0.4, 0)],
)
def test_number_of_samples(dt: float, duration: float, steps: int) -> None:
    model = SimulationModel(dt=dt, duration=duration)
    model.add_block(ScopeBlock(block_id="scope", name="out"))

    assert model.run()["out"].num_samples() == steps
