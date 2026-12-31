"""A MOV export must not change the codec of the exports after it."""

from __future__ import annotations

import pytest

from eostudio.core.video.export import ExportConfig, ExportFormat, VideoExporter


def test_mp4_after_mov_uses_the_configured_codec(monkeypatch: pytest.MonkeyPatch) -> None:
    config = ExportConfig(format=ExportFormat.MOV)
    exporter = VideoExporter(config)
    codecs: list[str] = []
    monkeypatch.setattr(exporter, "_run_command", lambda cmd, path: codecs.append(cmd[cmd.index("-c:v") + 1]) or {})

    exporter.export("frames", "out.mov")
    config.format = ExportFormat.MP4
    exporter.export("frames", "out.mp4")

    assert codecs == ["prores_ks", "libx264"]
    assert config.codec == "libx264"
