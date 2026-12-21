"""SecurityScanner must look at .env files."""

from __future__ import annotations

from pathlib import Path

from eostudio.core.devtools.security import SecurityScanner

# Built at run time so that this file holds no key-like literal.
LINE = "AWS_ACCESS_KEY_ID=AKIA" + "A" * 16 + "\n"


def test_secrets_in_dotenv_files_are_found(tmp_path: Path) -> None:
    names = [".env", ".env.production", "prod.env"]
    for name in names:
        (tmp_path / name).write_text(LINE)
    result = SecurityScanner(str(tmp_path)).scan_secrets()
    assert sorted(v.file for v in result.vulnerabilities) == sorted(names)
    assert result.scanned_files == 3


def test_unrelated_files_are_still_skipped(tmp_path: Path) -> None:
    for name in (".envrc", "env", "notes.txt", ".environment"):
        (tmp_path / name).write_text(LINE)
    assert SecurityScanner(str(tmp_path)).scan_secrets().scanned_files == 0
