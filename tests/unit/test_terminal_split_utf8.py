"""terminal output is decoded correctly when a character spans two reads."""

import io
import os
import sys
import types

import pytest

from eostudio.core.ide import terminal
from eostudio.core.ide.terminal import TerminalSession

_TEXT = "x" + "\u00e9\u4e2d" * 2000


class _Session(TerminalSession):
    """Reads prepared shell output instead of starting a shell."""

    def _start(self):
        self._alive = True


@pytest.fixture()
def session(tmp_path, monkeypatch):
    monkeypatch.setattr(terminal, "_HISTORY_FILE", tmp_path / "history.json")
    return _Session(shell="sh")


@pytest.mark.skipif(sys.platform == "win32", reason="needs a PTY")
def test_pty_reader(session):
    session._master_fd, end = os.pipe()
    os.write(end, _TEXT.encode("utf-8"))
    os.close(end)
    session._read_unix()
    assert session.get_output() == _TEXT


def test_pipe_reader(session):
    stdout = io.BytesIO(_TEXT.encode("utf-8"))  # has no peek(): one byte per read
    session._process = types.SimpleNamespace(stdout=stdout)
    session._reap = lambda: None
    session._read_windows()
    session._process = None
    assert session.get_output() == _TEXT
