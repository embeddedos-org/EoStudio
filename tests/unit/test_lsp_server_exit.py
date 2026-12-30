"""a request to a language server that has exited does not wait for its timeout."""

import sys

import pytest

from eostudio.core.ide.language_server import LanguageServer, LSPConfig


def _server(code):
    return LanguageServer(config=LSPConfig("python", [sys.executable, "-c", code]))


def test_server_exits_while_a_request_waits(monkeypatch):
    monkeypatch.setattr(LanguageServer._send_request, "__defaults__", (None, 3.0))
    server = _server("import sys; sys.stdin.buffer.readline()")
    with pytest.raises((RuntimeError, OSError)):
        server.start()
    server._process.wait(5)
    server._reader_thread.join(5)
    with pytest.raises(RuntimeError, match="has exited"):
        server.hover("file:///a.py", 0, 0)
