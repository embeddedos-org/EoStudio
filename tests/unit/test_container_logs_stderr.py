"""ContainerManager.logs() must return the container's stderr as well."""

from __future__ import annotations

import subprocess
from unittest import mock

from eostudio.core.devtools import containers
from eostudio.core.devtools.containers import ContainerManager


def _logs(code: int, stdout: str, stderr: str) -> str:
    done = subprocess.CompletedProcess([], code, stdout, stderr)
    with mock.patch.object(containers.subprocess, "run", return_value=done):
        return ContainerManager().logs("web")


def test_both_streams_are_returned() -> None:
    assert _logs(0, "started\n", "ERROR: no database\n") == "started\nERROR: no database\n"


def test_container_that_only_logs_to_stderr() -> None:
    assert _logs(0, "", "WARNING: low disk\n") == "WARNING: low disk\n"


def test_failed_command_returns_the_error() -> None:
    assert _logs(1, "", "Error: No such container: web\n") == "Error: No such container: web\n"
