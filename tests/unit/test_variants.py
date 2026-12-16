"""Regression tests for eostudio.core.ui_flow.variants."""
from eostudio.core.ui_flow.variants import ComponentState, StateOverride


def test_focus_state_produces_focus_pseudo_class():
    """ComponentState.FOCUS must produce the :focus CSS pseudo-class,
    not :focus-visible.  A duplicate dict key previously overwrote
    the :focus mapping with :focus-visible."""
    override = StateOverride(state=ComponentState.FOCUS)
    selector = override.to_css_selector(".btn")
    assert selector == ".btn:focus"


def test_hover_active_disabled_selectors():
    """Sanity check that the other state mappings still work."""
    cases = [
        (ComponentState.HOVER, ".x:hover"),
        (ComponentState.ACTIVE, ".x:active"),
        (ComponentState.DISABLED, ".x:disabled"),
    ]
    for state, expected in cases:
        override = StateOverride(state=state)
        assert override.to_css_selector(".x") == expected


def test_unmapped_state_uses_data_attribute():
    """States not in the pseudo-class map fall back to a data-state attribute."""
    override = StateOverride(state=ComponentState.LOADING)
    selector = override.to_css_selector(".card")
    assert selector == '.card[data-state="loading"]'
