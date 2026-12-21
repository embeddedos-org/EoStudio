"""SecurityScanner.scan() reads .env files."""

from __future__ import annotations

from eostudio.core.security.hardening import SecurityScanner


def test_dotenv_file_is_scanned(tmp_path):
    fake_key = "AKIA" + "A" * 16
    (tmp_path / ".env").write_text(f"AWS_ACCESS_KEY_ID={fake_key}\n", encoding="utf-8")
    (tmp_path / "notes.txt").write_text(f"{fake_key}\n", encoding="utf-8")

    report = SecurityScanner().scan(str(tmp_path))

    assert report.scanned_files == 1
    assert [(v.title, v.line) for v in report.vulnerabilities] == [("AWS Access Key", 1)]
