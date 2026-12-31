"""Unused-import diagnostics leave __future__ imports alone."""

from eostudio.core.ide.code_intelligence import CodeIntelligence


def _unused(tmp_path, source):
    path = tmp_path / "example.py"
    path.write_text(source, encoding="utf-8")
    return [d.message for d in CodeIntelligence().diagnose(str(path)) if d.code == "W003"]


def test_future_import_is_not_unused(tmp_path):
    assert _unused(tmp_path, "from __future__ import annotations\n\nx = 1\n") == []


def test_other_unused_imports_are_still_reported(tmp_path):
    source = "from __future__ import annotations\n\nimport json\nfrom os import path\n\nx = 1\n"
    assert _unused(tmp_path, source) == ["'json' imported but unused", "'path' imported but unused"]
