"""Adding a token under an existing name replaces it."""

from eostudio.core.ui_flow.design_system import DesignSystem
from eostudio.core.ui_flow.design_tokens import ColorToken, DesignTokenSet


def test_the_new_value_is_used_everywhere():
    system = DesignSystem()
    system.light_theme.add(ColorToken("color.primary", "#ff0000"))
    assert system.get_token("color.primary") == "#ff0000"
    assert system.light_theme.to_css_variables().count("--color-primary:") == 1
    assert system.export_tailwind_config()["theme"]["extend"]["colors"]["primary"] == "#ff0000"


def test_the_token_keeps_its_place():
    tokens = DesignTokenSet()
    for name in ("a", "b", "c"):
        tokens.add(ColorToken(name, "#000000"))
    tokens.add(ColorToken("b", "#ffffff"))
    assert [(t.name, t.value) for t in tokens.tokens] == [("a", "#000000"), ("b", "#ffffff"), ("c", "#000000")]
