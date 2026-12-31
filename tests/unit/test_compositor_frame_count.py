"""render_all_frames() must return fps * duration frames, each at its exact time."""

from __future__ import annotations

import pytest

from eostudio.core.video.compositor import VideoCompositor


@pytest.mark.parametrize("fps, duration", [(30, 10.0), (30, 1.0), (24, 10.0), (60, 2.0), (25, 4.0), (30, 0.5)])
def test_frame_count_matches_the_duration(fps: int, duration: float) -> None:
    frames = VideoCompositor(fps=fps, duration=duration).render_all_frames()

    assert len(frames) == fps * duration


def test_frame_times_do_not_drift() -> None:
    frames = VideoCompositor(fps=30, duration=10.0).render_all_frames()

    assert [f["time"] for f in frames] == [i / 30 for i in range(300)]
