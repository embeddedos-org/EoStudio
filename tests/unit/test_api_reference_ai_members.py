"""Every method that docs/api-reference.md calls on an EoStudio object exists."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from eostudio.core.ai.agent import DesignAgent
from eostudio.core.ai.llm_client import LLMClient
from eostudio.core.ai.simulator import AISimulator
from eostudio.core.ai.smart_chat import ChatResponse, SmartChat
from eostudio.core.geometry.primitives import create_cube
from eostudio.formats.stl import STLExporter, import_stl

PAGE = (Path(__file__).resolve().parents[2] / "docs" / "api-reference.md").read_text(encoding="utf-8")
CODE = "\n".join(re.findall(r"```python\n(.*?)```", PAGE, re.S))


@pytest.mark.parametrize(
    ("variable", "obj"),
    [
        ("client", LLMClient()),
        ("agent", DesignAgent()),
        ("chat", SmartChat()),
        ("response", ChatResponse()),
        ("sim", AISimulator()),
        ("exporter", STLExporter()),
    ],
)
def test_documented_members_exist(variable, obj):
    members = set(re.findall(rf"\b{variable}\.(\w+)", CODE))
    assert members
    assert [m for m in sorted(members) if not hasattr(obj, m)] == []


def test_exporter_example_writes_an_stl_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    example = re.search(r"```python\n(.*?)```", PAGE.split("### Exporters\n")[1], re.S)[1]
    exec(compile(example, "api-reference.md", "exec"), {"mesh": create_cube(1.0)})
    assert len(import_stl("output.stl").faces) == 12
