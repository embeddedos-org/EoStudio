"""ChangelogParser must sort a pre-release tag before the release it leads to."""

from __future__ import annotations

import pytest

from eostudio.core.video.release_video import ChangelogParser


def _sorted(monkeypatch: pytest.MonkeyPatch, tags: list[str]) -> list[str]:
    parser = ChangelogParser()
    monkeypatch.setattr(parser, "_run_git", lambda *args: "\n".join(tags))
    return parser.get_version_tags()


def test_pre_releases_come_before_the_release(monkeypatch: pytest.MonkeyPatch) -> None:
    expected = ["v0.9.0", "v1.0.0-beta.2", "v1.0.0-rc.1", "v1.0.0-rc.10", "v1.0.0", "v1.0.1"]

    assert _sorted(monkeypatch, sorted(expected, reverse=True)) == expected


def test_suffix_without_a_dash_is_a_pre_release(monkeypatch: pytest.MonkeyPatch) -> None:
    assert _sorted(monkeypatch, ["v2.0.0", "v2.0.0rc1", "v1.9.0"]) == ["v1.9.0", "v2.0.0rc1", "v2.0.0"]


def test_plain_versions_sort_numerically(monkeypatch: pytest.MonkeyPatch) -> None:
    assert _sorted(monkeypatch, ["v10.0.0", "v2.9.9", "v2.10.0"]) == ["v2.9.9", "v2.10.0", "v10.0.0"]


def test_latest_release_ends_at_the_release(monkeypatch: pytest.MonkeyPatch) -> None:
    parser = ChangelogParser()
    monkeypatch.setattr(parser, "_run_git", lambda *args: "v1.0.0\nv1.0.0-rc.1\nv0.9.0")
    monkeypatch.setattr(parser, "parse_between_tags", lambda start, end: (start, end))

    assert parser.parse_latest_release() == ("v1.0.0-rc.1", "v1.0.0")
