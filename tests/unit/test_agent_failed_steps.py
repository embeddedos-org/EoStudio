"""AgentResult.success is False when a step of the plan failed."""

import json

from eostudio.core.ai.agentic_coder import AgenticCoder


class _Router:
    def __init__(self, *targets):
        self.targets = targets

    def complete(self, prompt, **kwargs):
        steps = [
            {"id": str(i), "description": t, "action": "create_file", "target": t, "content": "x = 1\n"}
            for i, t in enumerate(self.targets)
        ]
        return json.dumps({"subtasks": steps})


def _run(tmp_path, *targets, **kwargs):
    (tmp_path / "blocker").write_text("a file, so nothing can be created below it")
    return AgenticCoder(str(tmp_path), router=_Router(*targets)).run("task", **kwargs)


def test_failed_step_is_not_a_success(tmp_path):
    result = _run(tmp_path, "ok.py", "blocker/a.py")
    assert [s.status for s in result.subtask_results] == ["done", "failed"]
    assert result.success is False


def test_all_steps_done_is_a_success(tmp_path):
    assert _run(tmp_path, "ok.py").success is True


def test_dry_run_is_a_success(tmp_path):
    assert _run(tmp_path, "blocker/a.py", dry_run=True).success is True
