"""Scaffolder fills in placeholders in file paths as well as in file contents."""

from __future__ import annotations

from pathlib import Path

import pytest

from eostudio.core.scaffold import ScaffoldConfig, Scaffolder, TemplateRegistry


@pytest.fixture(autouse=True)
def _no_post_scaffold(monkeypatch):
    monkeypatch.setattr(Scaffolder, "post_scaffold", staticmethod(lambda output_dir, config: None))


def test_cli_click_package_is_named_after_the_project(tmp_path):
    root = Path(Scaffolder().create(ScaffoldConfig("demo", "cli-click", str(tmp_path))))
    assert (root / "demo" / "cli.py").is_file()
    assert (root / "demo" / "__init__.py").is_file()


@pytest.mark.parametrize("template", [t.name for t in TemplateRegistry().list()])
def test_no_placeholder_is_left_in_any_path(template, tmp_path):
    root = Path(Scaffolder().create(ScaffoldConfig("demo", template, str(tmp_path))))
    paths = [p.relative_to(root).as_posix() for p in root.rglob("*")]
    assert paths
    assert [p for p in paths if "{{" in p] == []
