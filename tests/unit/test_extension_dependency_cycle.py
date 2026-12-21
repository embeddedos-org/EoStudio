"""ExtensionManager.install() copes with circular dependencies."""

import pytest

from eostudio.core.ide import extensions
from eostudio.core.ide.extensions import ExtensionManager, ExtensionManifest


class _Registry:
    def __init__(self, dependencies):
        self._dependencies = dependencies

    def get_manifest(self, name, version=None):
        return ExtensionManifest(id=name, name=name, version="1.0.0", dependencies=self._dependencies[name])

    def download(self, name, version, dest_dir):
        return False


def _install(tmp_path, monkeypatch, dependencies):
    monkeypatch.setattr(extensions, "_EOSTUDIO_DIR", tmp_path)
    monkeypatch.setattr(extensions, "_EXTENSIONS_DIR", tmp_path / "extensions")
    manager = ExtensionManager()
    manager._registry = _Registry(dependencies)
    assert manager.install("a") is True
    return manager.list_installed()


@pytest.mark.parametrize(
    "dependencies",
    [
        {"a": ["b"], "b": ["a"]},
        {"a": ["b"], "b": ["c"], "c": ["a"]},
        {"a": ["a"]},
    ],
)
def test_cycle(tmp_path, monkeypatch, dependencies):
    assert sorted(_install(tmp_path, monkeypatch, dependencies)) == sorted(dependencies)


def test_dependencies_are_installed_first(tmp_path, monkeypatch):
    assert _install(tmp_path, monkeypatch, {"a": ["b"], "b": ["c"], "c": []}) == ["c", "b", "a"]
