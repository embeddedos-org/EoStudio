"""A missing docker executable means "not available", not a crash."""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest import mock

from eostudio.core.devtools import devex
from eostudio.core.devtools.devex import DevExHub, DockerManager


def _run_without_docker(cmd, **kwargs):
    if cmd[0] == "docker":
        raise FileNotFoundError(2, "No such file or directory", "docker")
    return subprocess.CompletedProcess(cmd, 0, "", "")


def test_is_available_is_false_without_docker() -> None:
    with mock.patch.object(devex.subprocess, "run", _run_without_docker):
        assert DockerManager().is_available() is False


def test_health_check_still_reports_the_rest(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text("A=1\n")
    with mock.patch.object(devex.subprocess, "run", _run_without_docker):
        health = DevExHub(str(tmp_path)).health_check()
    assert health == {"git": True, "docker": False, "ci_provider": "unknown", "env_files": [".env"]}


def test_is_available_follows_the_exit_status() -> None:
    for code, expected in ((0, True), (1, False)):
        done = subprocess.CompletedProcess([], code, "", "")
        with mock.patch.object(devex.subprocess, "run", return_value=done):
            assert DockerManager().is_available() is expected
