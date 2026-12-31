"""LanguageServer.diagnostics() reports on the text it was given."""

import threading

import pytest

from eostudio.core.ide.language_server import LanguageServer


class _StubServer(LanguageServer):
    """Publishes one diagnostic per ERROR in the text it is sent."""

    def __init__(self):
        super().__init__("python")
        self.sent = []

    def _send_notification(self, method, params=None):
        self.sent.append(method)
        document = params["textDocument"]
        text = document["text"] if method == "textDocument/didOpen" else params["contentChanges"][0]["text"]
        found = [{"message": "error"}] * text.count("ERROR")
        self._handle_notification(
            {
                "method": "textDocument/publishDiagnostics",
                "params": {"uri": document["uri"], "diagnostics": found},
            }
        )


class _DelayedServer(_StubServer):
    """Publishes only when the caller polls, as a real server is slower than the client."""

    def _send_notification(self, method, params=None):
        timer = threading.Timer(0.2, super()._send_notification, [method, params])
        timer.daemon = True
        timer.start()


@pytest.mark.parametrize("uri", [None, "file:///a.py"])
def test_fixed_source_has_no_diagnostics(uri):
    server = _DelayedServer()
    assert len(server.diagnostics("ERROR ERROR", uri)) == 2
    assert len(server.diagnostics("ERROR", uri)) == 1
    assert server.diagnostics("fine", uri) == []


@pytest.mark.parametrize("uri", [None, "file:///a.py"])
def test_document_is_opened_once_and_then_changed(uri):
    server = _StubServer()
    server.diagnostics("a", uri)
    server.diagnostics("b", uri)
    assert server.sent == ["textDocument/didOpen", "textDocument/didChange"]
