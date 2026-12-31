"""export_gif_frames() fills the requested duration."""

import pytest

from eostudio.core.prototyping.player import PrototypePlayer, PrototypeScreen


def _frames(screens, **kwargs):
    player = PrototypePlayer()
    for i in range(screens):
        player.add_screen(PrototypeScreen(id=f"s{i}", name=f"S{i}"))
    return player.export_gif_frames(**kwargs)


@pytest.mark.parametrize("screens", [1, 2, 3, 7, 40, 75])
def test_frame_count_matches_the_duration(screens):
    frames = _frames(screens, fps=15, duration=5.0)
    assert [frame["frame"] for frame in frames] == list(range(75))
    assert len({frame["screen_id"] for frame in frames}) == screens


def test_screens_get_equal_time():
    ids = [frame["screen_id"] for frame in _frames(7, fps=15, duration=5.0)]
    counts = [ids.count(name) for name in dict.fromkeys(ids)]
    assert max(counts) - min(counts) <= 1


def test_no_screens_gives_no_frames():
    assert _frames(0) == []
