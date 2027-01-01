"""The KiCad inventory reads values that contain quotes."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills" / "eostudio-kicad" / "scripts" / "sch_inventory.py"


def inventory(tmp_path, body: str) -> list:
    path = tmp_path / "board.kicad_sch"
    path.write_text(f"(kicad_sch (version 20230121) (generator eeschema)\n{body}\n)", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(path), "--json"], capture_output=True, encoding="utf-8", timeout=60, check=False
    )
    assert result.returncode == 0, result.stderr
    return [(row["reference"], row["value"]) for row in json.loads(result.stdout)]


def symbol(ref: str, value: str, unit: int = 1) -> str:
    return (
        f'(symbol (lib_id "Lib:X") (at 10 10 0) (unit {unit})'
        f' (property "Reference" "{ref}" (at 0 0 0)) (property "Value" "{value}" (at 0 0 0)))'
    )


def test_escaped_quotes_and_backslashes_are_read(tmp_path):
    body = symbol("J1", r"1/4\" jack (mono)") + symbol("R1", r"a\\b") + symbol("R2", "10k")

    assert inventory(tmp_path, body) == [("J1", '1/4" jack (mono)'), ("R1", "a\\b"), ("R2", "10k")]


def test_parenthesis_after_a_quote(tmp_path):
    assert inventory(tmp_path, symbol("J1", r"3.5\" (drive")) == [("J1", '3.5" (drive')]
