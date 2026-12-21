"""``EoStudio docker`` drives the real ContainerManager; only the docker CLI is replaced."""

from __future__ import annotations

import json
import subprocess

import pytest
from click.testing import CliRunner

from eostudio.cli.main import cli
from eostudio.core.devtools import containers

ROWS = {
    "ps": {"ID": "0123456789abcdef", "Names": "web", "State": "running"},
    "images": {"ID": "sha256:0123456789abcdef", "Repository": "web", "Tag": "1.0", "Size": "10MB"},
}


@pytest.fixture
def docker(monkeypatch):
    calls: list[list[str]] = []
    state = {"returncode": 0}

    def run(cmd, **kwargs):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, state["returncode"], stdout=json.dumps(ROWS.get(cmd[1], {})), stderr="")

    monkeypatch.setattr(containers.subprocess, "run", run)
    state["calls"] = calls
    return state


def _run(*args):
    return CliRunner().invoke(cli, ["docker", "--action", *args])


def test_ps_and_images_print_their_entries(docker):
    ps, images = _run("ps"), _run("images")

    assert (ps.exit_code, images.exit_code) == (0, 0), (ps.exception, images.exception)
    assert ps.output.split() == ["0123456789ab", "web", "running"]
    assert images.output.split()[:2] == ["0123456789ab", "web:1.0"]


def test_build_reports_success_and_failure(docker):
    assert "Built image: web:1.0" in _run("build", "--tag", "web:1.0").output

    docker["returncode"] = 1
    failed = _run("build", "--tag", "web:1.0")
    assert failed.exit_code == 1
    assert "docker build failed" in failed.output


@pytest.mark.parametrize(("action", "option"), [("build", "--tag"), ("logs", "--container")])
def test_missing_option_is_an_error_message(docker, action, option):
    result = _run(action)

    assert result.exit_code == 1
    assert f"{option} is required" in result.output
    assert docker["calls"] == []
