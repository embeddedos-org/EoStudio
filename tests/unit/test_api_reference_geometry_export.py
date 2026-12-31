"""The geometry and project parts of docs/api-reference.md match the code."""

from __future__ import annotations

import re
from pathlib import Path

from eostudio.core.geometry import primitives, transforms

DOCS = (Path(__file__).resolve().parents[2] / "docs" / "api-reference.md").read_text(encoding="utf-8")


def _example(heading):
    return re.search(rf"^### {heading}\n+```python\n(.*?)```", DOCS, re.M | re.S)[1]


def test_documented_matrix_and_transform_members_exist():
    for name in re.findall(r"\bMatrix4\.(\w+)\(", _example("Primitives")):
        assert hasattr(primitives.Matrix4, name), name
    members = re.findall(r"^([qt])\.(\w+)\(", _example("Transforms"), re.M)
    assert members
    for variable, name in members:
        assert hasattr({"q": transforms.Quaternion, "t": transforms.Transform}[variable], name), name


def test_project_example_runs(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    exec(compile(_example("Project"), "api-reference.md", "exec"), {})
    assert (tmp_path / "output.eostudio").is_file()
    assert (tmp_path / "output.stl").read_text(encoding="utf-8").startswith("solid")
