"""a failed upload or download makes CloudSync.sync() return False."""

import types

import pytest

from eostudio.core.ide import cloud
from eostudio.core.ide.cloud import CloudSync


@pytest.fixture()
def make_sync(tmp_path, monkeypatch):
    monkeypatch.setattr(cloud, "_EOSTUDIO_DIR", tmp_path)
    monkeypatch.setattr(cloud, "_SETTINGS_CACHE_FILE", tmp_path / "settings_cache.json")

    def make(put_status, get_status):
        def get(url, **kwargs):
            status = 200 if url.endswith("/health") else get_status
            return types.SimpleNamespace(status_code=status, json=lambda: {"theme": "light"})

        sync = CloudSync("https://sync.example.com")
        sync._client = types.SimpleNamespace(
            get=get, put=lambda url, **kwargs: types.SimpleNamespace(status_code=put_status)
        )
        sync.sync_settings({"theme": "dark"})
        assert sync.connect()
        return sync

    return make


@pytest.mark.parametrize(("put_status", "get_status"), [(401, 401), (401, 200), (200, 500)])
def test_failure(make_sync, put_status, get_status):
    sync = make_sync(put_status, get_status)
    assert sync.sync() is False
    assert CloudSync._read_settings_cache() == {"theme": "dark"}


def test_success(make_sync):
    sync = make_sync(200, 200)
    assert sync.sync() is True
    assert sync.fetch_settings() == {"theme": "light"}


def test_fetch_still_falls_back_to_the_cache(make_sync):
    assert make_sync(200, 500).fetch_settings() == {"theme": "dark"}
