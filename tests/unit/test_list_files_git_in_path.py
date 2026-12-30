"""The list_files tool leaves out the .git folder and nothing else."""

from __future__ import annotations

from eostudio.core.ai.orchestrator import AIOrchestrator


def _list(workspace):
    found = AIOrchestrator(str(workspace), router=object())._tools.execute("list_files", {})
    return sorted(name.replace("\\", "/") for name in found)


def test_only_the_git_folder_is_hidden(tmp_path):
    workspace = tmp_path / "me.github.io"
    for name in ("index.html", ".gitignore", ".github/workflows/ci.yml", ".git/config", "sub/.git/HEAD"):
        path = workspace / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x", encoding="utf-8")
    assert _list(workspace) == [".github/workflows/ci.yml", ".gitignore", "index.html"]
