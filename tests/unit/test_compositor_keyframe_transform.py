"""A keyframe that sets one property must leave the layer's other properties alone."""

from __future__ import annotations

from eostudio.core.video.compositor import LayerTransform, VideoCompositor


def test_fade_keeps_position() -> None:
    layer = VideoCompositor().add_text_layer("Hi", x=400, y=300)
    layer.add_keyframe(0.0, opacity=0.0)
    layer.add_keyframe(1.0, opacity=1.0)

    middle = layer.evaluate_transform(0.5)

    assert (middle.x, middle.y, middle.opacity) == (400, 300, 0.5)


def test_given_properties_win_and_the_layer_is_not_changed() -> None:
    layer = VideoCompositor().add_device_mockup(x=10, y=20, scale=0.5)

    keyframe = layer.add_keyframe(0.0, x=99)

    assert keyframe.transform == LayerTransform(x=99, y=20, scale_x=0.5, scale_y=0.5)
    assert layer.transform.x == 10
