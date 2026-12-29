"""Dragging a keyframe in the timeline moves that keyframe and no other one."""

import gc
import os
import sys
from types import SimpleNamespace

import pytest

tk = pytest.importorskip("tkinter", reason="the timeline needs tkinter")

from eostudio.core.animation.keyframe import KeyframeTrack  # noqa: E402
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
def widget(root):
    """One track with the values 0, 50 and 100 at 0 s, 0.5 s and 1 s."""
    track = KeyframeTrack(property_name="x")
    for time, value in ((0.0, 0.0), (0.5, 50.0), (1.0, 100.0)):
        track.add_keyframe(time, value)
    timeline = AnimationTimeline(name="demo")
    timeline.add_clip(AnimationClip(target_id="card", duration=1.0, tracks=[track]))
    w = TimelineWidget(root)
    w.set_timeline(timeline)
    return w


def drag(widget, value, *times):
    """Press the mouse on the keyframe with *value*, move it to each of *times* and let go."""
    y = widget.RULER_HEIGHT + widget.TRACK_HEIGHT / 2
    start = next(kf.time for kf in keyframes(widget) if kf.value == value)
    widget._on_click(SimpleNamespace(x=widget._time_to_x(start), y=y))
    for time in times:
        widget._on_drag(SimpleNamespace(x=widget._time_to_x(time), y=y))
    widget._on_release(SimpleNamespace(x=widget._time_to_x(times[-1]), y=y))


def keyframes(widget):
    return widget.get_timeline().clips[0].tracks[0].keyframes


def positions(widget):
    return {kf.value: round(kf.time, 3) for kf in keyframes(widget)}


def test_dragging_to_the_start_and_back(widget):
    drag(widget, 50.0, 0.0, 0.25)
    assert positions(widget) == {0.0: 0.0, 50.0: 0.25, 100.0: 1.0}


def test_dragging_past_the_start_and_back(widget):
    drag(widget, 50.0, -0.5, 0.25)
    assert positions(widget) == {0.0: 0.0, 50.0: 0.25, 100.0: 1.0}


def test_dragging_across_another_keyframe(widget):
    drag(widget, 100.0, 0.5, 0.25)
    assert positions(widget) == {0.0: 0.0, 50.0: 0.5, 100.0: 0.25}


def test_the_dragged_keyframe_stays_selected(widget):
    drag(widget, 100.0, 0.5)
    clip, track, index = widget._selected_kf
    assert (clip, track, keyframes(widget)[index].value) == (0, 0, 100.0)


def test_dragging_through_free_space(widget):
    drag(widget, 50.0, 0.6, 0.7)
    assert positions(widget) == {0.0: 0.0, 50.0: 0.7, 100.0: 1.0}
