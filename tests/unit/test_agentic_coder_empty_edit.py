"""AgenticCoder keeps a file as it is when the model's reply to an edit is blank."""

from __future__ import annotations

import json

import pytest

from eostudio.core.ai.agentic_coder import AgenticCoder

PLAN = json.dumps(
    {"subtasks": [{"id": "step_1", "description": "Add a docstring", "action": "edit_file", "target": "app.py"}]}
)


class FakeRouter:
    """Returns the given replies in order."""

    def __init__(self, *replies):
        self.replies = list(replies)

    def complete(self, *args, **kwargs):
        return self.replies.pop(0)


@pytest.mark.parametrize("reply", ["", "  \n", "```python\n```"])
def test_blank_reply_leaves_the_file_unchanged(tmp_path, reply):
    source = tmp_path / "app.py"
    source.write_text("VALUE = 1\n", encoding="utf-8")
    result = AgenticCoder(str(tmp_path), FakeRouter(PLAN, reply)).run("document it")
    assert source.read_text(encoding="utf-8") == "VALUE = 1\n"
    assert result.files_modified == []
    assert result.subtask_results[0].status == "failed"
    assert "app.py" in result.subtask_results[0].result


def test_normal_reply_is_written(tmp_path):
    source = tmp_path / "app.py"
    source.write_text("VALUE = 1\n", encoding="utf-8")
    result = AgenticCoder(str(tmp_path), FakeRouter(PLAN, "VALUE = 2")).run("change it")
    assert source.read_text(encoding="utf-8").strip() == "VALUE = 2"
    assert result.files_modified == ["app.py"]
