"""The Web Launchpad's wiring diagram shows every pad of the board."""

from __future__ import annotations

import json
import re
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


@pytest.mark.parametrize("board", ["pico", "esp32_devkitc"])
def test_every_pad_is_drawn(board: str) -> None:
    out = run_js(
        'import { wiringSvg } from "@JS@/cad.js";\nimport { BOARD_PROFILES } from "@JS@/hw.js";\n'
        f"const p = BOARD_PROFILES.{board};\n"
        'console.log(JSON.stringify({ svg: wiringSvg({ name: "x", hardware: [] }, p), left: p.layout.left, right: p.layout.right }));'
    )
    dots = re.findall(r'<circle cx="(\d+)" cy="(\d+)"', out["svg"])
    assert len(dots) == len(set(dots)) == len(out["left"]) + len(out["right"])
    labels = re.findall(r'text-anchor="(?:start|end)">([^<]+)</text>', out["svg"])
    assert labels == out["left"] + out["right"]
