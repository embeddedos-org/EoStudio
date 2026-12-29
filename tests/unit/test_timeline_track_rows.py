import gc
import os
import sys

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


def _clip(target, *properties):
    clip = AnimationClip(target_id=target, duration=1.0)
    for prop in properties:
        track = KeyframeTrack(property_name=prop)
        track.add_keyframe(0.0, 0.0)
        track.add_keyframe(1.0, 1.0)
        clip.tracks.append(track)
    return clip


@pytest.fixture
def widget(root):
    timeline = AnimationTimeline(name="demo")
    for clip in (_clip("card", "x", "y"), _clip("title", "opacity"), _clip("menu", "x", "y", "scale")):
        timeline.add_clip(clip)
    w = TimelineWidget(root)
    w.set_timeline(timeline)
    return w


def test_every_track_has_its_own_row(widget):
    header = widget._header_canvas
    rows = {
        header.itemcget(i, "text"): (header.coords(i)[1] - widget.RULER_HEIGHT) // widget.TRACK_HEIGHT
        for i in header.find_all()
        if header.type(i) == "text"
    }
    assert rows == {"card.x": 0, "card.y": 1, "title.opacity": 2, "menu.x": 3, "menu.y": 4, "menu.scale": 5}


def test_clicking_a_keyframe_selects_the_one_that_is_drawn_there(widget):
    canvas = widget._canvas
    for clip_index, tracks in enumerate((2, 1, 3)):
        for track_index in range(tracks):
            key = (clip_index, track_index, 1)
            x0, y0, x1, y1 = canvas.coords("kf_%d_%d_%d" % key)
            assert widget._hit_test_keyframe((x0 + x1) / 2, (y0 + y1) / 2) == key
