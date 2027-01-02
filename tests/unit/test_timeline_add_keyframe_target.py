import gc
import os
import sys

import pytest

tk = pytest.importorskip("tkinter", reason="the timeline needs tkinter")

from eostudio.core.animation.keyframe import EasingFunction  # noqa: E402
from eostudio.core.animation.timeline import AnimationClip, AnimationTimeline  # noqa: E402
from eostudio.gui.widgets.timeline import TimelineWidget  # noqa: E402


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


@pytest.fixture
def clip():
    c = AnimationClip(target_id="card", delay=1.0, duration=2.0)
    for name in ("x", "y"):
        track = c.add_track(name)
        track.add_keyframe(0.0, 0.0, EasingFunction.LINEAR)
        track.add_keyframe(2.0, 200.0, EasingFunction.LINEAR)
    return c


@pytest.fixture
def widget(root, clip):
    timeline = AnimationTimeline(name="demo")
    timeline.add_clip(clip)
    w = TimelineWidget(root)
    w.set_timeline(timeline)
    return w


def _keyframes(track):
    return [(kf.time, kf.value) for kf in track.keyframes]


def test_the_keyframe_goes_to_the_playhead_in_the_selected_track(widget, clip):
    widget.set_time(1.5)
    widget._selected_kf = (0, 1, 1)
    widget._add_keyframe_at_cursor()
    assert _keyframes(clip.tracks[0]) == [(0.0, 0.0), (2.0, 200.0)]
    assert _keyframes(clip.tracks[1]) == [(0.0, 0.0), (0.5, 50.0), (2.0, 200.0)]
    assert widget._selected_kf == (0, 1, 1)


def test_the_first_track_is_used_without_a_selection(widget, clip):
    widget.set_time(0.25)  # before the clip starts
    widget._add_keyframe_at_cursor()
    assert _keyframes(clip.tracks[0]) == [(0.0, 0.0), (0.0, 0.0), (2.0, 200.0)]
