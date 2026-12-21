"""An AgenticCoder edit step on a missing file fails and does not block the commit."""

import json
import subprocess

from eostudio.core.ai.agentic_coder import AgenticCoder

PLAN = {
    "subtasks": [
        {"id": "1", "description": "create", "action": "create_file", "target": "a.py", "content": "x = 1\n"},
        {"id": "2", "description": "edit", "action": "edit_file", "target": "gone.py"},
    ]
}


class _Router:
    def complete(self, prompt, **kwargs):
        return json.dumps(PLAN)


def _git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def test_missing_file_is_a_failed_step(tmp_path):
    result = AgenticCoder(str(tmp_path), router=_Router()).run("task")
    assert [s.status for s in result.subtask_results] == ["done", "failed"]
    assert result.subtask_results[1].result == "File not found: gone.py"
    assert result.files_modified == []
    assert "Completed 1/2 steps" in result.summary


def test_files_that_were_written_are_still_committed(tmp_path):
    _git(tmp_path, "init")
    for key, value in (("user.name", "t"), ("user.email", "t@example.com"), ("commit.gpgsign", "false")):
        _git(tmp_path, "config", key, value)
    AgenticCoder(str(tmp_path), router=_Router(), auto_commit=True).run("task")
    assert _git(tmp_path, "ls-files") == "a.py"
