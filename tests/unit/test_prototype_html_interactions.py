"""Clicks in the exported HTML prototype run the prototype's interactions."""

import json
import re
import shutil
import subprocess

import pytest

from eostudio.core.prototyping.interactions import Interaction, InteractionAction, InteractionTrigger
from eostudio.core.prototyping.player import PrototypePlayer, PrototypeScreen

# As much of the DOM as the exported script uses.
DOM = """
const made = {};
const make = () => ({
  style: {}, children: [],
  appendChild(child) { this.children.push(child); },
  set innerHTML(html) { this.children = []; },
});
const document = {
  createElement: make,
  getElementById: id => made[id] || (made[id] = make()),
};
const click = label => {
  const screen = document.getElementById('screen-container').children[0];
  const target = screen.children.find(c => c.textContent === label);
  if (target.onclick) target.onclick();
};
"""


def _player():
    player = PrototypePlayer()
    buttons = [{"id": name, "type": "Button", "label": name} for name in ("agree", "next", "add")]
    player.add_screen(PrototypeScreen(id="home", name="Home", components=buttons))
    player.add_screen(PrototypeScreen(id="detail", name="Detail"))
    return player


def _on_click(player, source, action, condition=None, target="", **parameters):
    player.interactions.add_interaction(
        Interaction(
            f"i{source}", source, InteractionTrigger.CLICK, action, target, parameters=parameters, condition=condition
        )
    )


def _screens_after(player, tmp_path, clicks):
    """The current screen after each click."""
    code = re.search(r"<script>(.*)</script>", player.export_html(), re.S).group(1)
    steps = "".join(f"click({json.dumps(label)}); seen.push(currentScreen);" for label in clicks)
    script = tmp_path / "page.js"
    script.write_text(f"{DOM}{code}\nconst seen = [];{steps}console.log(JSON.stringify(seen));", encoding="utf-8")
    result = subprocess.run(["node", str(script)], capture_output=True, text=True, encoding="utf-8")
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_components_get_a_click_handler():
    assert "el.onclick" in _player().export_html()


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
class TestInNode:
    def test_click_navigates(self, tmp_path):
        player = _player()
        _on_click(player, "next", InteractionAction.NAVIGATE, target="detail")
        assert _screens_after(player, tmp_path, ["agree", "next"]) == ["home", "detail"]

    def test_condition_and_toggle(self, tmp_path):
        player = _player()
        _on_click(player, "agree", InteractionAction.TOGGLE_VARIABLE, variable="ok")
        _on_click(player, "next", InteractionAction.NAVIGATE, "ok == true", screen="detail")
        assert _screens_after(player, tmp_path, ["next", "agree", "next"]) == ["home", "home", "detail"]

    def test_increment_and_compare(self, tmp_path):
        player = _player()
        _on_click(player, "add", InteractionAction.INCREMENT_VARIABLE, variable="count")
        _on_click(player, "next", InteractionAction.NAVIGATE, "count >= 2", target="detail")
        clicks = ["add", "next", "add", "next"]
        assert _screens_after(player, tmp_path, clicks) == ["home", "home", "home", "detail"]

    def test_disabled_interaction_does_nothing(self, tmp_path):
        player = _player()
        _on_click(player, "next", InteractionAction.NAVIGATE, target="detail")
        player.interactions._interactions[0].enabled = False
        assert _screens_after(player, tmp_path, ["next"]) == ["home"]
