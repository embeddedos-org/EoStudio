"""docs/ai-guide.md names only settings, options and members that exist."""

from __future__ import annotations

import re
from pathlib import Path

from eostudio.cli.main import cli
from eostudio.core.ai.simulator import AISimulator
from eostudio.core.ai.smart_chat import ChatResponse

ROOT = Path(__file__).resolve().parents[2]
PAGE = (ROOT / "docs" / "ai-guide.md").read_text(encoding="utf-8")


def test_environment_variables_are_read():
    source = (ROOT / "eostudio" / "core" / "ai" / "llm_client.py").read_text(encoding="utf-8")
    named = set(re.findall(r"^\| `(EOSTUDIO_\w+)`", PAGE, re.M))
    assert named
    assert [name for name in sorted(named) if f'"{name}"' not in source] == []


def test_ask_options_exist():
    known = {opt for param in cli.commands["ask"].params for opt in param.opts}
    used = {opt for line in re.findall(r"^EoStudio ask (.*)$", PAGE, re.M) for opt in re.findall(r"--[\w-]+", line)}
    assert used and used <= known


def test_members_in_the_python_examples_exist():
    for variable, obj in (("sim", AISimulator()), ("response", ChatResponse())):
        members = set(re.findall(rf"\b{variable}\.(\w+)", PAGE))
        assert members
        assert [m for m in sorted(members) if not hasattr(obj, m)] == []
