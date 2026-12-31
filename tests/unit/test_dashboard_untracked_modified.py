"""The git panel counts an untracked file once."""

import re
import subprocess

from eostudio.core.ui.dashboard import TerminalDashboard


def test_untracked_file_is_not_modified(tmp_path):
    def git(*args):
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
            cwd=tmp_path,
            check=True,
            capture_output=True,
        )

    git("init", "-q")
    (tmp_path / "tracked.txt").write_text("one")
    git("add", ".")
    git("-c", "commit.gpgsign=false", "commit", "-q", "-m", "first")
    (tmp_path / "tracked.txt").write_text("changed")
    for name in ("a.txt", "b.txt"):
        (tmp_path / name).write_text("new")

    panel = TerminalDashboard(workspace=str(tmp_path))._render_git_status()
    counts = dict(re.findall(r"(Staged|Modified|Untracked):\s+(\d+)", re.sub(r"\033\[[0-9;]*m", "", panel)))
    assert counts == {"Staged": "0", "Modified": "1", "Untracked": "2"}
