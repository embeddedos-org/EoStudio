"""SpringSimulator.sample(), evaluate() and estimated_duration() take a whole
number of fixed steps.

They used to add ``dt = 1 / fps`` to a float clock and compare it with the
requested duration. 1/60 added 60 times is not exactly 1.0, so the number of
steps depended on rounding: ``sample(1.0, fps=60)`` stopped one frame short of
t = 1.0, and ``evaluate(1.0)`` (120 steps per second) took 121 steps.
"""

from __future__ import annotations

import math

import pytest

from eostudio.core.animation.spring import SpringConfig, SpringSimulator

FPS_VALUES = (24, 25, 30, 50, 60, 90, 120, 144)
DURATIONS = (0.1, 0.25, 0.5, 1.0, 1.5, 2.0, 3.0, 5.0)


def _never_rests() -> SpringConfig:
    # A soft, lightly damped spring: still moving after 5 s, so no loop ends
    # early because the spring came to rest.
    return SpringConfig(stiffness=2.0, damping=0.1, mass=1.0)


def _whole_ticks(seconds: float, rate: int) -> int:
    """Ticks of 1/rate s in ``seconds``, without float noise (0.1 * 30 is 3)."""
    return math.floor(seconds * rate + 1e-9)


def _ticks_to_reach(seconds: float, rate: int) -> int:
    """Ticks of 1/rate s needed to reach ``seconds`` (0.51 s at 120/s is 62)."""
    return math.ceil(seconds * rate - 1e-9)


def _stepped(n: int, dt: float, config: SpringConfig) -> float:
    sim = SpringSimulator(0.0, 100.0, config)
    for _ in range(n):
        sim.step(dt)
    return sim.position


@pytest.mark.parametrize("fps", FPS_VALUES)
@pytest.mark.parametrize("duration", DURATIONS)
def test_sample_has_one_frame_per_tick_including_the_last(fps: int, duration: float) -> None:
    samples = SpringSimulator(0.0, 100.0, _never_rests()).sample(duration, fps=fps)
    frames = _whole_ticks(duration, fps)
    assert len(samples) == frames + 1
    assert samples[0] == (0.0, 0.0)
    assert samples[-1][0] == pytest.approx(frames / fps, abs=1e-12)
    assert samples[-1][0] <= duration + 1e-12
    for i, (t, _value) in enumerate(samples):
        assert t == pytest.approx(i / fps, abs=1e-12)


@pytest.mark.parametrize("fps", FPS_VALUES)
@pytest.mark.parametrize("duration", DURATIONS)
def test_sample_values_are_the_stepped_positions(fps: int, duration: float) -> None:
    config = _never_rests()
    samples = SpringSimulator(0.0, 100.0, config).sample(duration, fps=fps)
    last = len(samples) - 1
    assert samples[-1][1] == _stepped(last, 1.0 / fps, config)


@pytest.mark.parametrize("steps_per_second", FPS_VALUES)
@pytest.mark.parametrize("time", DURATIONS)
def test_evaluate_takes_time_times_rate_steps(steps_per_second: int, time: float) -> None:
    config = _never_rests()
    value = SpringSimulator(0.0, 100.0, config).evaluate(time, steps_per_second=steps_per_second)
    n = _ticks_to_reach(time, steps_per_second)
    assert value == _stepped(n, 1.0 / steps_per_second, config)


def test_evaluate_between_ticks_takes_the_next_tick() -> None:
    config = _never_rests()
    # 0.51 s at 120 steps/s is 61.2 steps: the spring is advanced to tick 62.
    value = SpringSimulator(0.0, 100.0, config).evaluate(0.51, steps_per_second=120)
    assert value == _stepped(62, 1.0 / 120, config)


def test_evaluate_and_sample_at_or_before_zero() -> None:
    sim = SpringSimulator(0.0, 100.0, _never_rests())
    assert sim.evaluate(0.0) == 0.0
    assert sim.evaluate(-1.0) == 0.0
    assert sim.sample(0.0, fps=60) == [(0.0, 0.0)]
    assert sim.sample(-1.0, fps=60) == []


@pytest.mark.parametrize("steps_per_second", FPS_VALUES)
@pytest.mark.parametrize("max_time", DURATIONS)
def test_estimated_duration_never_steps_past_max_time(
    steps_per_second: int, max_time: float, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = []
    original = SpringSimulator.step

    def counting_step(self: SpringSimulator, dt: float) -> float:
        calls.append(dt)
        return original(self, dt)

    monkeypatch.setattr(SpringSimulator, "step", counting_step)
    sim = SpringSimulator(0.0, 100.0, _never_rests())
    assert sim.estimated_duration(steps_per_second=steps_per_second, max_time=max_time) == max_time
    assert len(calls) == _ticks_to_reach(max_time, steps_per_second)


def test_estimated_duration_of_a_spring_that_settles() -> None:
    config = SpringConfig.stiff()
    sim = SpringSimulator(0.0, 100.0, config)
    probe = SpringSimulator(0.0, 100.0, config)
    n = 0
    while not probe.at_rest:
        probe.step(1.0 / 120)
        n += 1
    assert sim.estimated_duration(steps_per_second=120) == pytest.approx(n / 120, abs=1e-12)
    assert 0.0 < n / 120 < 10.0


def test_sample_still_ends_when_the_spring_settles() -> None:
    samples = SpringSimulator(0.0, 100.0, SpringConfig.stiff()).sample(10.0, fps=60)
    assert samples[-1][1] == 100.0
    assert len(samples) < 10 * 60
