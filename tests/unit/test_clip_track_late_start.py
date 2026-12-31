"""A clip must play the whole of a track whose first keyframe is later than 0."""

from __future__ import annotations

import pytest

from eostudio.core.animation.keyframe import EasingFunction
from eostudio.core.animation.timeline import AnimationClip, Direction


def _clip(first: float, last: float, direction: Direction = Direction.NORMAL) -> AnimationClip:
    clip = AnimationClip(target_id="box", duration=1.0, direction=direction)
    track = clip.add_track("x")
    track.add_keyframe(first, 0.0, EasingFunction.LINEAR)
    track.add_keyframe(last, 100.0, EasingFunction.LINEAR)
    return clip


@pytest.mark.parametrize("first, last", [(0.0, 1.0), (0.0, 0.5), (0.5, 1.0), (2.0, 5.0)])
def test_track_plays_from_first_to_last_keyframe(first: float, last: float) -> None:
    clip = _clip(first, last)

    assert [clip.evaluate(t)["x"] for t in (0.0, 0.25, 0.5, 0.75, 1.0)] == pytest.approx([0, 25, 50, 75, 100])


def test_reversed_track_plays_from_last_to_first_keyframe() -> None:
    clip = _clip(0.5, 1.0, Direction.REVERSE)

    assert [clip.evaluate(t)["x"] for t in (0.0, 0.5, 1.0)] == pytest.approx([100, 50, 0])
