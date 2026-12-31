"""AgenticCoder reports the hash of the commit it made, whatever the branch is called."""

import json
import subprocess

import pytest

from eostudio.core.ai.agentic_coder import AgenticCoder


class _Router:
    def __init__(self, content):
        self.content = content

    def complete(self, prompt, **kwargs):
        step = {"id": "1", "description": "d", "action": "create_file", "target": "a.py", "content": self.content}
        return json.dumps({"subtasks": [step]})


def _git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def _init(repo, branch):
    _git(repo, "init")
    _git(repo, "checkout", "-b", branch)
    for key, value in (("user.name", "t"), ("user.email", "t@example.com"), ("commit.gpgsign", "false")):
        _git(repo, "config", key, value)


@pytest.mark.parametrize("branch", ["fix/my-branch", "release-1.2", "main"])
def test_commit_hash_is_reported(tmp_path, branch):
    _init(tmp_path, branch)
    for content in ("x = 1\n", "x = 2\n"):  # root commit, then a normal one
        result = AgenticCoder(str(tmp_path), router=_Router(content), auto_commit=True).run("add a")
        assert result.commit_hash == _git(tmp_path, "rev-parse", "--short", "HEAD")


def test_nothing_to_commit_reports_no_hash(tmp_path):
    _init(tmp_path, "main")
    for expected in (True, False):
        result = AgenticCoder(str(tmp_path), router=_Router("x = 1\n"), auto_commit=True).run("add a")
        assert bool(result.commit_hash) is expected
