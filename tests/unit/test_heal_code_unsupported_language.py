"""Self-healing leaves code alone when it has no way to check the language."""

from __future__ import annotations

import subprocess

import pytest

from eostudio.core.ai.orchestrator import AIOrchestrator, SelfHealingEngine


class FakeRouter:
    def __init__(self):
        self.calls = 0

    def complete(self, *args, **kwargs):
        self.calls += 1
        return "something else"


@pytest.mark.parametrize(
    ("language", "code"),
    [("rust", "fn main() {}\n"), ("typescript", "const x: number = 1;\n"), ("go", "package main\n")],
)
def test_valid_code_is_returned_unchanged(tmp_path, language, code):
    router = FakeRouter()
    result = AIOrchestrator(str(tmp_path), router=router).heal_code(code, language)
    assert result.final_code == code
    assert router.calls == 0
    assert (result.success, result.iterations) == (False, 0)
    assert language in result.final_error


def test_test_command_is_still_used_for_those_languages(tmp_path, monkeypatch):
    commands = []

    def run(command, **kwargs):
        commands.append(command)
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", run)
    result = SelfHealingEngine(FakeRouter(), str(tmp_path)).heal("fn main() {}", "rust", test_command="cargo check")
    assert result.success
    assert commands == ["cargo check"]
