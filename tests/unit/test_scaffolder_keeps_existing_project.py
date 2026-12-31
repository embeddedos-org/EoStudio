"""Scaffolder.create() does not write over a project that is already there."""

from __future__ import annotations

import pytest

from eostudio.core.scaffold import ScaffoldConfig, Scaffolder


@pytest.fixture(autouse=True)
def _no_post_scaffold(monkeypatch):
    monkeypatch.setattr(Scaffolder, "post_scaffold", staticmethod(lambda output_dir, config: None))


def test_existing_project_is_left_alone(tmp_path):
    config = ScaffoldConfig("shop", "flask", str(tmp_path))
    Scaffolder().create(config)
    routes = tmp_path / "shop" / "app" / "routes.py"
    routes.write_text("# my work\n", encoding="utf-8")
    with pytest.raises(FileExistsError, match="not empty"):
        Scaffolder().create(config)
    assert routes.read_text(encoding="utf-8") == "# my work\n"


@pytest.mark.parametrize("existing", [None, ".git"])
def test_empty_directory_or_fresh_repository_is_used(tmp_path, existing):
    project = tmp_path / "shop"
    project.mkdir()
    if existing:
        (project / existing).mkdir()
    assert Scaffolder().create(ScaffoldConfig("shop", "flask", str(tmp_path))) == str(project)
    assert (project / "app" / "routes.py").is_file()
