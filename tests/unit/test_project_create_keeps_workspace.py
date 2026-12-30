"""ProjectManager.create() keeps the configuration of an existing workspace."""

import pytest

from eostudio.core.ide import project_manager
from eostudio.core.ide.project_manager import WorkspaceConfig


@pytest.fixture()
def manager(tmp_path, monkeypatch):
    monkeypatch.setattr(project_manager, "_EOSTUDIO_DIR", tmp_path / "home")
    monkeypatch.setattr(project_manager, "_RECENT_PROJECTS_FILE", tmp_path / "home" / "recent_projects.json")
    return project_manager.ProjectManager()


def test_existing_workspace_is_kept(manager, tmp_path):
    root = str(tmp_path / "app")
    manager.create("app", root)
    saved = WorkspaceConfig(folders=[root, "lib"], settings={"tabSize": 2}, extensions=["x"], tasks=[{"name": "t"}])
    manager.save_workspace_config(root, saved)
    project = manager.create("renamed", root)
    assert manager.get_workspace_config(root) == saved
    assert project == {"name": "renamed", "path": root}
    assert manager.list_projects() == ["app", "renamed"]


def test_new_workspace_is_still_written(manager, tmp_path):
    root = str(tmp_path / "app")
    manager.create("app", root)
    assert (tmp_path / "app" / ".eostudio" / "workspace.json").is_file()
    assert manager.get_workspace_config(root).folders == [root]
