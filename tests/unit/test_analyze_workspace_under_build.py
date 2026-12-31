"""Ignored folder names count only inside the workspace."""

import pytest

from eostudio.core.ide.code_intelligence import CodeIntelligence


@pytest.fixture()
def workspace(tmp_path):
    root = tmp_path / "build" / "dist" / "app"
    block = "".join(f"value_{i} = {i}\n" for i in range(6))
    for name in ("one.py", "two.py", "dist/copy.py"):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("import json\n" + block, encoding="utf-8")
    return root


def test_diagnose_workspace(workspace):
    found = CodeIntelligence(str(workspace)).diagnose_workspace()
    assert set(found) == {str(workspace / "one.py"), str(workspace / "two.py")}


def test_find_duplicates(workspace):
    blocks = CodeIntelligence(str(workspace)).find_duplicates()
    assert blocks
    assert {b.file_a for b in blocks} | {b.file_b for b in blocks} == {
        str(workspace / "one.py"),
        str(workspace / "two.py"),
    }
