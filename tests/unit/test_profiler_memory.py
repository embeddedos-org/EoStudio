"""Profiler.profile_memory_python() runs the script and reports its memory.

The tracemalloc wrapper is passed to ``python -c``. It used to be one line
joined with ``;``, which is a SyntaxError as soon as the ``for`` loop follows
a ``;``, so the child process failed and every result was empty.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from eostudio.core.devtools import profiler as profiler_mod
from eostudio.core.devtools.profiler import Profiler, ProfileType

# About 4 MB held at once, well above the interpreter's own start-up use.
ALLOCATE = "data = [bytearray(1024) for _ in range(4000)]\n"


@pytest.fixture
def runs(monkeypatch: pytest.MonkeyPatch) -> list[subprocess.CompletedProcess[str]]:
    """Run ``python`` as this interpreter (not every OS has a ``python`` on PATH)."""
    done: list[subprocess.CompletedProcess[str]] = []
    real_run = subprocess.run

    def run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        if cmd and cmd[0] == "python":
            cmd = [sys.executable, *cmd[1:]]
        proc = real_run(cmd, **kwargs)
        done.append(proc)
        return proc

    monkeypatch.setattr(profiler_mod.subprocess, "run", run)
    return done


def _profile(tmp_path: Path, source: str) -> Any:
    script = tmp_path / "work.py"
    script.write_text(source, encoding="utf-8")
    return Profiler(str(tmp_path)).profile_memory_python(script.name)


def test_wrapper_runs_without_error(tmp_path: Path, runs: list[Any]) -> None:
    _profile(tmp_path, "x = 1\n")
    assert len(runs) == 1
    assert runs[0].returncode == 0, runs[0].stderr


def test_peak_and_samples_reported(tmp_path: Path, runs: list[Any]) -> None:
    result = _profile(tmp_path, ALLOCATE)
    assert result.type is ProfileType.MEMORY
    assert result.peak_memory_mb > 2.0
    assert result.samples
    assert all(s.function == "<memory>" for s in result.samples)


def test_main_guarded_script_is_profiled(tmp_path: Path, runs: list[Any]) -> None:
    body = "".join("    " + line + "\n" for line in ALLOCATE.splitlines())
    result = _profile(tmp_path, 'if __name__ == "__main__":\n' + body)
    assert result.peak_memory_mb > 2.0


def test_result_kept_in_history(tmp_path: Path, runs: list[Any]) -> None:
    prof = Profiler(str(tmp_path))
    (tmp_path / "work.py").write_text(ALLOCATE, encoding="utf-8")
    result = prof.profile_memory_python("work.py")
    assert prof._history[-1] is result
