"""VideoExporter.export_gif() honours ExportConfig.loop.

ffmpeg's GIF muxer loops forever unless told otherwise (`-loop 0` is its
default, `-loop -1` means play once), so the command must say `-loop -1`
when the config asks for no loop.
"""

import subprocess
from pathlib import Path

import pytest

from eostudio.core.video import export as export_mod
from eostudio.core.video.export import ExportConfig, ExportFormat, VideoExporter


@pytest.fixture
def ffmpeg_calls(monkeypatch):
    calls = []

    def fake_run(cmd, *args, **kwargs):
        calls.append(list(cmd))
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(export_mod.subprocess, "run", fake_run)
    return calls


def _gif_command(calls, output):
    gif_cmds = [c for c in calls if c and c[-1] == output]
    assert len(gif_cmds) == 1, calls
    return gif_cmds[0]


def _loop_value(cmd):
    assert cmd.count("-loop") == 1, cmd
    i = cmd.index("-loop")
    return cmd[i + 1]


def test_gif_without_loop_plays_once(ffmpeg_calls, tmp_path):
    out = str(tmp_path / "demo.gif")
    VideoExporter(ExportConfig(format=ExportFormat.GIF, loop=False)).export_gif(str(tmp_path), out)
    assert _loop_value(_gif_command(ffmpeg_calls, out)) == "-1"


def test_default_config_plays_once(ffmpeg_calls, tmp_path):
    assert ExportConfig().loop is False
    out = str(tmp_path / "demo.gif")
    VideoExporter(ExportConfig(format=ExportFormat.GIF)).export(str(tmp_path), out)
    assert _loop_value(_gif_command(ffmpeg_calls, out)) == "-1"


def test_gif_with_loop_loops_forever(ffmpeg_calls, tmp_path):
    out = str(tmp_path / "demo.gif")
    VideoExporter(ExportConfig(format=ExportFormat.GIF, loop=True)).export(str(tmp_path), out)
    assert _loop_value(_gif_command(ffmpeg_calls, out)) == "0"


def test_loop_option_sits_just_before_the_output(ffmpeg_calls, tmp_path):
    out = str(tmp_path / "demo.gif")
    for loop in (False, True):
        ffmpeg_calls.clear()
        VideoExporter(ExportConfig(format=ExportFormat.GIF, loop=loop)).export_gif(str(tmp_path), out)
        cmd = _gif_command(ffmpeg_calls, out)
        assert cmd[-3] == "-loop"


def test_palette_pass_has_no_loop_option(ffmpeg_calls, tmp_path):
    out = str(tmp_path / "demo.gif")
    VideoExporter(ExportConfig(format=ExportFormat.GIF, loop=False)).export_gif(str(tmp_path), out)
    palette = str(Path(tmp_path) / "_palette.png")
    palette_cmds = [c for c in ffmpeg_calls if c and c[-1] == palette]
    assert len(palette_cmds) == 1
    assert "-loop" not in palette_cmds[0]
