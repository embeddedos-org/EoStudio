"""The KiCad inventory lists every placed component once."""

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


def test_library_definitions_are_not_components(tmp_path):
    library = '(lib_symbols (symbol "Device:R" (property "Reference" "R" (at 0 0 0)) (symbol "R_0_1")))'

    assert inventory(tmp_path, library + symbol("R1", "10k")) == [("R1", "10k")]


def test_units_of_one_part_are_one_component(tmp_path):
    body = symbol("U1", "LM358", 1) + symbol("U1", "LM358", 2) + symbol("U1", "LM358", 3)

    assert inventory(tmp_path, body) == [("U1", "LM358")]


def test_clashing_and_unnumbered_parts_stay_visible(tmp_path):
    body = symbol("R1", "1k") + symbol("R1", "2k") + symbol("U?", "A", 1) + symbol("U?", "B", 2)

    assert inventory(tmp_path, body) == [("R1", "1k"), ("R1", "2k"), ("U?", "A"), ("U?", "B")]
