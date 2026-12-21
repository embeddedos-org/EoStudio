"""DesignSystem.load_json() must bring back what save_json() was given."""

from __future__ import annotations

import json
from pathlib import Path

from eostudio.core.ui_flow.design_system import DesignSystem
from eostudio.core.ui_flow.design_tokens import ColorToken, DesignTokenSet, ShadowToken, TypographyToken
from eostudio.core.ui_flow.variants import VariantSet


def _round_trip(design_system: DesignSystem, tmp_path: Path) -> DesignSystem:
    path = str(tmp_path / "design.json")
    design_system.save_json(path)
    return DesignSystem.load_json(path)


def test_custom_design_system_survives(tmp_path: Path) -> None:
    tokens = [
        ColorToken("color.primary", "#ff0066", opacity=0.5),
        TypographyToken("type.h1", "H1", font_family="Lora", font_size=40, font_weight=700),
        ShadowToken("shadow.md", "md", offset_y=9, color="#123456"),
    ]
    variants = VariantSet(component_type="Badge")
    variants.add_variant("new", bg="#ff0066")
    original = DesignSystem(
        name="Brand",
        light_theme=DesignTokenSet(name="Day", tokens=list(tokens)),
        component_variants={"Badge": variants},
        custom_fonts=["Lora"],
    )
    original.global_responsive.add_override("tablet", padding="9px")

    loaded = _round_trip(original, tmp_path)

    assert loaded.light_theme == original.light_theme
    assert loaded.component_variants == original.component_variants
    assert loaded.global_responsive == original.global_responsive
    assert loaded.custom_fonts == ["Lora"]


def test_default_design_system_is_unchanged(tmp_path: Path) -> None:
    original = DesignSystem()

    assert _round_trip(original, tmp_path) == original


def test_file_without_themes_gets_the_defaults(tmp_path: Path) -> None:
    path = tmp_path / "old.json"
    path.write_text(json.dumps({"name": "Old"}), encoding="utf-8")

    loaded = DesignSystem.load_json(str(path))

    assert loaded.light_theme == DesignTokenSet.create_default_light()
    assert set(loaded.component_variants) == {"Button", "Input"}
