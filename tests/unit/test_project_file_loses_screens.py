"""A project's screens survive load and save and reach generate_code()."""

import json

from eostudio.codegen import generate_code
from eostudio.formats.project import EoStudioProject
from eostudio.templates.samples import create_project_from_template


def test_load_and_save_keep_the_screens(tmp_path):
    path = create_project_from_template("iot-dashboard", str(tmp_path))
    with open(path, encoding="utf-8") as fh:
        before = json.load(fh)["screens"]
    EoStudioProject.load(path).save(path)
    with open(path, encoding="utf-8") as fh:
        assert before and json.load(fh)["screens"] == before


def test_template_screens_are_generated(tmp_path):
    path = create_project_from_template("iot-dashboard", str(tmp_path))
    assert "Sensor Readings" in generate_code(path, "desktop-qt", str(tmp_path / "out"))["main.py"]


def test_scene_screens_still_win(tmp_path):
    data = {
        "screens": [{"name": "Project", "components": []}],
        "scenes": {"Main": {"screens": [{"name": "Scene", "components": []}]}},
        "active_scene": "Main",
    }
    path = tmp_path / "p.EoStudio"
    path.write_text(json.dumps(data), encoding="utf-8")
    files = generate_code(str(path), "flutter", str(tmp_path / "out"))
    assert "lib/screens/scene_screen.dart" in files
    assert "lib/screens/project_screen.dart" not in files


def test_file_without_screens_still_loads():
    assert EoStudioProject.from_dict({"name": "Old"}).screens == []
