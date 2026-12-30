"""Save to board writes the program unchanged, wherever an emoji falls."""

from __future__ import annotations

import io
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


def _saved(program: str) -> str:
    """Run the script the launchpad sends to the board and return the main.py it writes."""
    script = run_js(
        'import { saveMainScript } from "@JS@/core.js";\n'
        f"console.log(JSON.stringify(saveMainScript({json.dumps(program)})));"
    )
    raw = io.BytesIO()
    file = io.TextIOWrapper(raw, encoding="utf-8", newline="")
    file.close = file.flush  # type: ignore[method-assign]
    exec(script, {"open": lambda name, mode: file, "print": lambda *args: None})
    return raw.getvalue().decode("utf-8")


@pytest.mark.parametrize("before", [510, 511, 512, 1023])
def test_program_with_an_emoji_is_saved_unchanged(before: int) -> None:
    program = "#" * before + "\U0001f600\nprint(1)\n"
    assert _saved(program) == program
