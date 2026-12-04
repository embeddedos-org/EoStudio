"""Tailwind export carries typography and shadow tokens."""

import random

from eostudio.core.ui_flow.design_system import DesignSystem
from eostudio.core.ui_flow.design_tokens import DesignTokenSet, ShadowToken, TypographyToken


def _extend(ds):
    return ds.export_tailwind_config()["theme"]["extend"]


def test_default_theme_fills_font_size_and_box_shadow():
    extend = _extend(DesignSystem())
    assert set(extend["fontSize"]) == {"h1", "h2", "h3", "body", "caption"}
    assert extend["fontSize"]["h1"] == [
        "36px",
        {"lineHeight": "1.2", "letterSpacing": "0.0em", "fontWeight": "700"},
    ]
    assert set(extend["boxShadow"]) == {"sm", "md", "lg", "xl"}
    assert extend["boxShadow"]["md"] == "0.0px 4px 6px -1px rgba(0,0,0,0.1)"


def test_dark_theme_uses_its_own_shadows():
    ds = DesignSystem()
    ds.toggle_theme()
    extend = _extend(ds)
    assert set(extend["boxShadow"]) == {"sm", "md", "lg"}
    assert extend["boxShadow"]["sm"] == "0.0px 1px 2px 0.0px rgba(0,0,0,0.3)"


def test_random_token_sets_round_trip_into_tailwind():
    for seed in range(200):
        rng = random.Random(seed)
        ts = DesignTokenSet(name=f"t{seed}")
        fonts, shadows = {}, {}
        for i in range(rng.randint(0, 6)):
            tok = TypographyToken(
                f"type.f{i}",
                f"F{i}",
                font_size=rng.choice([10, 12.5, 16, 24, 48]),
                font_weight=rng.choice([300, 400, 700]),
                line_height=rng.choice([1.0, 1.25, 1.6]),
                letter_spacing=rng.choice([0.0, 0.02, -0.01]),
            )
            ts.add(tok)
            fonts[f"f{i}"] = tok
        for i in range(rng.randint(0, 6)):
            tok = ShadowToken(
                f"shadow.s{i}",
                f"s{i}",
                offset_x=rng.uniform(-5, 5),
                offset_y=rng.uniform(0, 20),
                blur=rng.uniform(0, 30),
                spread=rng.uniform(-5, 5),
                color="rgba(0,0,0,0.2)",
            )
            ts.add(tok)
            shadows[f"s{i}"] = tok
        extend = _extend(DesignSystem(light_theme=ts))
        assert set(extend["fontSize"]) == set(fonts), seed
        assert set(extend["boxShadow"]) == set(shadows), seed
        for key, tok in fonts.items():
            size, opts = extend["fontSize"][key]
            assert size == f"{tok.font_size}px"
            assert opts["fontWeight"] == str(tok.font_weight)
            assert opts["lineHeight"] == str(tok.line_height)
        for key, tok in shadows.items():
            assert extend["boxShadow"][key] == tok.to_css()
