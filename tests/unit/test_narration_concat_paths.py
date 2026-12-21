"""The ffmpeg concat list must name segments relative to the list's own directory."""

from __future__ import annotations

import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from eostudio.core.video import release_video
from eostudio.core.video.release_video import ReleaseVideoConfig, ReleaseVideoGenerator


class _Communicate:
    def __init__(self, text: str, voice: str, **kwargs: str) -> None:
        self.text = text

    async def save(self, path: str) -> None:
        Path(path).write_bytes(b"mp3")


def _fake_run(cmd: list[str], **kwargs: object) -> SimpleNamespace:
    if cmd[-1].endswith(".mp3"):
        Path(cmd[-1]).write_bytes(b"mp3")
    return SimpleNamespace(returncode=0, stdout="", stderr="")


@pytest.mark.parametrize("relative", [True, False])
def test_listed_segments_exist(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, relative: bool) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(subprocess, "run", _fake_run)
    monkeypatch.setattr(release_video, "edge_tts", SimpleNamespace(Communicate=_Communicate))
    output_dir = "release-video" if relative else str(tmp_path / "release-video")
    generator = ReleaseVideoGenerator(ReleaseVideoConfig(version="1.0.0", output_dir=output_dir))

    generator.generate_narration([{"text": "Hello", "pause_after": 1.0}, {"text": "Bye"}])

    segments = tmp_path / "release-video" / "narration_segments"
    lines = (segments / "concat_list.txt").read_text().splitlines()
    names = [line[len("file '") : -1] for line in lines]
    # ffmpeg's concat demuxer resolves a relative entry against the list file.
    assert len(names) == 3
    assert all((segments / name).is_file() for name in names)
