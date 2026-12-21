"""The install and Python steps in docs/getting-started.md have to work as written."""

import re
from pathlib import Path

from click.testing import CliRunner

from eostudio.cli.main import cli
from eostudio.formats.stl import import_stl

ROOT = Path(__file__).resolve().parents[2]
GUIDE = (ROOT / "docs" / "getting-started.md").read_text(encoding="utf-8")


def test_the_python_example_runs(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    blocks = re.findall(r"```python\n(.*?)```", GUIDE, re.S)
    assert blocks
    for block in blocks:
        exec(compile(block, "getting-started.md", "exec"), {})
    assert len(import_stl("cube.stl").faces) == 12
    assert import_stl("sphere.stl").faces


def test_every_extra_exists():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    section = re.search(r"\[project\.optional-dependencies\]\n(.*?)\n\[", pyproject, re.S)[1]
    defined = set(re.findall(r"^([\w-]+) = \[", section, re.M))
    named = set(re.findall(r'"\.\[([\w-]+)\]"', GUIDE))
    assert named and named <= defined


def test_the_version_output_is_current():
    shown = re.search(r"# Output: (EoStudio, version .*)", GUIDE)[1]
    assert CliRunner().invoke(cli, ["--version"], prog_name="EoStudio").output.strip() == shown
