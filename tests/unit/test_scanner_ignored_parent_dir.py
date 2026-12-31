"""SecurityScanner ignores build output inside the workspace, not the workspace's parents."""

from __future__ import annotations

from eostudio.core.security.hardening import SecurityScanner


def test_only_directories_inside_the_workspace_are_ignored(tmp_path):
    app = tmp_path / "build" / "app"
    (app / "dist").mkdir(parents=True)
    (app / "main.py").write_text("eval(user_input)\n", encoding="utf-8")
    (app / "dist" / "bundle.py").write_text("eval(user_input)\n", encoding="utf-8")

    report = SecurityScanner().scan(str(app))

    assert report.scanned_files == 1
    assert [v.file for v in report.vulnerabilities] == [str(app / "main.py")]
