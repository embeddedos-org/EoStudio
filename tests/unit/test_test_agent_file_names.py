"""AITestAgent.generate_tests_for_project names test files once and skips existing tests."""

import os

from eostudio.core.ai.llm_client import LLMClient
from eostudio.core.ai.test_agent import AITestAgent


class _Client(LLMClient):
    def chat(self, messages):
        return "test code"


def _generated(tmp_path, *names):
    src = tmp_path / "src"
    src.mkdir()
    for name in names:
        (src / name).write_text("// source\n" * 10)
    paths = AITestAgent(_Client()).generate_tests_for_project(str(tmp_path))
    return sorted(os.path.relpath(p, src).replace(os.sep, "/") for p in paths)


def test_each_extension_gets_one_test_suffix(tmp_path):
    assert _generated(tmp_path, "Button.tsx", "Card.jsx", "math.js", "util.ts") == [
        "__tests__/Button.test.tsx",
        "__tests__/Card.test.jsx",
        "__tests__/math.test.js",
        "__tests__/util.test.ts",
    ]


def test_existing_tests_are_not_sources(tmp_path):
    assert _generated(tmp_path, "App.tsx", "App.test.tsx", "util.spec.ts") == ["__tests__/App.test.tsx"]
