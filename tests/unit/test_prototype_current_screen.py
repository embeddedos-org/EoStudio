"""PrototypePlayer.from_dict() restores the screen that to_dict() saved."""

import json

from eostudio.core.prototyping.player import PrototypePlayer, PrototypeScreen


def _saved():
    player = PrototypePlayer()
    for name in ("home", "detail"):
        player.add_screen(PrototypeScreen(id=name, name=name))
    player.navigate_to("detail")
    return json.loads(json.dumps(player.to_dict()))


def test_the_current_screen_is_restored():
    assert PrototypePlayer.from_dict(_saved()).current_screen.id == "detail"


def test_a_missing_or_unknown_screen_falls_back_to_the_first():
    data = _saved()
    data["current_screen"] = "deleted"
    assert PrototypePlayer.from_dict(data).current_screen.id == "home"
    del data["current_screen"]
    assert PrototypePlayer.from_dict(data).current_screen.id == "home"
