"""AnimationPreset.to_dict() holds only JSON types."""

import json

from eostudio.core.animation.keyframe import EasingFunction
from eostudio.core.animation.presets import PRESETS, get_preset


def test_every_preset_survives_json():
    for preset in PRESETS.values():
        data = preset.to_dict()
        assert json.loads(json.dumps(data)) == data


def test_easings_are_written_by_name():
    assert get_preset("fadeIn").to_dict()["tracks"][0]["easing"] == "ease_out"
    assert get_preset("shake").to_dict()["tracks"][0]["keyframes"][0]["easing"] == "linear"


def test_the_preset_itself_is_not_changed():
    get_preset("fadeIn").to_dict()
    assert get_preset("fadeIn").tracks_config[0]["easing"] is EasingFunction.EASE_OUT
