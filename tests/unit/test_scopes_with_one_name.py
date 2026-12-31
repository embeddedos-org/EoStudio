"""SimulationModel.run() returns a signal for every scope in the model."""

from __future__ import annotations

import pytest

from eostudio.core.simulation.engine import GainBlock, ScopeBlock, SimulationModel, SourceBlock


def _results(first, second):
    model = SimulationModel(dt=0.5, duration=1.0)
    model.add_block(SourceBlock("src", signal_type="constant", amplitude=1.0))
    model.add_block(GainBlock("gain", gain=5.0))
    model.add_block(ScopeBlock("scope_in", name=first))
    model.add_block(ScopeBlock("scope_out", name=second))
    model.connect("src", "gain")
    model.connect("src", "scope_in")
    model.connect("gain", "scope_out")
    return {name: signal.values for name, signal in model.run().items()}


@pytest.mark.parametrize("name", ["Scope", ""])
def test_scopes_with_the_same_name(name):
    assert _results(name, name) == {name: [1.0, 1.0], "scope_out": [5.0, 5.0]}


def test_scopes_with_different_names():
    assert _results("In", "Out") == {"In": [1.0, 1.0], "Out": [5.0, 5.0]}
