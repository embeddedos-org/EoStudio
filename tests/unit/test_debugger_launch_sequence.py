"""Debugger configures a session before it waits for the launch response.

debugpy answers launch/attach only after configurationDone. The scripted
adapter below does the same, and rejects the request if configurationDone
does not come within two seconds.
"""

import json
import socket
import sys
import threading

import pytest

from eostudio.core.ide import debugger as debugger_module
from eostudio.core.ide.debugger import DebugConfig, Debugger

_ADAPTER = """
import json, sys, threading

def serve(rfile, wfile, log, reject=False):
    lock = threading.Lock()
    waiting = []

    def send(msg):
        body = json.dumps(dict(msg, seq=0)).encode()
        with lock:
            wfile.write(b"Content-Length: %d\\r\\n\\r\\n" % len(body) + body)
            wfile.flush()

    def reply(req, success=True, body=None):
        send({"type": "response", "request_seq": req["seq"], "command": req["command"],
              "success": success, "body": body or {}})

    def answer_start(success):
        with lock:
            req = waiting.pop() if waiting else None
        if req:
            reply(req, success)

    while True:
        header = rfile.readline()
        if not header:
            return
        rfile.readline()
        req = json.loads(rfile.read(int(header.split(b":")[1])))
        log(req["command"])
        if req["command"] in ("launch", "attach"):
            if reject:
                reply(req, False)
                continue
            waiting.append(req)
            send({"type": "event", "event": "initialized"})
            timer = threading.Timer(2, answer_start, [False])
            timer.daemon = True
            timer.start()
        elif req["command"] == "setBreakpoints":
            reply(req, body={"breakpoints": [{"verified": True} for _ in req["arguments"]["breakpoints"]]})
        elif req["command"] == "configurationDone":
            reply(req)
            answer_start(True)
        else:
            reply(req)
            if req["command"] == "disconnect":
                return
"""

_MAIN = """
def log(command):
    with open(sys.argv[1], "a") as f:
        f.write(command + "\\n")

serve(sys.stdin.buffer, sys.stdout.buffer, log, sys.argv[2] == "reject")
"""


def _launch(tmp_path, monkeypatch, mode):
    script = tmp_path / "adapter.py"
    script.write_text(_ADAPTER + _MAIN, encoding="utf-8")
    log = tmp_path / "log.txt"
    command = [sys.executable, str(script), str(log), mode]
    monkeypatch.setattr(debugger_module, "_build_adapter_command", lambda config: (command, None))
    debugger = Debugger()
    debugger.set_breakpoint("prog.py", 2)
    ok = debugger.launch(DebugConfig(program="prog.py"))
    return debugger, ok, log.read_text(encoding="utf-8").split()


def test_launch_configures_before_the_launch_response(tmp_path, monkeypatch):
    debugger, ok, commands = _launch(tmp_path, monkeypatch, "accept")
    try:
        assert ok is True
        assert debugger.is_running()
        assert commands == ["initialize", "launch", "setBreakpoints", "configurationDone"]
        assert debugger.get_breakpoints()[0].verified
    finally:
        debugger.stop()


def test_rejected_launch_returns_false(tmp_path, monkeypatch):
    debugger, ok, commands = _launch(tmp_path, monkeypatch, "reject")
    assert ok is False
    assert not debugger.is_running()
    assert "configurationDone" not in commands


def test_attach_configures_before_the_attach_response():
    namespace = {}
    exec(_ADAPTER, namespace)
    commands = []
    server = socket.create_server(("127.0.0.1", 0))

    def run():
        conn, _ = server.accept()
        with conn:
            namespace["serve"](conn.makefile("rb"), conn.makefile("wb"), commands.append)

    threading.Thread(target=run, daemon=True).start()
    debugger = Debugger()
    try:
        assert debugger.attach("127.0.0.1", server.getsockname()[1]) is True
        assert commands == ["initialize", "attach", "configurationDone"]
    finally:
        debugger.stop()
        server.close()
