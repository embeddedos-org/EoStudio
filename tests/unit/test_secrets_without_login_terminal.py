"""Secrets can be saved in a process without a login terminal."""

import os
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


def _no_terminal():
    raise OSError(6, "No such device or address")


def test_round_trip_without_login_terminal(storage, monkeypatch):
    save, load = storage
    monkeypatch.setattr(os, "getlogin", _no_terminal, raising=False)
    save("token", "abc")
    assert load("token") == "abc"
