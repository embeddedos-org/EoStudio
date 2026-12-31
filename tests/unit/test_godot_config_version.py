"""project.godot declares the Godot 4 project file format."""

import configparser

from eostudio.codegen.game_engine import GameEngineExporter


def test_project_file_header():
    text = GameEngineExporter("godot").generate([{"name": "Main"}], "Space Race")["project.godot"]
    parser = configparser.ConfigParser()
    parser.read_string("[top]\n" + text)
    assert dict(parser["top"]) == {"config_version": "5"}
    assert parser.sections() == ["top", "application"]
    assert parser["application"]["config/name"] == '"Space Race"'
    assert parser["application"]["run/main_scene"] == '"res://scenes/Main.tscn"'
