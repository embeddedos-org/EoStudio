"""CodeQualityChecker.auto_fix() types components as JSX.Element, not helpers and hooks."""

from __future__ import annotations

import pytest

from eostudio.core.ai.code_quality import CodeQualityChecker


@pytest.mark.parametrize(
    "code",
    [
        "export function formatDate(d: Date) {\n  return d.toISOString();\n}\n",
        "export function useCart(id: string) {\n  return { id, items: [] };\n}\n",
        "export default function handler(req: Request) {\n  return 1;\n}\n",
    ],
)
def test_helpers_and_hooks_are_left_alone(code):
    assert CodeQualityChecker().auto_fix("lib.tsx", code) == code


def test_components_still_get_the_type():
    fixed = CodeQualityChecker().auto_fix("Card.tsx", "export default function Card(props: Props) {\n  return <p />;\n}\n")
    assert fixed.startswith("export default function Card(props: Props): JSX.Element {")
