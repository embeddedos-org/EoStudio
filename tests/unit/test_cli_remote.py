"""``EoStudio remote`` runs a command over SSH and passes its result on."""

from __future__ import annotations

import subprocess

import pytest
from click.testing import CliRunner

from eostudio.cli.main import cli
from eostudio.core.devtools import remote


@pytest.fixture
def ssh(monkeypatch):
    """Replaces the ssh program; host "down" does not answer."""
    calls = []

    def run(cmd, **kwargs):
        calls.append(cmd)
        if cmd[-1] == "ok":
            return subprocess.CompletedProcess(cmd, 255 if cmd[-3].endswith("@down") else 0, "ok\n", "")
        return subprocess.CompletedProcess(cmd, 3, "out\n", "warning\n")

    monkeypatch.setattr(remote.subprocess, "run", run)
    return calls


def test_output_and_exit_code_are_passed_on(ssh):
    result = CliRunner().invoke(cli, ["remote", "--host", "box", "--user", "pi", "--port", "2222", "uname -a"])

    assert result.exit_code == 3, result.exception
    assert "out\n" in result.output
    assert ssh[-1] == ["ssh", "-p", "2222", "pi@box", "uname -a"]


def test_user_defaults_to_the_local_one(ssh, monkeypatch):
    monkeypatch.setattr("getpass.getuser", lambda: "me")
    CliRunner().invoke(cli, ["remote", "--host", "box", "ls"])

    assert ssh[-1] == ["ssh", "-p", "22", "me@box", "ls"]


def test_failed_connection_is_reported(ssh):
    result = CliRunner().invoke(cli, ["remote", "--host", "down", "--user", "pi", "ls"])

    assert result.exit_code == 1
    assert "cannot connect to pi@down:22" in result.output
    assert len(ssh) == 1
