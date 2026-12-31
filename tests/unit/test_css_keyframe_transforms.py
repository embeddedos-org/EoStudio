"""CSS keyframes must use the transform function each animated property needs."""

import re

import pytest
from eostudio.codegen.react_motion import ReactMotionGenerator
from eostudio.core.animation.presets import get_preset
from eostudio.core.animation.timeline import AnimationClip, AnimationTimeline


def _blocks(clip):
    """Map each percentage in the generated @keyframes rule to its declarations."""
    timeline = AnimationTimeline(name="t")
    timeline.add_clip(clip)
    css = ReactMotionGenerator(library="css").generate(timeline, [])["src/animations/keyframes.css"]
    blocks = re.findall(r"^  (\d+)% \{ (.*) \}$", css, re.M)
    assert len(blocks) == len(dict(blocks))
    return {int(pct): dict(d.split(": ", 1) for d in body.rstrip(";").split("; ")) for pct, body in blocks}


def _clip(**tracks):
    clip = AnimationClip(target_id="box", duration=1.0)
    for name, keyframes in tracks.items():
        track = clip.add_track(name)
        for time, value in keyframes:
            track.add_keyframe(time, value)
    return clip


@pytest.mark.parametrize(
    "prop,expected",
    [("x", "translateX(5.0px)"), ("y", "translateY(5.0px)"), ("scale", "scale(5.0)"), ("rotation", "rotate(5.0deg)")],
)
def test_each_property_uses_its_own_function(prop, expected):
    blocks = _blocks(_clip(**{prop: [(0.0, 0.0), (1.0, 5.0)]}))

    assert blocks[100] == {"transform": expected}


def test_transforms_at_the_same_time_are_combined():
    blocks = _blocks(_clip(x=[(0.0, 0.0), (1.0, 10.0)], y=[(0.0, 0.0), (1.0, 20.0)], opacity=[(0.0, 0.0), (1.0, 1.0)]))

    assert blocks[100] == {"opacity": "1.0", "transform": "translateX(10.0px) translateY(20.0px)"}


def test_transform_without_a_keyframe_at_a_time_holds_its_interpolated_value():
    blocks = _blocks(_clip(x=[(0.0, 0.0), (1.0, 10.0)], y=[(0.0, 0.0), (0.5, 20.0), (1.0, 0.0)]))

    assert blocks[50] == {"transform": "translateX(5.0px) translateY(20.0px)"}


def test_scale_preset_scales():
    blocks = _blocks(get_preset("scaleIn").apply("box"))

    assert blocks[0]["transform"] == "scale(0.0)"
    assert blocks[100]["transform"] == "scale(1.0)"
