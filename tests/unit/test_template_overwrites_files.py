"""ProjectManager.create_from_template() does not overwrite files."""

import pytest

from eostudio.core.ide import project_manager


@pytest.fixture()
def manager(tmp_path, monkeypatch):
    monkeypatch.setattr(project_manager, "_EOSTUDIO_DIR", tmp_path / "home")
    monkeypatch.setattr(project_manager, "_RECENT_PROJECTS_FILE", tmp_path / "home" / "recent_projects.json")
    return project_manager.ProjectManager()


def test_existing_file_is_kept(manager, tmp_path):
    (tmp_path / "main.py").write_text("my_work = 42\n", encoding="utf-8")
    with pytest.raises(FileExistsError, match="main.py"):
        manager.create_from_template("python-basic", str(tmp_path), "app")
    assert (tmp_path / "main.py").read_text(encoding="utf-8") == "my_work = 42\n"
    assert not (tmp_path / "requirements.txt").exists()


def test_folder_without_template_files_is_accepted(manager, tmp_path):
    (tmp_path / "notes.txt").write_text("mine", encoding="utf-8")
    manager.create_from_template("python-basic", str(tmp_path), "app")
    assert "def main()" in (tmp_path / "main.py").read_text(encoding="utf-8")
    assert (tmp_path / "notes.txt").read_text(encoding="utf-8") == "mine"
