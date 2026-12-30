"""The Vue and Svelte templates load their framework plugin and declare what they import."""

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


@pytest.mark.parametrize(("template", "plugin"), [("vue", "vue()"), ("svelte", "sveltekit()")])
def test_vite_loads_the_framework_plugin(tmp_path, template, plugin):
    root = Path(Scaffolder().create(ScaffoldConfig("demo", template, str(tmp_path))))
    assert f"plugins: [{plugin}]" in (root / "vite.config.ts").read_text(encoding="utf-8")
    assert _undeclared(root) == []


def test_svelte_page_has_both_required_placeholders(tmp_path):
    root = Path(Scaffolder().create(ScaffoldConfig("demo", "svelte", str(tmp_path))))
    html = (root / "src" / "app.html").read_text(encoding="utf-8")
    assert html.index("%sveltekit.head%") < html.index("</head>") < html.index("%sveltekit.body%")
    package = json.loads((root / "package.json").read_text(encoding="utf-8"))
    assert package["type"] == "module"
