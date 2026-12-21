"""Scaffolded sources use identifiers their language accepts, whatever the project is called."""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from eostudio.core.scaffold import ScaffoldConfig, Scaffolder, TemplateRegistry

PYTHON_TEMPLATES = [t.name for t in TemplateRegistry().list() if t.language == "python"]


@pytest.fixture(autouse=True)
def _no_post_scaffold(monkeypatch):
    monkeypatch.setattr(Scaffolder, "post_scaffold", staticmethod(lambda output_dir, config: None))


def _create(template, tmp_path, name="My App"):
    return Path(Scaffolder().create(ScaffoldConfig(name, template, str(tmp_path))))


@pytest.mark.parametrize("name", ["My App", "my-app", "3d viewer"])
@pytest.mark.parametrize("template", PYTHON_TEMPLATES)
def test_python_templates_parse(template, name, tmp_path):
    for path in _create(template, tmp_path, name).rglob("*.py"):
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def test_entry_point_names_the_module_and_keeps_the_hyphenated_command(tmp_path):
    text = (_create("cli-click", tmp_path) / "pyproject.toml").read_text(encoding="utf-8")
    assert 'name = "my-app"' in text
    assert 'my-app = "my_app.cli:cli"' in text


@pytest.mark.parametrize("template", ["flutter-app", "dart-package"])
def test_dart_package_name_is_an_identifier(template, tmp_path):
    root = _create(template, tmp_path)
    assert "name: my_app\n" in (root / "pubspec.yaml").read_text(encoding="utf-8")
    for path in root.rglob("*.dart"):
        for package in re.findall(r"import 'package:([^/]+)/", path.read_text(encoding="utf-8")):
            assert package.isidentifier()


@pytest.mark.parametrize(
    "template,path,line",
    [
        ("rust-library", "Cargo.toml", '[lib]\nname = "my_app"'),
        ("go-grpc", "proto/service.proto", "package my_app;"),
        ("android-kotlin", "app/build.gradle.kts", 'applicationId = "com.example.my_app"'),
        ("ios-swiftui", "Tests/ContentViewTests.swift", "@testable import my_app\n"),
    ],
)
def test_other_languages_get_an_identifier(template, path, line, tmp_path):
    assert line in (_create(template, tmp_path) / path).read_text(encoding="utf-8")
