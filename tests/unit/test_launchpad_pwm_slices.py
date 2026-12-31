"""The Web Launchpad picks Pico pins whose PWM frequencies do not clash."""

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
import { BOARD_PROFILES, autoPins } from "@JS@/hw.js";
import { STARTERS } from "@JS@/starters.js";
const place = (types, board = "pico") => {
  const hw = [];
  types.forEach((type, i) => hw.push({ id: `p${i}`, type, pins: autoPins(type, BOARD_PROFILES[board], hw) }));
  return hw.map((p) => Object.values(p.pins)[0]);
};
"""


def _slice(pin: str) -> int:
    """GPIO 2n and 2n+1 are the outputs of PWM slice n (RP2040 data sheet, PWM)."""
    return int(pin[2:]) // 2 % 8


def test_radar_mission_keeps_servo_and_buzzer_apart() -> None:
    parts = run_js(
        SETUP + 'console.log(JSON.stringify(STARTERS.find((m) => m.id === "radar").hardware(BOARD_PROFILES.pico)));'
    )
    pins = {p["id"]: list(p["pins"].values())[0] for p in parts}
    assert _slice(pins["servo1"]) != _slice(pins["beeper1"])


@pytest.mark.parametrize("types", [["servo", "led"], ["buzzer", "servo"], ["buzzer", "buzzer"], ["motor", "servo"]])
def test_different_frequencies_get_different_slices(types: list) -> None:
    first, second = run_js(SETUP + f"console.log(JSON.stringify(place({json.dumps(types)})));")
    assert _slice(first) != _slice(second)


def test_equal_frequencies_may_share_a_slice_and_esp32_is_unchanged() -> None:
    out = run_js(SETUP + 'console.log(JSON.stringify([place(["led", "led"]), place(["servo", "led"], "esp32_devkitc")]));')
    assert out == [["GP0", "GP1"], ["GPIO4", "GPIO5"]]
