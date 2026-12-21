"""TerminalSession.kill() returns while the shell is idle.

On macOS close() on a PTY blocks for as long as another thread is in read()
on it, which left kill() hanging. The session runs in its own process so a
hang fails the test instead of stopping the test run.
"""

import os
import subprocess
import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="needs a PTY")

_SCRIPT = """
import faulthandler, os, time
from eostudio.core.ide.terminal import TerminalEmulator

faulthandler.dump_traceback_later(15, exit=True)
term = TerminalEmulator(shell="/bin/sh")
session = term.session
time.sleep(0.5)
term.shutdown()
print(session.alive, session.exit_status is not None, flush=True)
os._exit(0)
"""


def test_shutdown_returns_with_an_idle_shell(tmp_path):
    env = {**os.environ, "HOME": str(tmp_path), "PYTHONPATH": os.getcwd()}
    result = subprocess.run(
        [sys.executable, "-c", _SCRIPT],
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.stdout.split() == ["False", "True"], result.stderr
