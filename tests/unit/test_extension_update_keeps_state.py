"""ExtensionManager.update() keeps the user's choices."""

import pytest

from eostudio.core.ide import extensions
from eostudio.core.ide.extensions import ExtensionManager, ExtensionManifest


class _Registry:
    version = "1.0.0"

    def get_manifest(self, name, version=None):
        return ExtensionManifest(id=name, name=name, version=self.version)

    def get_latest_version(self, name):
        return self.version

    def download(self, name, version, dest_dir):
        return False


@pytest.fixture()
def manager(tmp_path, monkeypatch):
    monkeypatch.setattr(extensions, "_EOSTUDIO_DIR", tmp_path)
    monkeypatch.setattr(extensions, "_EXTENSIONS_DIR", tmp_path / "extensions")
    result = ExtensionManager()
    result._registry = _Registry()
    result.install("linter")
    result.get_extension("linter").config["level"] = "strict"
    return result


def test_update_keeps_a_disabled_extension_disabled(manager):
    manager.disable("linter")
    manager._registry.version = "1.1.0"
    assert manager.update() == ["linter"]

    for current in (manager, ExtensionManager()):  # in memory and as saved
        extension = current.get_extension("linter")
        assert extension.manifest.version == "1.1.0"
        assert extension.state == "disabled"
        assert extension.config == {"level": "strict"}


def test_update_of_an_active_extension_needs_a_new_activation(manager):
    manager.activate("linter")
    manager._registry.version = "1.1.0"
    manager.update("linter")
    extension = manager.get_extension("linter")
    assert extension.state == "installed"
    assert extension.config == {"level": "strict"}
