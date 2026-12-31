"""a profiled script sees its own __file__ and the modules next to it."""

import sys

from eostudio.core.ide.code_intelligence import CodeIntelligence


def _profile(tmp_path, source):
    path = tmp_path / "script_to_profile.py"
    path.write_text(source, encoding="utf-8")
    before = sys.path[:]
    result = CodeIntelligence().profile(str(path))
    assert sys.path == before
    return result


def test_file_is_defined(tmp_path):
    source = "import json, pathlib\nout = pathlib.Path(__file__).with_name('out.txt')\nout.write_text(__name__)\n"
    result = _profile(tmp_path, source)
    assert result.call_count > 0
    assert (tmp_path / "out.txt").read_text() == "__main__"


def test_sibling_module_is_importable(tmp_path, monkeypatch):
    (tmp_path / "profiled_helper.py").write_text("def work():\n    return 1\n", encoding="utf-8")
    monkeypatch.delitem(sys.modules, "profiled_helper", raising=False)
    result = _profile(tmp_path, "import profiled_helper\nassert profiled_helper.work() == 1\n")
    sys.modules.pop("profiled_helper", None)
    assert "failed" not in result.recommendations[0]
    assert result.call_count > 0
