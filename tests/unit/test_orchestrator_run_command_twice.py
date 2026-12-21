"""The orchestrator's run_command tool runs a command once and returns both streams."""

from eostudio.core.ai.orchestrator import AIOrchestrator


class _Router:
    def complete(self, prompt, **kwargs):
        return "ok"


def _run(tmp_path, command):
    return AIOrchestrator(str(tmp_path), router=_Router())._tools.execute("run_command", {"command": command})


def test_command_side_effects_happen_once(tmp_path):
    _run(tmp_path, "echo x>> log.txt")
    assert (tmp_path / "log.txt").read_text().split() == ["x"]


def test_stdout_and_stderr_are_both_returned(tmp_path):
    assert _run(tmp_path, "echo out&& echo err>&2").split() == ["out", "err"]
