"""PerformanceProfiler lists recursive functions among the hotspots."""

from eostudio.core.ide.code_intelligence import CodeIntelligence


def _calls(tmp_path, source):
    path = tmp_path / "program.py"
    path.write_text(source, encoding="utf-8")
    result = CodeIntelligence().profile(str(path))
    return {h["function"]: h["calls"] for h in result.hotspots}, result


def test_recursive_function_is_a_hotspot(tmp_path):
    calls, result = _calls(tmp_path, "def down(n):\n    return n and down(n - 1)\n\n\ndown(49)\n")
    assert calls["down"] == 50
    assert result.call_count >= 50


def test_plain_function_next_to_a_recursive_one(tmp_path):
    source = "def leaf():\n    pass\n\n\ndef down(n):\n    leaf()\n    return n and down(n - 1)\n\n\ndown(4)\n"
    calls, _ = _calls(tmp_path, source)
    assert (calls["leaf"], calls["down"]) == (5, 5)
