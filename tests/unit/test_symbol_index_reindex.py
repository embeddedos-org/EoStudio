"""Re-indexing a changed file replaces its symbols."""

from eostudio.core.ai.workspace_intelligence import SymbolIndex, WorkspaceIntelligence


def test_reindex_drops_removed_symbols_and_moves_the_rest():
    index = SymbolIndex()
    index.index_file("a.py", "def gone(): pass\ndef kept(): pass\n", "python")
    index.index_file("a.py", "\n\n\ndef kept(): pass\n", "python")
    assert index.find_symbol("gone") == []
    assert index.search("gone") == []
    assert [s.line for s in index.find_symbol("kept")] == [4]


def test_same_name_in_another_file_is_kept():
    index = SymbolIndex()
    index.index_file("a.py", "def run(): pass\n", "python")
    index.index_file("b.py", "def run(): pass\n", "python")
    index.index_file("a.py", "x = 1\n", "python")
    assert [s.file for s in index.find_symbol("run")] == ["b.py"]


def test_workspace_search_after_an_edit(tmp_path):
    source = tmp_path / "app.py"
    source.write_text("def login(): pass\n")
    wi = WorkspaceIntelligence(str(tmp_path))
    wi.index()
    source.write_text("def sign_in(): pass\n")
    wi.index()
    assert wi.semantic_search("login") == []
    assert [r["name"] for r in wi.semantic_search("sign_in")] == ["sign_in"]
