"""The Web Launchpad offers export only for boards under an open licence."""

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


def _allowed(licences: list) -> list:
    return run_js(
        'import { licenceAllowsRemix } from "@JS@/kicad.js";\n'
        f"console.log(JSON.stringify({json.dumps(licences)}.map((l) => licenceAllowsRemix(l))));"
    )


def test_noncommercial_and_noderivatives_boards_are_view_only() -> None:
    licences = ["CC-BY-NC-4.0", "CC-BY-ND-4.0", "CC-BY-NC-SA-4.0", "CC-BY-NC-ND-4.0", "Licence: CC-BY-NC"]
    assert _allowed(licences) == [False] * len(licences)


def test_open_licences_still_allow_export() -> None:
    licences = ["CC-BY-4.0", "CC-BY-SA-4.0", "CC-BY", "CERN-OHL-S-2.0", "MIT License", "Apache-2.0"]
    assert _allowed(licences) == [True] * len(licences)
