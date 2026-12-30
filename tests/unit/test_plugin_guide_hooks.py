"""docs/plugin-guide.md agrees with the plugin manager."""

from __future__ import annotations

import ast
import os
import re
from pathlib import Path

from eostudio.plugins.plugin_base import PluginHook, PluginManager

ROOT = Path(__file__).resolve().parents[2]
GUIDE = (ROOT / "docs" / "plugin-guide.md").read_text(encoding="utf-8")


def test_default_directories_are_the_ones_named():
    section = re.search(r"## Plugin Directories\n(.*?)\n## ", GUIDE, re.S)[1]
    prose = re.sub(r"```.*?```", "", section, flags=re.S)
    named = [os.path.normpath(os.path.expanduser(p)) for p in re.findall(r"`([~.]/[^`]*)`", prose)]
    assert named == [os.path.normpath(p) for p in PluginManager().plugin_dirs]


def _fired_in_the_source() -> dict:
    """Hook name -> payload keys, for every fire_hook(PluginHook.X, {...}) call in EoStudio."""
    fired = {}
    for path in (ROOT / "eostudio").rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        if "fire_hook(" not in source:
            continue
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "fire_hook":
                fired[node.args[0].attr] = {key.value for key in node.args[1].keys}
    return fired


def test_hooks_fired_by_eostudio_are_documented():
    fired = _fired_in_the_source()
    sentence = re.search(r"The only call in EoStudio is for\s+(.*?), in the hardware editor", GUIDE, re.S)
    assert sentence and set(re.findall(r"`(\w+)`", sentence[1])) == set(fired)
    rows = dict(re.findall(r"^\| `(\w+)` \| `(\{.*?\})`", GUIDE, re.M))
    assert set(rows) == {hook.name for hook in PluginHook}
    for hook, keys in fired.items():
        assert set(re.findall(r'"(\w+)":', rows[hook])) == keys
