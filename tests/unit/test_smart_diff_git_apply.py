"""git accepts the diffs that SmartDiff.render_unified() writes."""

import shutil
import subprocess

import pytest

from eostudio.core.ide.smart_diff import SmartDiff

OLD = "a = 1\nb = 2\nc = 3\n"
NEW = "a = 0\nb = 2\nc = 3\nd = 4\n"


def _render():
    diff = SmartDiff()
    return diff.render_unified(diff.compare_text(OLD, NEW, file_a="f.py", file_b="f.py"))


def test_first_hunk_follows_the_file_header():
    assert _render().split("\n")[:3] == ["--- f.py", "+++ f.py", "@@ -1,1 +1,1 @@"]


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")
def test_git_applies_the_diff(tmp_path):
    (tmp_path / "f.py").write_bytes(OLD.encode())
    # Git for Windows turns core.autocrlf on, which would write CRLF line ends.
    command = ["git", "-c", "core.autocrlf=false", "apply", "-p0", "--unidiff-zero"]
    result = subprocess.run(command, input=(_render() + "\n").encode(), cwd=tmp_path, capture_output=True)
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "f.py").read_bytes() == NEW.encode()
