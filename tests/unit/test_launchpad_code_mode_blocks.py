"""A Web Launchpad project in Python mode keeps its blocks when it is reopened."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

JS = (Path(__file__).resolve().parents[2] / "web" / "launchpad" / "js").as_uri()

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def run_js(source: str):
    """Run an ES module (@JS@ is web/launchpad/js) and return the JSON it prints."""
    result = subprocess.run(
        ["node", "--input-type=module", "-e", source.replace("@JS@", JS)],
        capture_output=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


SETUP = """
import { fromEoStudio, makeBlock, newProject, toEoStudio } from "@JS@/core.js";
import { History } from "@JS@/store.js";
const project = newProject({ blocks: [makeBlock("print", { text: "hi" })] });
project.mode = "code";
project.code = "print(1)\\n";
const file = JSON.parse(JSON.stringify(toEoStudio(project)));
const types = (p) => p.blocks.map((b) => b.type);
"""


def test_reopening_and_undo_keep_the_blocks() -> None:
    out = run_js(
        SETUP
        + """
const history = new History();
history.push(project);
const back = fromEoStudio(file);
console.log(JSON.stringify({ mode: back.mode, code: back.code, reopened: types(back), undone: types(history.undo(project)) }));
"""
    )
    assert out == {"mode": "code", "code": "print(1)\n", "reopened": ["print"], "undone": ["print"]}


def test_unreadable_blocks_only_stop_a_blocks_project() -> None:
    out = run_js(
        SETUP
        + """
file.metadata.launchpad.blocks = [{ type: "from_a_newer_version" }];
const back = fromEoStudio(file);
file.metadata.launchpad.mode = "blocks";
let error = "";
try { fromEoStudio(file); } catch (e) { error = e.message; }
console.log(JSON.stringify({ code: back.code, blocks: types(back), error }));
"""
    )
    assert out == {"code": "print(1)\n", "blocks": [], "error": "unknown block type: from_a_newer_version"}
