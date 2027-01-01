"""the profiler is stopped when the profiled script raises."""

import cProfile
import sys

from eostudio.core.ide.code_intelligence import CodeIntelligence


def test_profiler_is_stopped_after_an_error(tmp_path, monkeypatch):
    created = []

    class Recorder(cProfile.Profile):
        def __init__(self):
            super().__init__()
            self.active = False
            created.append(self)

        def enable(self, *args, **kwargs):
            self.active = True

        def disable(self):
            self.active = False

    monkeypatch.setattr(cProfile, "Profile", Recorder)
    path = tmp_path / "bad.py"
    path.write_text("1 / 0\n", encoding="utf-8")
    result = CodeIntelligence().profile(str(path))
    assert result.recommendations == ["Profiling failed: division by zero"]
    assert [p.active for p in created] == [False]
    assert sys.getprofile() is None
