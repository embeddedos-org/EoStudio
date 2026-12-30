"""The rule-based accessibility audit covers the whole component tree."""

from __future__ import annotations

from eostudio.core.ai.generator_pro import AIDesignGeneratorPro


class NoJsonClient:
    def chat(self, messages):
        return "not JSON"


def _audit(components):
    return AIDesignGeneratorPro(NoJsonClient()).accessibility_audit(components)


def test_nested_components_are_audited_in_document_order():
    tree = [
        {
            "type": "Card",
            "id": "card",
            "children": [
                {"type": "Image", "id": "photo"},
                {"type": "Container", "children": [{"type": "Input", "id": "email"}]},
            ],
        },
        {"type": "Button", "id": "send", "size": {"width": 20, "height": 20}},
    ]
    report = _audit(tree)
    assert [i["component_id"] for i in report["issues"]] == ["photo", "email", "send"]
    assert report["score"] == 70


def test_input_list_is_not_changed_and_empty_children_are_fine():
    tree = [{"type": "Card", "children": None}, {"type": "Card", "children": [{"type": "Text"}]}]
    assert _audit(tree)["issues"] == []
    assert len(tree) == 2
