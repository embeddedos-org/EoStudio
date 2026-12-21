"""generate_code() uses the project's own components when the active scene has none."""

from __future__ import annotations

from eostudio.codegen import generate_code
from eostudio.formats.project import EoStudioProject
from eostudio.templates.samples import create_project_from_template


def _scad(project_file, tmp_path):
    return generate_code(str(project_file), "openscad", str(tmp_path / "out"))["model.scad"]


def test_built_in_template_generates_its_design(tmp_path):
    code = _scad(create_project_from_template("mechanical-part", str(tmp_path)), tmp_path)
    assert "cube([60, 40, 5]);" in code
    assert "Default scene" not in code


def test_components_added_to_the_project_are_generated(tmp_path):
    project = EoStudioProject(name="ball")
    project.add_scene("Main")
    project.add_component({"type": "sphere", "radius": 7})
    path = tmp_path / "ball.EoStudio"
    project.save(str(path))
    assert "sphere(r=7);" in _scad(path, tmp_path)


def test_scene_components_still_win(tmp_path):
    project = EoStudioProject(name="scene")
    project.add_scene("Main", {"components": [{"type": "cube", "size": 3}]})
    project.add_component({"type": "sphere", "radius": 7})
    path = tmp_path / "scene.EoStudio"
    project.save(str(path))
    code = _scad(path, tmp_path)
    assert "cube(3);" in code
    assert "sphere" not in code
