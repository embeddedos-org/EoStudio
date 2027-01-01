"""Saving a secret keeps a secrets file that cannot be decoded."""

import os
import platform
import sys

import pytest

from eostudio.core.ide import cloud
from eostudio.core.ide.config_manager import SecretsManager


@pytest.fixture(params=["cloud", "config_manager"])
def storage(request, tmp_path, monkeypatch):
    """(set, get) of both file-based stores, without keyring."""
    monkeypatch.setitem(sys.modules, "keyring", None)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    if request.param == "config_manager":
        manager = SecretsManager()
        return manager.set_secret, manager.get_secret
    monkeypatch.setattr(cloud, "_EOSTUDIO_DIR", tmp_path)
    monkeypatch.setattr(cloud, "_SECURE_STORAGE_FILE", tmp_path / "credentials.enc.json")
    secure = cloud.SecureStorage()
    return secure.store, secure.retrieve


def test_undecodable_file_is_kept(storage, tmp_path, monkeypatch):
    save, load = storage
    monkeypatch.setattr(platform, "node", lambda: "host-1")
    monkeypatch.setattr(os, "getlogin", lambda: "ann", raising=False)
    save("github", "a-long-enough-token")
    (file,) = [p for p in tmp_path.rglob("*.json")]
    before = file.read_bytes()

    monkeypatch.setattr(platform, "node", lambda: "host-2")
    monkeypatch.setattr(os, "getlogin", lambda: "bob")
    save("npm", "token")
    save("pypi", "token")
    assert load("npm") == load("pypi") == "token"
    (backup,) = tmp_path.rglob("*.bak")
    assert backup.read_bytes() == before


def test_readable_file_is_not_backed_up(storage, tmp_path, monkeypatch):
    save, load = storage
    monkeypatch.setattr(os, "getlogin", lambda: "ann", raising=False)
    save("a", "1")
    save("b", "2")
    assert (load("a"), load("b")) == ("1", "2")
    assert not list(tmp_path.rglob("*.bak"))
