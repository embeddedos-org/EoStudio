"""A project's own script or target must win over the standard task of that name."""

from __future__ import annotations

import json
from pathlib import Path
from unittest import mock

from eostudio.core.devtools.build_system import BuildSystemManager


def _command(manager: BuildSystemManager, task: str) -> str:
    with mock.patch.object(manager, "_run", side_effect=lambda command: command):
        return manager.run_task(task)


def test_package_json_clean_script(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(json.dumps({"scripts": {"clean": "rimraf dist", "lint": "eslint ."}}))
    manager = BuildSystemManager(str(tmp_path))
    assert _command(manager, "clean") == "npm run clean"
    assert _command(manager, "lint") == "npm run lint"
    assert _command(manager, "build") == "npm run build"
    assert [t.name for t in manager.get_tasks()] == ["build", "test", "clean", "run", "lint"]


def test_makefile_build_target(tmp_path: Path) -> None:
    (tmp_path / "Makefile").write_text("docs:\n\t@echo docs\nbuild:\n\t@echo build\n")
    manager = BuildSystemManager(str(tmp_path))
    assert _command(manager, "build") == "make build"
    assert _command(manager, "clean") == "make clean"
    names = [t.name for t in manager.get_tasks()]
    assert len(names) == len(set(names))


def test_standard_tasks_without_project_scripts(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text("{}")
    assert _command(BuildSystemManager(str(tmp_path)), "clean") == "rm -rf node_modules dist build"
