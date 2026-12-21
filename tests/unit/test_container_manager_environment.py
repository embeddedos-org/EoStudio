"""ContainerManager must run docker in the user's environment."""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest import mock

import pytest

from eostudio.core.devtools import containers
from eostudio.core.devtools.containers import ContainerManager


@pytest.fixture
def envs(monkeypatch: pytest.MonkeyPatch):
    """Record the env of every command instead of running it."""
    monkeypatch.setenv("EOSTUDIO_TEST_MARKER", "kept")
    monkeypatch.setenv("DOCKER_HOST", "tcp://from-environment:2375")
    seen = []

    def run(cmd, **kwargs):
        seen.append(kwargs["env"])
        return subprocess.CompletedProcess(cmd, 0, "", "")

    with mock.patch.object(containers.subprocess, "run", run):
        yield seen


def test_docker_commands_keep_the_environment(envs) -> None:
    ContainerManager("tcp://chosen:2375").pull("alpine")
    assert envs[0]["EOSTUDIO_TEST_MARKER"] == "kept"
    assert "PATH" in {key.upper() for key in envs[0]}
    assert envs[0]["DOCKER_HOST"] == "tcp://chosen:2375"


def test_compose_commands_keep_the_environment(envs, tmp_path: Path) -> None:
    manager = ContainerManager("tcp://chosen:2375")
    manager.compose_up(str(tmp_path))
    manager.compose_logs(str(tmp_path))
    manager.compose_down(str(tmp_path))
    assert [env["EOSTUDIO_TEST_MARKER"] for env in envs] == ["kept"] * 3
    assert [env["DOCKER_HOST"] for env in envs] == ["tcp://chosen:2375"] * 3
