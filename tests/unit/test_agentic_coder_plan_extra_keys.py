"""AgenticCoder runs a plan whose steps carry keys SubTask does not have."""

from __future__ import annotations

import json

from eostudio.core.ai.agentic_coder import AgenticCoder


class FakeRouter:
    """Returns the given replies in order."""

    def __init__(self, *replies):
        self.replies = list(replies)

    def complete(self, *args, **kwargs):
        return self.replies.pop(0)


def test_extra_keys_do_not_replace_the_plan(tmp_path):
    steps = [
        {"id": "s1", "description": "a", "action": "create_file", "target": "a.py", "content": "A = 1", "reason": "x"},
        {"id": "s2", "description": "b", "action": "create_file", "target": "b.py", "content": "B = 1"},
    ]
    result = AgenticCoder(str(tmp_path), FakeRouter(json.dumps({"subtasks": steps}))).run("two modules")
    assert result.files_created == ["a.py", "b.py"]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["a.py", "b.py"]
