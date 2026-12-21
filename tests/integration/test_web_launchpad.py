"""Browser/desktop parity for the EoStudio Web Launchpad (web/launchpad).

The launchpad exports `.EoStudio` files. The fixture below is what its
exporter writes for the Blink starter (web/launchpad/test/core.test.mjs checks
the exporter still produces it byte for byte), so these tests pin that a file
made in the browser opens in desktop EoStudio unchanged.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from eostudio.formats.project import EoStudioProject

ROOT = Path(__file__).resolve().parents[2]
LAUNCHPAD = ROOT / "web" / "launchpad"
FIXTURE = LAUNCHPAD / "test" / "fixtures" / "blink.EoStudio"


def test_fixture_loads_in_desktop_project(tmp_path: Path) -> None:
    project = EoStudioProject.load(str(FIXTURE))
    assert project.name == "Blink"
    assert project.project_name == "Blink"
    lp = project.metadata["launchpad"]
    assert lp["format"] == 1
    assert lp["board"] == "pico"
    assert lp["blocks"][0]["type"] == "forever"
    assert 'Pin("LED", Pin.OUT)' in lp["code"]
    # Every desktop default setting is present, so nothing falls back to {}.
    assert set(project.settings) == {"units", "grid_size", "theme", "ai_endpoint", "ai_model"}


def test_desktop_save_keeps_launchpad_program(tmp_path: Path) -> None:
    original = json.loads(FIXTURE.read_text(encoding="utf-8"))
    project = EoStudioProject.load(str(FIXTURE))
    out = tmp_path / "blink.EoStudio"
    project.save(str(out))
    saved = json.loads(out.read_text(encoding="utf-8"))
    # Saving updates `modified`; everything else survives the desktop round trip.
    saved.pop("modified")
    original.pop("modified")
    assert saved == original


def test_fixture_has_exactly_the_desktop_keys() -> None:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert list(data) == list(EoStudioProject().to_dict())


def test_launchpad_is_self_contained() -> None:
    """The page loads nothing from another host (no CDN, fonts or analytics)."""
    for path in LAUNCHPAD.rglob("*"):
        if path.suffix not in {".html", ".css", ".js"} or "test" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        for needle in ("<script src=\"http", "googletagmanager", "gtag(", "@import", "fonts.googleapis"):
            assert needle not in text, f"{path.relative_to(ROOT)} contains {needle!r}"
        assert " style=\"" not in text, f"{path.relative_to(ROOT)} has an inline style (blocked by the lab CSP)"


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_launchpad_unit_tests_pass() -> None:
    result = subprocess.run(
        ["node", "--test", *sorted(str(p) for p in (LAUNCHPAD / "test").glob("*.test.mjs"))],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
