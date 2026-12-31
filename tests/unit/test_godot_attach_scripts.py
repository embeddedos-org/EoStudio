"""Every exported Godot scene uses the script that was generated for it."""

import re

from eostudio.codegen.game_engine import GameEngineExporter


def test_root_node_uses_the_script():
    screens = [{"name": "Main", "components": [{"type": "Button", "label": "Play"}]}, {"name": "Level 1"}]
    files = GameEngineExporter("godot").generate(screens)
    scenes = [name for name in files if name.endswith(".tscn")]
    assert len(scenes) == 2
    for name in scenes:
        blocks = files[name].split("\n\n")
        resource = re.fullmatch(r'\[ext_resource type="Script" path="res://(.+)" id="(.+)"\]', blocks[1])
        assert resource.group(1) in files
        root = blocks[2].splitlines()
        assert "parent=" not in root[0]
        assert root[1] == f'script = ExtResource("{resource.group(2)}")'
