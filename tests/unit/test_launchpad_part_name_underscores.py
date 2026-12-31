"""The Web Launchpad only accepts part names that its own files can hold."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

JS = (Path(__file__).resolve().parents[2] / "web" / "launchpad" / "js").as_uri()

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def run_js(source: str):
    """Run an ES module (@JS@ is web/launchpad/js) and return the JSON it prints."""
    result = subprocess.run(
        ["node", "--input-type=module", "-e", source.replace("@JS@", JS)],
        capture_output=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


# Runs the page's own renderHardware() with a stand-in for the DOM.
RENAME = r"""
import * as hw from "@JS@/hw.js";
import { BLOCK_TYPES, makeBlock, newProject } from "@JS@/core.js";
import { pinPlan } from "@JS@/sim.js";
import { listProjects, saveProject } from "@JS@/store.js";
import { readFileSync } from "node:fs";
// Runs the page's own renderHardware() with a stand-in for the DOM.
const app = readFileSync(new URL("@JS@/app.js"), "utf8").replace(/\r\n/g, "\n");
const cut = (name) => app.slice(app.indexOf(`function ${name}(`), app.indexOf("\n}\n", app.indexOf(`function ${name}(`)) + 2);
const made = [];
const errors = [];
const el = (tag, attrs = {}) => {
  const node = { attrs, append() {}, prepend() {}, replaceChildren() {}, setAttribute() {}, addEventListener(type, fn) { this[type] = fn; } };
  made.push(node);
  return node;
};
const state = { env: {}, project: newProject({ blocks: [makeBlock("set_part", { part: "led1" })], hardware: [{ id: "led1", type: "led", pins: { pin: "GP0" } }] }) };
const scope = { ...hw, BLOCK_TYPES, pinPlan, state, el, $: () => el("div"), profileOf: () => hw.BOARD_PROFILES.pico, changed() {}, toast() {}, showErrors: (e) => errors.push(...e) };
new Function(...Object.keys(scope), `${cut("renameRefs")}\n${cut("renderHardware")}\nrenderHardware();`)(...Object.values(scope));
const field = made.find((n) => n.attrs["aria-label"] === "Name of LED");
const rename = (name) => {
  errors.length = 0;
  field.value = name;
  field.change();
  const store = new Map();
  const storage = { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, v), removeItem: (k) => store.delete(k) };
  saveProject(storage, state.project);
  return { part: state.project.hardware[0].id, block: state.project.blocks[0].params.part, errors: errors.length, listed: listProjects(storage).length };
};
console.log(JSON.stringify([rename("left__lamp"), rename("left_lamp")]));
"""


def test_a_name_the_file_cannot_hold_is_refused() -> None:
    refused, accepted = run_js(RENAME)
    assert refused == {"part": "led1", "block": "led1", "errors": 1, "listed": 1}
    assert accepted == {"part": "left_lamp", "block": "left_lamp", "errors": 0, "listed": 1}
