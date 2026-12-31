"""SecretsManager finds secrets saved before keyring was available."""

import os
import sys
import types

import pytest

from eostudio.core.ide.config_manager import SecretsManager


@pytest.fixture()
def keychain(tmp_path, monkeypatch):
    """Save a secret without keyring, then make a fake keyring available."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setattr(os, "getlogin", lambda: "ann", raising=False)  # fails without a terminal
    monkeypatch.setitem(sys.modules, "keyring", None)
    SecretsManager().set_secret("token", "old")

    entries = {}
    module = types.ModuleType("keyring")
    module.get_password = lambda service, key: entries.get(key)
    module.set_password = lambda service, key, value: entries.update({key: value})
    module.delete_password = lambda service, key: entries.pop(key)
    monkeypatch.setitem(sys.modules, "keyring", module)
    return entries


def test_secret_from_the_fallback_file_is_found(keychain):
    assert SecretsManager().get_secret("token") == "old"
    assert SecretsManager().get_secret("other") is None


def test_storing_again_moves_the_secret_to_the_keychain(keychain):
    secrets = SecretsManager()
    secrets.set_secret("token", "new")
    assert keychain == {"token": "new"}
    assert secrets.get_secret("token") == "new"
    assert secrets.list_secrets() == []


def test_a_deleted_secret_does_not_come_back(keychain):
    secrets = SecretsManager()
    keychain["token"] = "new"  # stored in the keychain, old copy still in the file
    secrets.delete_secret("token")
    assert secrets.get_secret("token") is None
