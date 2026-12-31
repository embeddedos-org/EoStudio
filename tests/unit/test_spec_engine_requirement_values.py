"""SpecEngine copes with the ways models spell requirement types, priorities and criteria."""

from __future__ import annotations

import json

import pytest

from eostudio.core.specs import RequirementPriority, RequirementType, SpecEngine


class FakeClient:
    def __init__(self, *replies):
        self.replies = [json.dumps(r) for r in replies]

    def chat(self, messages):
        return self.replies.pop(0) if self.replies else "no"


def _generate(**values):
    reply = [{"id": "R-1", "title": "Login", "description": "Users log in", **values}]
    (requirement,) = SpecEngine(FakeClient(reply)).generate_requirements("a shop")
    assert requirement.title == "Login"
    return requirement


@pytest.mark.parametrize(
    ("spelling", "expected"),
    [("Must", "must"), ("won't", "wont"), ("high", "must"), ("Medium", "should"), ("P0", "must"), ("urgent", "should")],
)
def test_priority(spelling, expected):
    assert _generate(priority=spelling).priority is RequirementPriority(expected)


@pytest.mark.parametrize("spelling", ["Non-Functional", "non functional", "non_functional"])
def test_type(spelling):
    assert _generate(type=spelling).req_type is RequirementType.NON_FUNCTIONAL


def test_criteria_as_text_or_with_extra_keys():
    criteria = ["Wrong password is refused", {"description": "Session ends", "test_method": "e2e", "owner": "QA"}]
    found = _generate(acceptance_criteria=criteria).acceptance_criteria
    assert [(c.description, c.test_method) for c in found] == [
        ("Wrong password is refused", "manual"),
        ("Session ends", "e2e"),
    ]


def test_missing_id_and_description_are_filled_in():
    (requirement,) = SpecEngine(FakeClient([{"title": "Login"}])).generate_requirements("a shop")
    assert (requirement.id, requirement.description) == ("REQ-001", "")


def test_unusable_reply_uses_the_fallback():
    assert len(SpecEngine(FakeClient([{"name": "x"}, "y"])).generate_requirements("a shop")) == 4


def test_refined_requirements_can_be_exported():
    fixes = {"requirements": [{"id": "R-1", "priority": "High"}, {"id": "R-2", "title": "Logout", "type": "User Story"}]}
    engine = SpecEngine(FakeClient(fixes))
    spec = {"requirements": [{"id": "R-1", "title": "Login", "description": "d", "priority": "should"}]}
    spec = engine.refine_spec(spec, engine.validate_spec(spec))
    markdown = engine.export_markdown(spec)
    assert "**Priority:** must" in markdown
    assert "### R-2: Logout" in markdown
