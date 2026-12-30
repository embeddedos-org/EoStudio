"""a request to a debug adapter that has exited does not wait for its timeout."""

import sys
import threading

from eostudio.core.ide.debugger import _DAPTransport


def _start(code):
    transport = _DAPTransport()
    transport.start_process([sys.executable, "-c", code])
    return transport


def test_adapter_exits_at_once():
    transport = _start("raise SystemExit(1)")
    transport._reader_thread.join(10)
    response = transport.send_request("initialize", timeout=1)
    transport.shutdown()
    assert (response.success, response.message) == (False, "No response")


def test_adapter_exits_while_a_request_waits():
    transport = _start("import sys; sys.stdin.buffer.readline()")
    done = []
    thread = threading.Thread(target=lambda: done.append(transport.send_request("initialize", timeout=3)))
    thread.start()
    thread.join(10)
    transport.shutdown()
    assert [r.message for r in done] == ["No response"]
