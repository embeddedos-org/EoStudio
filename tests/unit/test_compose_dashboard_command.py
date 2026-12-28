"""``EoStudio dashboard``, and the service in docker-compose.yml that runs it."""

import json
import re
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from click.testing import CliRunner

from eostudio.cli.main import cli
from eostudio.core.ui import dashboard

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")


def _service_command():
    return json.loads(re.search(r"^  eostudio:.*?^    command: (\[.*?\])$", COMPOSE, re.M | re.S)[1])


def _free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def test_the_dashboard_service_answers_on_its_port(tmp_path):
    port = _free_port()
    replace = {"python3": sys.executable, "/workspace": str(tmp_path), "7777": str(port)}
    argv = [replace.get(arg, arg) for arg in _service_command()]

    with open(tmp_path / "log", "w+", encoding="utf-8") as log:
        process = subprocess.Popen(argv, cwd=ROOT, stdout=log, stderr=log)
        try:
            page = None
            deadline = time.monotonic() + 60
            while page is None and time.monotonic() < deadline:
                log.seek(0)
                assert process.poll() is None, log.read()
                try:
                    page = urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=10).read().decode("utf-8")
                except OSError:
                    time.sleep(0.1)
            assert page is not None and "EoStudio Dashboard" in page
            assert process.poll() is None, "the command must keep running"
        finally:
            process.kill()
            process.wait()


def test_the_web_dashboard_does_not_wait_for_a_name_lookup(monkeypatch):
    """On the macOS CI machines the lookup of the machine's own name took longer than 30 s."""

    def lookup(name=""):
        raise AssertionError("the machine's name was looked up")

    monkeypatch.setattr(socket, "getfqdn", lookup)
    server = dashboard.WebDashboard(str(ROOT), port=_free_port()).start(open_browser=False)
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/api/health", timeout=10) as answer:
            assert answer.status == 200
    finally:
        server.shutdown()
        server.server_close()


def test_dashboard_port_is_published_on_this_machine_only():
    assert '- "127.0.0.1:7777:7777"' in COMPOSE


def test_the_command_listens_on_this_machine_only_by_default(monkeypatch):
    started = {}

    class Fake:
        def __init__(self, workspace, port, host):
            started.update(workspace=workspace, port=port, host=host)

        def start(self, open_browser):
            started["browser"] = open_browser
            raise OSError("in use")

    monkeypatch.setattr(dashboard, "WebDashboard", Fake)
    result = CliRunner().invoke(cli, ["dashboard", "--web"])
    assert started == {"workspace": ".", "port": 7777, "host": "127.0.0.1", "browser": True}
    assert result.exit_code == 1
    assert "cannot listen on 127.0.0.1:7777: in use" in result.output


def test_without_web_the_dashboard_is_printed(tmp_path):
    result = CliRunner().invoke(cli, ["dashboard", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert tmp_path.name[:10] in result.output


def test_a_missing_folder_is_refused(tmp_path):
    assert CliRunner().invoke(cli, ["dashboard", str(tmp_path / "none")]).exit_code == 2
