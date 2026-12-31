"""Angular templates must use Angular syntax, not JSX."""

import re

from eostudio.codegen.webapp import WebAppGenerator


def _component(components):
    screens = [{"name": "Home", "components": components}]
    return WebAppGenerator("angular").generate(screens, "Shop")["frontend/src/app/screens/home.component.ts"]


def test_template_has_no_jsx_attributes():
    source = _component(
        [
            {"type": "Input", "label": "Email"},
            {"type": "Card", "label": "Total"},
            {"type": "Grid", "label": "Items"},
            {"type": "AppBar", "label": "Shop"},
            {"type": "TabBar", "items": ["One", "Two"]},
        ]
    )

    for jsx in ("className", "onChange", "value={", "=>"):
        assert jsx not in source
    assert '<div class="card">' in source
    assert '<span class="active">One</span>' in source


def test_inputs_bind_to_declared_component_fields():
    source = _component(
        [
            {"type": "Input", "label": "Email", "placeholder": "you@example.com"},
            {"type": "Card", "children": [{"type": "Input", "label": "Full name"}, {"type": "Input", "label": "Email"}]},
        ]
    )

    assert '<input [(ngModel)]="email" placeholder="you@example.com" />' in source
    bound = set(re.findall(r'\[\(ngModel\)\]="(\w+)"', source))
    declared = re.findall(r"^  (\w+) = '';$", source[source.index("export class") :], re.M)
    assert declared == ["email", "fullName"]
    assert bound == set(declared)


def test_screen_without_inputs_keeps_an_empty_class():
    assert "export class HomeComponent {}\n" in _component([{"type": "Text", "label": "Hi"}])
