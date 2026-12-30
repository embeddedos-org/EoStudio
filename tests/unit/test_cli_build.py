"""``EoStudio build`` runs the project's build system and reports its result."""

from __future__ import annotations

import pytest
from click.testing import CliRunner

from eostudio.cli.main import cli
from eostudio.core.devtools.build_system import BuildResult, BuildSystemManager


@pytest.fixture
def commands(tmp_path, monkeypatch):
    """A make project whose commands are recorded; a command with "bad" in it fails."""
    (tmp_path / "Makefile").write_text("all:\n")
    seen = []

    def _run(self, command, env_extra=None):
        seen.append((self.workspace_path, command))
        ok = "bad" not in command
        return BuildResult(success=ok, output=f"ran {command}\n", errors=[] if ok else ["timed out"])

    monkeypatch.setattr(BuildSystemManager, "_run", _run)
    return seen


def test_build_runs_in_the_given_directory(tmp_path, commands):
    result = CliRunner().invoke(cli, ["build", str(tmp_path)])

    assert result.exit_code == 0, result.exception
    assert commands == [(tmp_path.resolve(), "make")]
    assert "ran make" in result.output
    assert "Build succeeded" in result.output


def test_clean_runs_before_the_build(tmp_path, commands):
    result = CliRunner().invoke(cli, ["build", str(tmp_path), "--clean", "--target", "firmware"])

    assert result.exit_code == 0, result.exception
    assert [c for _, c in commands] == ["make clean", "make firmware"]


def test_failed_build_exits_1(tmp_path, commands):
    result = CliRunner().invoke(cli, ["build", str(tmp_path), "--target", "bad"])

    assert result.exit_code == 1
    assert "timed out" in result.output
    assert "Build failed" in result.output
