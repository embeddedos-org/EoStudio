"""The dashboard service in docker-compose.yml has to run a command that exists and serve its port."""

import json
import re
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _service_command():
    text = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    return json.loads(re.search(r"^  eostudio:.*?^    command: (\[.*?\])$", text, re.M | re.S)[1])


def test_the_dashboard_service_answers_on_its_port():
    argv = _service_command()
    assert argv[0] == "python3"
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    argv = [sys.executable] + [arg.replace("7777", str(port)) for arg in argv[1:]]

    process = subprocess.Popen(argv, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    try:
        page = None
        deadline = time.monotonic() + 30
        while page is None and time.monotonic() < deadline:
            assert process.poll() is None, process.stderr.read()
            try:
                page = urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=10).read().decode("utf-8")
            except OSError:
                time.sleep(0.1)
        assert page is not None and "EoStudio Dashboard" in page
    finally:
        process.kill()
        process.communicate()


def test_dashboard_port_is_published_on_this_machine_only():
    compose = (Path(__file__).resolve().parents[2] / "docker-compose.yml").read_text(encoding="utf-8")

    assert '- "127.0.0.1:7777:7777"' in compose
