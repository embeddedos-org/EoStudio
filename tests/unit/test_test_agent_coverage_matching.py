"""AITestAgent.estimate_coverage() pairs a source file with the test named after it."""

from __future__ import annotations

import pytest

from eostudio.core.ai.test_agent import AITestAgent


def _missing(tmp_path, *names):
    for name in names:
        path = tmp_path / "src" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x = 1\n", encoding="utf-8")
    return AITestAgent(object()).estimate_coverage(str(tmp_path)).missing_tests


@pytest.mark.parametrize(
    ("source", "test"),
    [
        ("util.js", "util.test.js"),
        ("Button.jsx", "Button.spec.jsx"),
        ("Button.jsx", "__tests__/Button.jsx.test.js"),
        ("Button.tsx", "Button.a11y.test.tsx"),
        ("Card.tsx", "__tests__/Card.tsx"),
        ("api.ts", "api.test.ts"),
        ("users.py", "test_users.py"),
    ],
)
def test_source_with_its_own_test_is_covered(tmp_path, source, test):
    assert _missing(tmp_path, source, test) == []


@pytest.mark.parametrize(
    ("source", "test"),
    [("user.ts", "superuser.test.ts"), ("App.tsx", "AppBar.test.tsx"), ("user.py", "test_user_service.py")],
)
def test_test_of_another_file_does_not_count(tmp_path, source, test):
    assert _missing(tmp_path, source, test) == [source]
