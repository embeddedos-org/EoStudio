"""The Style Dictionary export does not depend on the order of the tokens."""

from eostudio.core.ui_flow.design_tokens import ColorToken, DesignTokenSet


def _export(*tokens):
    return DesignTokenSet(tokens=list(tokens)).to_style_dictionary()


def test_token_order_does_not_change_the_export():
    base = ColorToken("color.primary", "#2563eb", description="Brand")
    hover = ColorToken("color.primary.hover", "#1d4ed8")
    expected = {"color": {"primary": {"value": "#2563eb", "comment": "Brand", "hover": {"value": "#1d4ed8"}}}}
    assert _export(base, hover) == expected
    assert _export(hover, base) == expected
