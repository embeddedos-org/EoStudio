"""check_licenses() must treat old and new SPDX ids of a license alike."""

from __future__ import annotations

import json
import subprocess

import pytest

from eostudio.core.devtools.security import SecurityScanner


@pytest.mark.parametrize(
    ("license_id", "compatible"),
    [
        ("GPL-3.0-only", False),
        ("GPL-3.0", False),
        ("GPL-3.0+", False),
        ("AGPL-3.0-or-later", False),
        ("AGPL-3.0", False),
        ("MIT", True),
        ("LGPL-3.0", True),
    ],
)
def test_license_compatibility(tmp_path, monkeypatch, license_id, compatible):
    package = tmp_path / "node_modules" / "demo"
    package.mkdir(parents=True)
    (tmp_path / "package.json").write_text("{}", encoding="utf-8")
    (package / "package.json").write_text(json.dumps({"name": "demo", "license": license_id}), encoding="utf-8")
    scanner = SecurityScanner(str(tmp_path))
    no_pip = subprocess.CompletedProcess([], 1, stdout="", stderr="")
    monkeypatch.setattr(scanner, "_run_command", lambda cmd: no_pip)

    [info] = scanner.check_licenses()

    assert (info.spdx_id, info.compatible) == (license_id, compatible)
