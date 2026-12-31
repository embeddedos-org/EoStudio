"""Text is escaped and names are valid in the game engine exports."""

import ast
import re

from eostudio.codegen.game_engine import GameEngineExporter

TEXT = 'Press "Start" \\ now'
SCREENS = [
    {
        "name": "2 Players!",
        "components": [
            {"type": "Text", "label": TEXT},
            {"type": "Button", "label": TEXT},
            {"type": "Text", "label": "Score:"},
            {"type": "Text", "label": "3 lives"},
        ],
    }
]
STRING = r'("(?:[^"\\\n]|\\.)*")'


def _strings(pattern, source):
    # These escapes mean the same in Python, C#, C++ and Godot files.
    return [ast.literal_eval(s) for s in re.findall(pattern + STRING, source)]


def test_unity():
    files = GameEngineExporter("unity").generate(SCREENS, TEXT)
    source = files["Assets/Scripts/_2PlayersController.cs"]
    assert "public class _2PlayersController : MonoBehaviour" in source
    assert _strings(r"new GameObject\(", source) == [TEXT, TEXT, "Score:", "3 lives"]
    assert _strings(r"\.text = ", source) == [TEXT, "Score:", "3 lives"]
    assert _strings(r"Debug\.Log\(", files["Assets/Scripts/GameManager.cs"]) == [TEXT + " started"]


def test_unreal():
    files = GameEngineExporter("unreal").generate(SCREENS, "Tom's Game")
    header = files["Source/_2PlayersActor.h"]
    assert re.findall(r"FString (.+) = ", header) == ["PressStartNow", "Score", "_3Lives"]
    assert _strings(r"TEXT\(", header) == [TEXT, "Score:", "3 lives"]
    assert "bool bPressStartNowPressed = false;" in header
    assert "public class TomSGame : ModuleRules" in files["Source/TomSGame.Build.cs"]


def test_godot_project_name():
    assert _strings("config/name=", GameEngineExporter("godot").generate(SCREENS, TEXT)["project.godot"]) == [TEXT]
