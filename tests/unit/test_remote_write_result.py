"""RemoteConnection.write_file() must say whether the file was written."""

from __future__ import annotations

import subprocess
from unittest import mock

import pytest

from eostudio.core.devtools import remote
from eostudio.core.devtools.remote import RemoteConfig, RemoteConnection, RemoteType


def _connected(kind: RemoteType) -> RemoteConnection:
    connection = RemoteConnection(RemoteConfig(type=kind, host="board", username="dev", container_id="web"))
    with mock.patch.object(remote.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "ok\n", "")):
        assert connection.connect()
    return connection


@pytest.mark.parametrize("kind", list(RemoteType))
@pytest.mark.parametrize("code, written", [(0, True), (1, False), (255, False)])
def test_result_follows_the_exit_status(kind: RemoteType, code: int, written: bool) -> None:
    connection = _connected(kind)
    done = subprocess.CompletedProcess([], code, "", "")
    with mock.patch.object(remote.subprocess, "run", return_value=done) as run:
        assert connection.write_file("/tmp/note", "it's") is written
    assert run.call_args.args[0][-1] == "printf '%s' 'it'\\''s' > /tmp/note"


def test_execute_still_returns_stdout() -> None:
    connection = _connected(RemoteType.SSH)
    done = subprocess.CompletedProcess([], 1, "partial\n", "error\n")
    with mock.patch.object(remote.subprocess, "run", return_value=done):
        assert connection.execute("ls") == "partial\n"


def test_write_while_disconnected_raises() -> None:
    with pytest.raises(RuntimeError):
        RemoteConnection(RemoteConfig(type=RemoteType.SSH)).write_file("/tmp/note", "x")
