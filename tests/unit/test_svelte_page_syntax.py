"""Svelte pages must use Svelte syntax, not JSX."""

import re

from eostudio.codegen.webapp import WebAppGenerator


def _page(components):
    screens = [{"name": "Home", "components": components}]
    return WebAppGenerator("svelte").generate(screens, "Shop")["frontend/src/routes/+page.svelte"]


def test_page_has_no_jsx_attributes():
    source = _page(
        [
            {"type": "Input", "label": "Email"},
            {"type": "Card", "label": "Total"},
            {"type": "TabBar", "items": ["One", "Two"]},
        ]
    )

    for jsx in ("className", "onChange", "=>"):
        assert jsx not in source
    assert '<div class="card">' in source
    assert '<span class="active">One</span>' in source


def test_inputs_bind_to_declared_variables():
    source = _page(
        [
            {"type": "Input", "label": "Email", "placeholder": "you@example.com"},
            {"type": "Card", "children": [{"type": "Input", "label": "Full name"}, {"type": "Input", "label": "Email"}]},
        ]
    )

    assert '<input bind:value={email} placeholder="you@example.com" />' in source
    script = source[source.index("<script>") : source.index("</script>")]
    declared = re.findall(r"^  let (\w+) = '';$", script, re.M)
    assert declared == ["email", "fullName"]
    assert set(re.findall(r"bind:value=\{(\w+)\}", source)) == set(declared)


def test_page_without_inputs_has_no_script():
    assert _page([{"type": "Text", "label": "Hi"}]).startswith('<div class="screen">')
