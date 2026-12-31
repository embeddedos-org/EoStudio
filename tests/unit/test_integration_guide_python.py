"""The Python examples in docs/integration-guide.md run as written."""

from __future__ import annotations

import re
from pathlib import Path

from eostudio.formats.stl import import_stl

PAGE = (Path(__file__).resolve().parents[2] / "docs" / "integration-guide.md").read_text(encoding="utf-8")
EOSIM, EXPORT = re.findall(r"```python\n(.*?)```", PAGE, re.S)


def test_the_eosim_example_reaches_the_plugin():
    names: dict = {}
    exec(compile(EOSIM, "integration-guide.md", "exec"), names)
    # Without EoSim the plugin answers that the bridge is missing; no exception is hidden in "error".
    assert [r["platform"] for r in names["results"]] == ["stm32f4"]


def test_the_export_example_writes_the_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    exec(compile(EXPORT, "integration-guide.md", "exec"), {})
    assert len(import_stl("output.stl").faces) == 12
