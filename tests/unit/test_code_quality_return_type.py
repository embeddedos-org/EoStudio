"""CodeQualityChecker.auto_fix adds `: JSX.Element` only in .tsx files.

A return type annotation is TypeScript syntax, so in a .js or .jsx file it
turns valid code into a SyntaxError, and a .ts file holds no JSX, so its
functions do not return JSX.Element.
"""

from __future__ import annotations

import pytest

from eostudio.core.ai.code_quality import CodeQualityChecker

COMPONENT = "export function Card(props) {\n  return null;\n}\n"
HELPER_TS = "export function add(a: number, b: number) {\n  return a + b;\n}\n"


@pytest.fixture
def checker() -> CodeQualityChecker:
    return CodeQualityChecker()


@pytest.mark.parametrize("filename", ["Card.js", "Card.jsx"])
def test_no_type_annotation_in_javascript(checker: CodeQualityChecker, filename: str) -> None:
    fixed = checker.auto_fix(filename, COMPONENT)
    assert "JSX.Element" not in fixed
    assert "export function Card(props) {" in fixed


def test_default_export_in_javascript_untouched(checker: CodeQualityChecker) -> None:
    code = "export default function App() {\n  return null;\n}\n"
    assert checker.auto_fix("App.jsx", code) == code


def test_no_jsx_return_type_in_plain_typescript(checker: CodeQualityChecker) -> None:
    fixed = checker.auto_fix("math.ts", HELPER_TS)
    assert "JSX.Element" not in fixed
    assert fixed == HELPER_TS


def test_tsx_component_still_annotated(checker: CodeQualityChecker) -> None:
    fixed = checker.auto_fix("Card.tsx", COMPONENT)
    assert "export function Card(props): JSX.Element {" in fixed
