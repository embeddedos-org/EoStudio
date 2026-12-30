"""generate_command() describes the format that export() would write."""

import shlex

import pytest

from eostudio.core.video import export as export_mod
from eostudio.core.video.export import ExportConfig, ExportFormat, VideoExporter


@pytest.fixture
def ran(monkeypatch):
    """Record every process the module starts."""
    calls = []

    class _Done:
        returncode = 0
        stderr = ""

    def run(cmd, **_):
        calls.append(cmd)
        return _Done()

    monkeypatch.setattr(export_mod.subprocess, "run", run)
    return calls


@pytest.mark.parametrize("fmt", [ExportFormat.GIF, ExportFormat.WEBM])
def test_command_is_what_export_runs(ran, fmt):
    exporter = VideoExporter(ExportConfig(format=fmt, width=640, height=360))
    ran.clear()
    command = exporter.generate_command("my frames", "my clip." + fmt.value)
    assert ran == [], "nothing may run"
    exporter.export("my frames", "my clip." + fmt.value)
    assert [shlex.split(part) for part in command.split(" && ")] == ran


def test_mp4_command_is_unchanged(ran):
    command = VideoExporter(ExportConfig(fps=24)).generate_command("frames", "clip.mp4")
    assert "-framerate 24" in command
    assert "-c:v libx264" in command
    assert command.endswith('"clip.mp4"')
