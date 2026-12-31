"""Both secret scanners must recognise every common private key header."""

from __future__ import annotations

import pytest

from eostudio.core.devtools.security import SecurityScanner as DevtoolsScanner
from eostudio.core.security.hardening import SecurityScanner


def _titles(tmp_path, header: str) -> tuple[list[str], list[str]]:
    (tmp_path / "deploy.yaml").write_text(f"ssh_key: |\n  -----BEGIN {header}-----\n", encoding="utf-8")
    devtools = DevtoolsScanner(str(tmp_path)).scan_secrets().vulnerabilities
    hardening = SecurityScanner().scan_file(str(tmp_path / "deploy.yaml"))
    return [v.title for v in devtools], [v.title for v in hardening]


@pytest.mark.parametrize("kind", ["", "RSA ", "EC ", "DSA ", "OPENSSH ", "ENCRYPTED "])
def test_private_key_is_reported(tmp_path, kind):
    assert _titles(tmp_path, f"{kind}PRIVATE KEY") == (["Leaked secret: Private Key"], ["Private Key"])


def test_public_key_is_not_reported(tmp_path):
    assert _titles(tmp_path, "PUBLIC KEY") == ([], [])
