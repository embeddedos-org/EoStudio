"""TerminalSession.execute() returns the command's output, not its echo.

Each case runs in its own process, which leaves with os._exit() so that
the test does not depend on how a session is torn down.
"""

import os
import subprocess
import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="needs a PTY")

_SHELLS = [shell for shell in ("/bin/sh", "/bin/bash") if os.path.exists(shell)]

_SCRIPT = """
import os, sys, time
from eostudio.core.ide.terminal import TerminalSession

session = TerminalSession(shell=sys.argv[1])
time.sleep(0.5)
print(repr([session.execute(command, timeout=10).split() for command in sys.argv[2:]]), flush=True)
os._exit(0)
"""


@pytest.mark.parametrize("shell", _SHELLS)
def test_execute_returns_the_output(shell, tmp_path):
    long_word = "x" * 200  # wider than the 80-column terminal
    commands = ["echo hello", "printf 'a\\nb\\n'", "false", f"echo {long_word}"]
    env = {**os.environ, "HOME": str(tmp_path), "PYTHONPATH": os.getcwd()}
    result = subprocess.run(
        [sys.executable, "-c", _SCRIPT, shell, *commands],
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.stdout.strip() == repr([["hello"], ["a", "b"], [], [long_word]]), result.stderr
