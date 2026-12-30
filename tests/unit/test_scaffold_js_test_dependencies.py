"""The JavaScript templates declare every package their files import."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from eostudio.core.scaffold import ScaffoldConfig, Scaffolder


@pytest.fixture(autouse=True)
def _no_post_scaffold(monkeypatch):
    monkeypatch.setattr(Scaffolder, "post_scaffold", staticmethod(lambda output_dir, config: None))


def _undeclared(root):
    package = json.loads((root / "package.json").read_text(encoding="utf-8"))
    declared = {**package.get("dependencies", {}), **package.get("devDependencies", {})}
    imported = set()
    for path in root.rglob("*"):
        if path.suffix in (".ts", ".tsx", ".js", ".vue"):
            for name in re.findall(r'(?:from|import) "([^"./][^"]*)"', path.read_text(encoding="utf-8")):
                imported.add("/".join(name.split("/")[: 2 if name.startswith("@") else 1]))
    return sorted(imported - set(declared))


@pytest.mark.parametrize("template", ["react", "nextjs", "nuxt", "react-native"])
def test_imported_packages_are_declared(tmp_path, template):
    root = Path(Scaffolder().create(ScaffoldConfig("demo", template, str(tmp_path))))
    assert _undeclared(root) == []
    assert "test" in json.loads((root / "package.json").read_text(encoding="utf-8"))["scripts"]


@pytest.mark.parametrize(
    ("template", "config", "test"),
    [
        ("react", "vite.config.ts", "src/__tests__/App.test.tsx"),
        ("nextjs", "vitest.config.ts", "__tests__/page.test.tsx"),
    ],
)
def test_component_tests_have_a_dom_and_import_what_they_use(tmp_path, template, config, test):
    root = Path(Scaffolder().create(ScaffoldConfig("demo", template, str(tmp_path))))
    assert 'environment: "jsdom"' in (root / config).read_text(encoding="utf-8")
    source = (root / test).read_text(encoding="utf-8")
    assert 'import { expect, test } from "vitest";' in source
    assert 'import "@testing-library/jest-dom/vitest";' in source


def test_react_native_gets_the_react_version_it_requires(tmp_path):
    root = Path(Scaffolder().create(ScaffoldConfig("demo", "react-native", str(tmp_path))))
    package = json.loads((root / "package.json").read_text(encoding="utf-8"))
    # react-native 0.74 has the exact peer dependency react 18.2.0; npm rejects any other version.
    assert package["dependencies"]["react"] == "18.2.0"
    assert package["devDependencies"]["react-test-renderer"] == "18.2.0"


@pytest.mark.parametrize("template", ["react", "nextjs"])
def test_typescript_builds_have_the_node_types(tmp_path, template):
    root = Path(Scaffolder().create(ScaffoldConfig("demo", template, str(tmp_path))))
    assert "@types/node" in json.loads((root / "package.json").read_text(encoding="utf-8"))["devDependencies"]
