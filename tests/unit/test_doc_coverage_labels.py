"""undocumented symbols are listed as function or class."""

from eostudio.core.ide.code_intelligence import CodeIntelligence


def test_kind_of_undocumented_symbols(tmp_path):
    path = tmp_path / "tool.py"
    path.write_text("def f(): ...\nasync def g(): ...\nclass C: ...\n", encoding="utf-8")
    result = CodeIntelligence().documentation_coverage(str(path))
    assert result["undocumented"] == ["function 'f' (line 1)", "function 'g' (line 2)", "class 'C' (line 3)"]
