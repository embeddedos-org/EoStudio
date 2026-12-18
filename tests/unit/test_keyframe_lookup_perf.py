"""Behaviour pins for the O(log n) keyframe lookup and the O(n) recorder trim.

``KeyframeTrack.evaluate`` used to scan every segment and ``add_keyframe``
re-sorted the whole list on each insert; ``ScreenRecorder.trim`` called
``list.index`` inside its loop. These tests compare the faster versions with
the original algorithms so a behaviour change cannot hide behind a speed-up.
"""

import math
import random

import pytest

from eostudio.core.animation.keyframe import EasingFunction, KeyframeTrack, interpolate
from eostudio.core.video.recorder import RecordedFrame, ScreenRecorder


def _linear_scan(track, time):
    """The pre-optimisation ``KeyframeTrack.evaluate``, verbatim."""
    kfs = track.keyframes
    if not kfs:
        return 0.0
    if time <= kfs[0].time:
        return kfs[0].value
    if time >= kfs[-1].time:
        return kfs[-1].value
    for i in range(len(kfs) - 1):
        k0, k1 = kfs[i], kfs[i + 1]
        if k0.time <= time <= k1.time:
            duration = k1.time - k0.time
            if duration == 0:
                return k1.value
            t = (time - k0.time) / duration
            return interpolate(k0.value, k1.value, k1.get_easing_fn()(t))
    return kfs[-1].value


def _random_track(rng, n):
    track = KeyframeTrack("x")
    easings = list(EasingFunction)
    for _ in range(n):
        # Coarse times make duplicate keyframe times common.
        track.add_keyframe(rng.randint(0, n) / 2, rng.uniform(-10, 10), rng.choice(easings))
    return track


@pytest.mark.parametrize("seed", range(20))
def test_evaluate_matches_the_linear_scan(seed):
    rng = random.Random(seed)
    track = _random_track(rng, rng.randint(1, 40))
    probes = [kf.time for kf in track.keyframes] + [rng.uniform(-1, 25) for _ in range(200)]
    for t in probes:
        assert track.evaluate(t) == _linear_scan(track, t), t


def test_nan_time_returns_the_last_value_as_before():
    track = KeyframeTrack("x")
    for t, v in ((0.0, 1.0), (1.0, 2.0), (2.0, 3.0)):
        track.add_keyframe(t, v)
    assert track.evaluate(math.nan) == _linear_scan(track, math.nan) == 3.0


def test_equal_times_keep_insertion_order():
    track = KeyframeTrack("x")
    track.add_keyframe(1.0, "b")
    track.add_keyframe(0.0, "a")
    track.add_keyframe(1.0, "c")
    track.add_keyframe(1.0, "d")
    assert [kf.value for kf in track.keyframes] == ["a", "b", "c", "d"]


def test_add_keyframe_order_matches_a_stable_sort():
    rng = random.Random(7)
    track = KeyframeTrack("x")
    inserted = []
    for i in range(200):
        t = rng.randint(0, 20) / 4
        track.add_keyframe(t, float(i))
        inserted.append((t, float(i)))
    expected = sorted(inserted, key=lambda p: p[0])
    assert [(kf.time, kf.value) for kf in track.keyframes] == expected


def test_trim_renumbers_frames_from_zero():
    rec = ScreenRecorder()
    rec._frames = [RecordedFrame(index=i, timestamp=i * 0.5) for i in range(10)]
    rec.trim(1.0, 3.0)
    assert [f.index for f in rec._frames] == [0, 1, 2, 3, 4]
    assert [f.timestamp for f in rec._frames] == [0.0, 0.5, 1.0, 1.5, 2.0]


def test_trim_numbers_equal_frames_by_position():
    # list.index() used __eq__, so two equal frames both got the first index.
    rec = ScreenRecorder()
    rec._frames = [RecordedFrame(index=0, timestamp=1.0), RecordedFrame(index=0, timestamp=1.0)]
    rec.trim(0.0, 2.0)
    assert [f.index for f in rec._frames] == [0, 1]
