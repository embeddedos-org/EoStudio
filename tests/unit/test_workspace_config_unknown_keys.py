"""ProjectManager.add_folder_to_workspace() keeps the rest of workspace.json."""

import json

import pytest

from eostudio.core.ide import project_manager


@pytest.fixture()
def manager(tmp_path, monkeypatch):
    monkeypatch.setattr(project_manager, "_EOSTUDIO_DIR", tmp_path / "home")
    monkeypatch.setattr(project_manager, "_RECENT_PROJECTS_FILE", tmp_path / "home" / "recent_projects.json")
    return project_manager.ProjectManager()


@pytest.fixture()
def config_file(manager, tmp_path):
    manager.create("app", str(tmp_path / "app"))
    manager.open("app")
    return tmp_path / "app" / ".eostudio" / "workspace.json"


def test_unknown_key_does_not_erase_the_settings(manager, config_file, tmp_path):
    before = {"folders": ["app"], "settings": {"tabSize": 2}, "extensions": ["x"], "tasks": [{"name": "t"}], "v": 2}
    config_file.write_text(json.dumps(before), encoding="utf-8")
    assert manager.get_workspace_config(str(tmp_path / "app")).settings == {"tabSize": 2}
    manager.add_folder_to_workspace(str(tmp_path / "lib"))
    after = json.loads(config_file.read_text(encoding="utf-8"))
    assert after == {**before, "folders": ["app", str((tmp_path / "lib").resolve())]}


@pytest.mark.parametrize("text", ['{"settings": {"tabSize": 2},}', "[1]"])
def test_unreadable_file_is_left_alone(manager, config_file, tmp_path, text):
    config_file.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match="Cannot update"):
        manager.add_folder_to_workspace(str(tmp_path / "lib"))
    assert config_file.read_text(encoding="utf-8") == text
