"""a language server or debug adapter that writes a long log keeps answering."""

import sys
import threading

from eostudio.core.ide.debugger import _DAPTransport
from eostudio.core.ide.language_server import LanguageServer, LSPConfig

_SERVER = r"""
import json, sys

def read():
    length = 0
    while True:
        line = sys.stdin.buffer.readline().strip()
        if not line:
            return json.loads(sys.stdin.buffer.read(length)) if length else sys.exit()
        length = int(line.split(b":")[1])

while True:
    msg = read()
    sys.stderr.write("log line\n" * 40000)  # 360 kB, more than a pipe holds
    sys.stderr.flush()
    if "id" in msg:
        body = json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": {}}).encode()
        sys.stdout.buffer.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
        sys.stdout.buffer.flush()
"""


def test_language_server_with_a_long_log():
    server = LanguageServer(config=LSPConfig("python", [sys.executable, "-c", _SERVER]))
    thread = threading.Thread(target=server.start, daemon=True)
    thread.start()
    thread.join(5)
    started = not thread.is_alive()
    server._process.kill()
    thread.join(5)
    assert started


_ADAPTER = _SERVER.replace(
    '"jsonrpc": "2.0", "id": msg["id"], "result": {}', '"type": "response", "request_seq": 1, "success": True'
)


def test_debug_adapter_with_a_long_log():
    transport = _DAPTransport()
    transport.start_process([sys.executable, "-c", _ADAPTER.replace('"id" in msg', "True")])
    response = transport.send_request("initialize", timeout=5)
    transport._process.kill()
    transport.shutdown()
    assert response.success
