"""Only a ``type!:`` header marks a commit as breaking, not any "!" in its subject."""

from __future__ import annotations

import pytest

from eostudio.core.video.release_video import ChangelogParser, ReleaseChangelog


def _parse(monkeypatch: pytest.MonkeyPatch, subject: str) -> ReleaseChangelog:
    log = f"abc123\n{subject}\n\nAda\n2026-01-01T00:00:00+00:00\n---END---"
    parser = ChangelogParser()
    monkeypatch.setattr(parser, "_run_git", lambda *args: log if args[0] == "log" else "")
    return parser.parse_between_tags("v1.0.0", "v1.1.0")


@pytest.mark.parametrize(
    "subject",
    ["Support the != operator in queries", "Hello world!", "Say hi! in the banner: part 2", "fix: handle a != b"],
)
def test_exclamation_mark_in_text_is_not_breaking(monkeypatch: pytest.MonkeyPatch, subject: str) -> None:
    assert _parse(monkeypatch, subject).breaking_changes == []


@pytest.mark.parametrize("subject", ["feat!: drop v1", "fix(api)!: rename field", "revert!: undo it"])
def test_bang_before_the_colon_is_breaking(monkeypatch: pytest.MonkeyPatch, subject: str) -> None:
    assert len(_parse(monkeypatch, subject).breaking_changes) == 1
