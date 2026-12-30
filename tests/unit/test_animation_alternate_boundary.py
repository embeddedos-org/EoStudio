"""An alternating clip is continuous where one iteration ends and the next begins."""

import pytest

from eostudio.core.animation.keyframe import EasingFunction
from eostudio.core.animation.timeline import AnimationClip, Direction


def _clip(duration, direction):
    clip = AnimationClip("box", duration=duration, iterations=-1, direction=direction)
    track = clip.add_track("x")
    track.add_keyframe(0, 0.0, EasingFunction.LINEAR)
    track.add_keyframe(duration, 1.0, EasingFunction.LINEAR)
    return clip


@pytest.mark.parametrize("duration", [0.1, 0.2, 0.3, 0.4, 0.6, 0.8, 1.1])
@pytest.mark.parametrize("direction", [Direction.ALTERNATE, Direction.ALTERNATE_REVERSE])
def test_alternating_clip_never_jumps(duration, direction):
    clip = _clip(duration, direction)
    for frame in range(600):
        phase = (frame / 60 / duration) % 2
        expected = phase if phase <= 1 else 2 - phase
        if direction == Direction.ALTERNATE_REVERSE:
            expected = 1 - expected
        assert clip.evaluate(frame / 60)["x"] == pytest.approx(expected, abs=1e-6), frame


def test_a_normal_clip_starts_again_at_the_boundary():
    assert _clip(0.1, Direction.NORMAL).evaluate(0.5)["x"] == pytest.approx(0.0)
