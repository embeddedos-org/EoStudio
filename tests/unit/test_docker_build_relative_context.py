"""build_image() must accept a relative context folder."""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest import mock

import pytest

from eostudio.core.devtools import devex


@pytest.mark.parametrize("relative", [True, False])
def test_context_and_dockerfile_are_found(tmp_path, monkeypatch, relative):
    web = tmp_path / "services" / "web"
    web.mkdir(parents=True)
    (web / "Dockerfile").write_text("FROM scratch\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    done = subprocess.CompletedProcess([], 0, stdout="built", stderr="")

    with mock.patch.object(devex.subprocess, "run", return_value=done) as run:
        result = devex.DockerManager().build_image("services/web" if relative else str(web), "web:1")

    assert result == (True, "built")
    cmd, cwd = run.call_args.args[0], Path(run.call_args.kwargs["cwd"])
    assert (cwd / cmd[-1]).resolve() == web.resolve()
    assert (cwd / cmd[cmd.index("-f") + 1]).is_file()
