"""LanguageServer answers requests that the language server sends.

The scripted server sends a request before it answers a hover, and reuses
the id of that hover. It returns the client's reply as the hover text.
"""

import json
import sys

import pytest

from eostudio.core.ide.language_server import LanguageServer, LSPConfig

_SERVER = """
import json, sys

def read():
    length = int(sys.stdin.buffer.readline().split(b":")[1])
    sys.stdin.buffer.readline()
    return json.loads(sys.stdin.buffer.read(length))

def write(msg):
    body = json.dumps(dict(msg, jsonrpc="2.0")).encode()
    sys.stdout.buffer.write(b"Content-Length: %d\\r\\n\\r\\n" % len(body) + body)
    sys.stdout.buffer.flush()

while True:
    msg = read()
    if msg.get("method") == "exit":
        break
    if msg.get("method") == "textDocument/hover":
        method, params = json.loads(sys.argv[1])
        write({"id": msg["id"], "method": method, "params": params})
        reply = read()
        reply.pop("jsonrpc")
        write({"id": msg["id"], "result": {"contents": json.dumps(reply)}})
    elif "id" in msg:
        write({"id": msg["id"], "result": {}})
"""


@pytest.mark.parametrize(
    ("method", "params", "expected"),
    [
        (
            "workspace/configuration",
            {"items": [{"section": "python.analysis"}, {"section": "python.missing"}, {}]},
            {"result": [{"mode": "strict"}, None, {"python": {"analysis": {"mode": "strict"}}}]},
        ),
        ("window/workDoneProgress/create", {"token": 1}, {"result": None}),
        ("custom/unknown", {}, {"error": {"code": -32601, "message": "Method not found: custom/unknown"}}),
    ],
)
def test_server_request_is_answered(method, params, expected):
    config = LSPConfig(
        "python",
        [sys.executable, "-c", _SERVER, json.dumps([method, params])],
        settings={"python": {"analysis": {"mode": "strict"}}},
    )
    server = LanguageServer("python", config=config)
    server.start()
    try:
        hover = server.hover("file:///a.py", 0, 0)
        assert hover, "the server's request was taken for the hover response"
        reply = json.loads(hover["contents"])
        reply.pop("id")
        assert reply == expected
    finally:
        server._process.kill()
        server._process.wait()
