"""A test or lint command that times out has not passed."""

import subprocess

import pytest

from eostudio.core.ai import agent_loop, test_agent
from eostudio.core.ai.agent_loop import AgentConfig, AgenticAILoop
from eostudio.core.ai.llm_client import LLMClient


class _Client(LLMClient):
    def chat(self, messages):
        self.last = messages[0]["content"]
        return '{"a.txt": "x"}'


def _patch_run(monkeypatch, module, hanging):
    def run(cmd, timeout=None, **kwargs):
        if cmd == hanging.split():
            raise subprocess.TimeoutExpired(cmd, timeout)
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(module.subprocess, "run", run)


@pytest.mark.parametrize("hanging", ["npm test", "npm run lint"])
def test_loop_does_not_complete_on_a_timeout(tmp_path, monkeypatch, hanging):
    _patch_run(monkeypatch, agent_loop, hanging)
    client = _Client()
    loop = AgenticAILoop(AgentConfig(output_dir=str(tmp_path), max_iterations=2), client)
    assert loop.run({})["state"] == "failed"
    assert f"'{hanging}' timed out" in client.last  # the model is told what to fix


def test_test_agent_reports_a_timeout_as_a_failure(tmp_path, monkeypatch):
    _patch_run(monkeypatch, test_agent, "npx vitest run --reporter=json")
    (result,) = test_agent.AITestAgent(_Client()).run_tests(str(tmp_path))
    assert (result.passed, result.failures) == (False, 1)
    assert "timed out after 120s" in result.errors[0]


def test_missing_command_is_still_skipped(tmp_path):
    config = AgentConfig(output_dir=str(tmp_path), test_command="no-such-command-xyz", auto_lint=False)
    assert AgenticAILoop(config, _Client()).run({})["state"] == "complete"
