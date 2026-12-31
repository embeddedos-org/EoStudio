"""A save that fails must leave the project file from the last good save alone."""

from __future__ import annotations

import pytest

from eostudio.formats.project import EoStudioProject


def test_failed_save_keeps_the_previous_file(tmp_path):
    path = tmp_path / "demo.EoStudio"
    project = EoStudioProject(name="demo")
    project.add_component({"type": "cube"})
    project.save(str(path))
    before = path.read_bytes()

    project.add_component({"position": object()})
    with pytest.raises(TypeError):
        project.save(str(path))

    assert path.read_bytes() == before
    assert EoStudioProject.load(str(path)).components == [{"type": "cube"}]


def test_saved_text_is_unchanged(tmp_path):
    path = tmp_path / "demo.EoStudio"
    project = EoStudioProject(name="W\u00fcrfel")
    project.save(str(path))
    assert "W\u00fcrfel" in path.read_text(encoding="utf-8")
    assert EoStudioProject.load(str(path)).to_dict() == project.to_dict()
