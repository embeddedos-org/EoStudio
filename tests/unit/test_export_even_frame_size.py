"""H.264 with yuv420p needs even dimensions, which two size presets do not have."""

from __future__ import annotations

import re

import pytest

from eostudio.core.video.export import ExportConfig, ExportPreset, VideoExporter
from eostudio.core.video.promo_templates import PROMO_TEMPLATES


def _size(command: str) -> tuple[int, int]:
    match = re.search(r"-s (\d+)x(\d+)", command)
    assert match
    return int(match.group(1)), int(match.group(2))


@pytest.mark.parametrize("preset", list(ExportPreset))
def test_export_uses_an_even_size(preset: ExportPreset, monkeypatch: pytest.MonkeyPatch) -> None:
    exporter = VideoExporter(ExportConfig(preset=preset))
    commands = [exporter.generate_command("frames", "out.mp4")]
    monkeypatch.setattr(exporter, "_run_command", lambda cmd, path: commands.append(" ".join(cmd)) or {})
    exporter.export_mp4("frames", "out.mp4")

    for command in commands:
        width, height = _size(command)
        assert width % 2 == 0 and height % 2 == 0
        # At most one pixel is lost on each side.
        assert exporter.config.width - width in (0, 1) and exporter.config.height - height in (0, 1)


def test_compositor_command_uses_an_even_size() -> None:
    for template in PROMO_TEMPLATES.values():
        width, height = _size(template.create_compositor().generate_ffmpeg_command("out.mp4"))
        assert width % 2 == 0 and height % 2 == 0
