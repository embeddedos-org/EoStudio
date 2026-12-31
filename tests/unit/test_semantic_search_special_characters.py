"""Workspace search accepts any text, not only valid regular expressions."""

from __future__ import annotations

import pytest

from eostudio.core.ai.workspace_intelligence import SymbolIndex, WorkspaceIntelligence


@pytest.mark.parametrize("query", ["main(", "c++", "items[", "*args"])
def test_semantic_search_finds_literal_text(tmp_path, query):
    (tmp_path / "app.py").write_text(f"def main():\n    pass\n\n# note: {query}\n", encoding="utf-8")
    results = WorkspaceIntelligence(str(tmp_path)).semantic_search(query)
    assert 4 in [r["line"] for r in results]


def test_regular_expressions_still_work():
    index = SymbolIndex()
    index.index_file("a.py", "def get_user(): pass\ndef get_users(): pass\ndef run(): pass\n", "python")
    assert [s.name for s in index.search("^get_users?$")] == ["get_user", "get_users"]
