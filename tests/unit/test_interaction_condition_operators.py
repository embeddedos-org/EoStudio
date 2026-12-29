"""Interaction conditions must support >= and <= and fail closed, as state machine guards do."""

from __future__ import annotations

import pytest

from eostudio.core.prototyping.interactions import (
    Interaction,
    InteractionAction,
    InteractionManager,
    InteractionTrigger,
)


def _runs(condition: str, count: int = 3) -> bool:
    manager = InteractionManager()
    manager.set_variable("count", count)
    manager.add_interaction(
        Interaction(
            id="i",
            source_id="buy",
            trigger=InteractionTrigger.CLICK,
            action=InteractionAction.NAVIGATE,
            target_id="checkout",
            condition=condition,
        )
    )
    return bool(manager.dispatch("buy", InteractionTrigger.CLICK))


@pytest.mark.parametrize(
    "condition, expected",
    [("count >= 5", False), ("count >= 3", True), ("count <= 2", False), ("count <= 3", True)],
)
def test_inclusive_comparisons(condition: str, expected: bool) -> None:
    assert _runs(condition) is expected


@pytest.mark.parametrize("condition", ["count ~ 3", "count > many", "count == 3 and"])
def test_malformed_condition_blocks_the_interaction(condition: str) -> None:
    assert _runs(condition) is False


@pytest.mark.parametrize("condition", ["count == 3", "count != 4", "count > 2", "count < 4", "count"])
def test_supported_conditions_still_run(condition: str) -> None:
    assert _runs(condition) is True
