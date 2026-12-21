"""The Godot export's main scene is one of the scenes it writes."""

from __future__ import annotations

import re

import pytest

from eostudio.codegen.game_engine import GameEngineExporter


@pytest.mark.parametrize(
    "names,expected",
    [
        ([], "Mainscene"),
        (["Title Screen", "Level 1"], "TitleScreen"),
        (["Splash", "Main"], "Main"),
    ],
)
def test_main_scene_is_exported(names, expected):
    files = GameEngineExporter("godot").generate([{"name": n} for n in names])
    path = re.search(r'run/main_scene="res://(.+)"', files["project.godot"]).group(1)
    assert path == f"scenes/{expected}.tscn"
    assert path in files
