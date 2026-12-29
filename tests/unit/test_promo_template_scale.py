"""create_compositor() must keep the scale and rotation a template gives a layer."""

from __future__ import annotations

from eostudio.core.video.promo_templates import PROMO_TEMPLATES, PromoTemplate


def test_built_in_templates_keep_their_scale() -> None:
    checked = 0
    for template in PROMO_TEMPLATES.values():
        layers = {layer.id: layer for layer in template.create_compositor().layers}
        for config in template.layers_config:
            wanted = config.get("transform", {})
            if "scale_x" in wanted:
                transform = layers[config["id"]].transform
                assert (transform.scale_x, transform.scale_y) == (wanted["scale_x"], wanted["scale_y"])
                checked += 1
    assert checked


def test_rotation_is_kept_and_defaults_are_unchanged() -> None:
    template = PromoTemplate(
        name="t",
        category="social",
        width=100,
        height=100,
        duration=1.0,
        layers_config=[{"id": "a", "transform": {"rotation": 15.0}}, {"id": "b"}],
    )

    first, second = template.create_compositor().layers

    assert first.transform.rotation == 15.0
    assert (second.transform.rotation, second.transform.scale_x, second.transform.scale_y) == (0.0, 1.0, 1.0)
