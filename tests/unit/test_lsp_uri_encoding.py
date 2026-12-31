"""LanguageServer converts between paths and percent-encoded file URIs."""

import os

import pytest

from eostudio.core.ide.language_server import LanguageServer


@pytest.mark.parametrize("name", ["plain.py", "my file.py", "a#b.py", "100%.py", "what?.py", "caf\u00e9.py"])
def test_path_round_trips_through_the_uri(tmp_path, name):
    path = os.path.join(str(tmp_path), "my project", name)
    uri = LanguageServer._path_to_uri(path)
    assert uri.startswith("file:///")
    assert uri.isascii()
    assert not set(" #?") & set(uri)
    assert LanguageServer.uri_to_path(uri) == path


def test_uri_from_a_server_is_decoded():
    path = LanguageServer.uri_to_path("file:///work/my%20project/a.c")
    assert path.replace("\\", "/").endswith("work/my project/a.c")
