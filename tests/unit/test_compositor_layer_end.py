"""A layer must not share a frame with the layer that starts when it ends."""

from __future__ import annotations

from eostudio.core.video.compositor import VideoCompositor
from eostudio.core.video.promo_templates import get_template


def _ids(comp: VideoCompositor, time: float) -> list[str]:
    return [layer["id"] for layer in comp.render_frame(time)["layers"]]


def test_back_to_back_layers_do_not_overlap() -> None:
    comp = VideoCompositor(duration=4.0)
    first = comp.add_text_layer("one", start=0, end=2)
    second = comp.add_text_layer("two", start=2, end=4)

    assert _ids(comp, 1.99) == [first.id]
    assert _ids(comp, 2.0) == [second.id]


def test_last_layer_is_still_shown_at_the_end() -> None:
    comp = VideoCompositor(duration=4.0)
    layer = comp.add_text_layer("bye", start=2, end=4)

    assert _ids(comp, 4.0) == [layer.id]


def test_product_demo_shows_one_feature_title_at_a_cut() -> None:
    ids = _ids(get_template("product_demo").create_compositor(), 12)

    assert "f2_title" in ids
    assert "f1_title" not in ids
