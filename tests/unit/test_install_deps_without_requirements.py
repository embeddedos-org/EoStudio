"""install_deps() must not need a requirements.txt that the project does not have."""

from __future__ import annotations

import subprocess
from unittest import mock

import pytest

from eostudio.core.devtools import build_system
from eostudio.core.devtools.build_system import BuildSystemManager


@pytest.mark.parametrize(
    ("files", "command"),
    [
        (["pyproject.toml"], "pip install -e ."),
        (["setup.py"], "pip install -e ."),
        (["requirements.txt"], "pip install -r requirements.txt"),
        (["pyproject.toml", "requirements.txt"], "pip install -r requirements.txt"),
    ],
)
def test_pip_command_matches_the_project(tmp_path, files, command):
    for name in files:
        (tmp_path / name).write_text("", encoding="utf-8")
    done = subprocess.CompletedProcess("", 0, stdout="", stderr="")

    with mock.patch.object(build_system.subprocess, "run", return_value=done) as run:
        BuildSystemManager(str(tmp_path)).install_deps()

    assert run.call_args.args[0] == command
