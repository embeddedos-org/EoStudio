"""a byte order mark does not keep a Python file from being analysed."""

import pytest

from eostudio.core.ide.code_intelligence import CodeIntelligence


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig"])
def test_analysis(tmp_path, encoding):
    path = tmp_path / "tool.py"
    path.write_text("def run():\n    return 1\n", encoding=encoding)
    ci = CodeIntelligence()
    assert [d.code for d in ci.diagnose(str(path))] == []
    assert [m.function for m in ci.complexity_report(str(path))] == ["run"]
    assert ci.documentation_coverage(str(path))["total_public_symbols"] == 1
    assert ci.generate_tests(str(path)).covers_functions == ["run"]
