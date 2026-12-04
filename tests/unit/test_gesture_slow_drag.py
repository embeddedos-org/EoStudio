"""A slow drag past the swipe distance is not a tap."""

import math
import random

import pytest

from eostudio.core.prototyping import gestures
from eostudio.core.prototyping.gestures import GestureConfig, GestureRecognizer, GestureType


class _Clock:
    def __init__(self):
        self.ms = 1_000_000.0

    def time(self):
        return self.ms / 1000.0


@pytest.fixture
def clock(monkeypatch):
    c = _Clock()
    monkeypatch.setattr(gestures.time, "time", c.time)
    return c


def _recorder():
    gr = GestureRecognizer()
    seen = []
    for gt in GestureType:
        gr.on_gesture(gt, lambda e, seen=seen: seen.append(e.gesture_type))
    return gr, seen


def _touch(gr, clock, start, end, duration_ms):
    gr.on_touch_start(*start)
    gr.on_touch_move(*end)
    clock.ms += duration_ms
    gr.on_touch_end(*end)


def test_slow_drag_is_not_a_tap(clock):
    gr, seen = _recorder()
    # 200 px in 2000 ms = 0.1 px/ms, under the 0.3 px/ms swipe velocity
    _touch(gr, clock, (0, 0), (200, 0), 2000)
    assert GestureType.TAP not in seen
    assert GestureType.DOUBLE_TAP not in seen


def test_slow_drag_after_a_tap_is_not_a_double_tap(clock):
    gr, seen = _recorder()
    _touch(gr, clock, (10, 10), (10, 10), 50)
    clock.ms += 50
    # 60 px in 220 ms (0.27 px/ms), ending 270 ms after the tap
    _touch(gr, clock, (10, 10), (10, 70), 220)
    assert seen.count(GestureType.TAP) == 1
    assert GestureType.DOUBLE_TAP not in seen


def test_random_touches_classified_by_distance_and_speed(clock):
    cfg = GestureConfig()
    for seed in range(500):
        rng = random.Random(seed)
        gr, seen = _recorder()
        clock.ms += 10_000  # far apart: no double tap from the previous seed
        angle = rng.uniform(0, 2 * math.pi)
        dist = rng.choice([rng.uniform(0, cfg.swipe_threshold * 0.99), rng.uniform(cfg.swipe_threshold, 600)])
        duration = rng.uniform(1, 3000)
        x0, y0 = rng.uniform(0, 500), rng.uniform(0, 500)
        end = (x0 + dist * math.cos(angle), y0 + dist * math.sin(angle))
        _touch(gr, clock, (x0, y0), end, duration)
        final = [g for g in seen if g is not GestureType.PAN]
        moved = math.dist((x0, y0), end)
        speed = moved / duration
        if moved >= cfg.swipe_threshold:
            assert GestureType.TAP not in final, (seed, moved, duration)
            assert GestureType.DOUBLE_TAP not in final, (seed, moved, duration)
            if speed >= cfg.swipe_velocity:
                assert len(final) == 1 and final[0].value.startswith("swipe_"), (seed, final)
            else:
                assert final == [], (seed, final)
        elif duration >= cfg.long_press_duration:
            assert final == [GestureType.LONG_PRESS], (seed, final)
        else:
            assert final == [GestureType.TAP], (seed, final)
