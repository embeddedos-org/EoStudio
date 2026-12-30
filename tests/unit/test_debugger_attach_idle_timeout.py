"""the connect timeout does not stay on the socket of an attached debugger."""

import json
import socket
import threading

from eostudio.core.ide.debugger import _DAPTransport


def test_reads_do_not_time_out():
    with socket.create_server(("127.0.0.1", 0)) as server:
        transport = _DAPTransport()
        stopped = threading.Event()
        transport.on_event("stopped", lambda msg: stopped.set())
        transport.connect_socket("127.0.0.1", server.getsockname()[1])
        conn, _ = server.accept()
        with conn:
            assert transport._socket.gettimeout() is None
            body = json.dumps({"seq": 1, "type": "event", "event": "stopped"}).encode()
            conn.sendall(b"Content-Length: %d\r\n\r\n" % len(body) + body)
            assert stopped.wait(5)
            conn.shutdown(socket.SHUT_RDWR)
        transport._reader_thread.join(5)
        transport.shutdown()
