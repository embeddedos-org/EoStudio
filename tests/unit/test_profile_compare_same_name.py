"""Profiler.compare() must not mix functions that share a name."""

from __future__ import annotations

from eostudio.core.devtools.profiler import Profiler, ProfileResult, ProfileSample, ProfileType


def _result(*samples: tuple[str, str, float]) -> ProfileResult:
    return ProfileResult(ProfileType.CPU, [ProfileSample(name, file, 1, ms, 1, ms) for file, name, ms in samples])


def test_same_name_in_two_files():
    before = _result(("users.py", "load", 50.0), ("orders.py", "load", 20.0), ("old.py", "load", 1.0))
    after = _result(("orders.py", "load", 5.0), ("users.py", "load", 500.0), ("new.py", "load", 2.0))

    diff = Profiler(".").compare(before, after)

    assert diff["slower"] == [
        {"function": "load", "file": "users.py", "before_ms": 50.0, "after_ms": 500.0, "diff_ms": 450.0}
    ]
    assert diff["faster"] == [
        {"function": "load", "file": "orders.py", "before_ms": 20.0, "after_ms": 5.0, "diff_ms": -15.0}
    ]
    assert diff["new"] == [{"function": "load", "file": "new.py", "time_ms": 2.0}]
    assert diff["removed"] == [{"function": "load", "file": "old.py", "time_ms": 1.0}]


def test_same_name_twice_in_one_file():
    before = _result(("app.py", "__init__", 10.0), ("app.py", "__init__", 1.0))
    after = _result(("app.py", "__init__", 90.0), ("app.py", "__init__", 1.0))

    [entry] = Profiler(".").compare(before, after)["slower"]
    assert (entry["before_ms"], entry["after_ms"]) == (11.0, 91.0)
