"""AgenticCoder treats pytest errors (collection, fixtures) as failing tests."""

import json
import subprocess
import sys

import pytest

from eostudio.core.ai import agentic_coder
from eostudio.core.ai.agentic_coder import AgenticCoder


class _Router:
    def __init__(self, test_code):
        self.test_code = test_code

    def complete(self, prompt, **kwargs):
        step = {"id": "1", "description": "d", "action": "create_file", "target": "test_a.py"}
        return json.dumps({"subtasks": [{**step, "content": self.test_code}]})


def _run(tmp_path, monkeypatch, test_code):
    real_run = subprocess.run
    # "python" is not on PATH everywhere; run the same command with this interpreter
    monkeypatch.setattr(
        agentic_coder.subprocess, "run", lambda cmd, **kw: real_run([sys.executable, *cmd[1:]], **kw)
    )
    monkeypatch.setattr(AgenticCoder, "MAX_FIX_ATTEMPTS", 0)
    return AgenticCoder(str(tmp_path), router=_Router(test_code)).run("task")


@pytest.mark.parametrize(
    "test_code, passed, failed",
    [
        ("import no_such_module_xyz\n\ndef test_a():\n    pass\n", 0, 1),
        ("def test_a(no_such_fixture):\n    pass\n\ndef test_b():\n    pass\n", 1, 1),
        ("def test_a(nope):\n    pass\n\ndef test_b():\n    assert 0\n", 0, 2),
    ],
)
def test_errors_count_as_failures(tmp_path, monkeypatch, test_code, passed, failed):
    result = _run(tmp_path, monkeypatch, test_code)
    assert (result.success, result.tests_passed, result.tests_failed) == (False, passed, failed)


def test_the_word_errors_in_a_passing_run_is_not_counted(tmp_path, monkeypatch):
    result = _run(tmp_path, monkeypatch, "def test_3_errors():\n    print('3 errors')\n")
    assert (result.success, result.tests_passed, result.tests_failed) == (True, 1, 0)
