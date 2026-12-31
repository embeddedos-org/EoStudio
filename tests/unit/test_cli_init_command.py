"""``EoStudio init`` drives the real ProjectManager."""

from __future__ import annotations

import pytest
from click.testing import CliRunner

from eostudio.cli.main import cli
from eostudio.core.ide import project_manager


@pytest.fixture(autouse=True)
def recent_projects(tmp_path, monkeypatch):
    """Keep the test out of the user's recent-projects list."""
    monkeypatch.setattr(project_manager, "_EOSTUDIO_DIR", tmp_path / "home")
    monkeypatch.setattr(project_manager, "_RECENT_PROJECTS_FILE", tmp_path / "home" / "recent_projects.json")


def test_init_detects_the_project_and_creates_the_workspace(tmp_path):
    project = tmp_path / "engine"
    project.mkdir()
    (project / "Cargo.toml").write_text("[package]\n", encoding="utf-8")

    result = CliRunner().invoke(cli, ["init", str(project)])

    assert result.exit_code == 0, result.exception
    assert "Detected language : rust" in result.output
    assert "Detected build    : cargo" in result.output
    assert f"Workspace 'engine' initialised at {project}" in result.output
    assert (project / ".eostudio" / "workspace.json").is_file()


def test_name_option_and_new_directory(tmp_path):
    project = tmp_path / "new"

    result = CliRunner().invoke(cli, ["init", str(project), "--name", "demo"])

    assert result.exit_code == 0, result.exception
    assert "Workspace 'demo'" in result.output
    assert project.is_dir()
