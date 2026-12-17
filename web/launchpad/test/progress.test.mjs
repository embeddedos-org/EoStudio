// Run with: node --test web/launchpad/test/progress.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";

import { newProject } from "../js/core.js";
import { STARTERS } from "../js/starters.js";
import {
  RANKS,
  XP_MISSION_BONUS,
  XP_PER_OBJECTIVE,
  cleanProgress,
  emptyProgress,
  evaluate,
  missionStatus,
  rankFor,
  record,
} from "../js/progress.js";

const blink = STARTERS.find((m) => m.id === "blink");
const project = (m) => newProject({ name: m.title, blocks: m.build(), starter: m.id, hardware: m.hardware?.() ?? [], models: m.models?.() ?? [] });

test("every mission has unique ids, a badge and objectives that start unmet", () => {
  const ids = new Set();
  for (const m of STARTERS) {
    assert.ok(!ids.has(m.id), m.id);
    ids.add(m.id);
    assert.ok(m.badge && m.objectives.length >= 3, m.id);
    assert.equal(new Set(m.objectives.map((o) => o.id)).size, m.objectives.length, m.id);
    // A fresh starter with nothing done meets no objective: each must be earned.
    assert.deepEqual(evaluate(m, project(m), new Set()), [], m.id);
  }
});

test("every mission can be completed", () => {
  // Drive each mission to completion the way a player would.
  const edits = {
    blink: (p) => { p.blocks[0].body[1].params.seconds = 0.2; },
    countdown: (p) => { p.blocks[0].params.times = 5; p.blocks[1].params.text = "Hi"; },
    "button-light": (p) => { p.blocks[0].body[0].body.push({ type: "print", params: { text: "x" } }); },
    "light-meter": (p) => { p.blocks[0].body[1].params.seconds = 0.25; },
    fade: (p) => { p.blocks[0].body.push({ type: "pwm", params: { pin: "GP15", percent: 10 } }); },
    "night-light": (p) => { p.blocks[0].body[1].params.b = "50"; },
    radar: (p) => { p.blocks[0].body[4].params.b = "30"; },
    "tilt-display": (p) => { p.blocks[0].body[2].params.text = "Hello {roll}"; },
    "motion-alarm": (p) => { p.blocks[1].body[1].body[0].params.value = "440"; },
    thermometer: (p) => {
      p.blocks[0].body[5].params.b = "25";
      p.blocks[0].body[4].body[0].params.b = "25";
    },
    "servo-dial": (p) => { p.blocks[0].body.push({ type: "print_value", params: { value: "angle" } }); },
    "pixel-counter": (p) => { p.blocks[3].body[1].body[1].params.r = "255"; },
    "teach-room": (p) => {
      const m = p.models[0];
      for (const label of m.labels) for (let k = 0; k < 3; k += 1) m.examples.push({ label, values: [k, k] });
    },
  };
  const all = new Set(["ran", "saved", "exported", "pressed", "analog"]);
  for (const m of STARTERS) {
    const p = project(m);
    edits[m.id](p);
    assert.deepEqual(evaluate(m, p, all).sort(), m.objectives.map((o) => o.id).sort(), m.id);
  }
});

test("record awards XP once per objective and a bonus on completion", () => {
  let progress = emptyProgress();
  let r = record(progress, STARTERS, "blink", ["ran", "faster"]);
  assert.equal(r.gained, 2 * XP_PER_OBJECTIVE);
  assert.deepEqual(r.newly, ["ran", "faster"]);
  assert.equal(r.completed, false);
  progress = r.progress;

  r = record(progress, STARTERS, "blink", ["ran", "faster"]);
  assert.equal(r.gained, 0, "repeating an objective earns nothing");

  r = record(progress, STARTERS, "blink", ["ran", "faster", "kept"]);
  assert.equal(r.gained, XP_PER_OBJECTIVE + XP_MISSION_BONUS);
  assert.equal(r.completed, true);
  assert.equal(r.progress.xp, blink.objectives.length * XP_PER_OBJECTIVE + XP_MISSION_BONUS);
  assert.ok(missionStatus(r.progress, blink).complete);

  // Objectives never un-complete, and completion is celebrated once.
  const again = record(r.progress, STARTERS, "blink", []);
  assert.equal(again.completed, false);
  assert.ok(missionStatus(again.progress, blink).complete);
});

test("record ignores unknown missions", () => {
  const p = emptyProgress();
  assert.equal(record(p, STARTERS, "nope", ["ran"]).progress, p);
});

test("rankFor walks the rank table", () => {
  assert.equal(rankFor(0).name, "Cadet");
  assert.equal(rankFor(0).progress, 0);
  assert.equal(rankFor(RANKS[1].xp).name, RANKS[1].name);
  assert.equal(rankFor(RANKS[1].xp - 1).name, "Cadet");
  const top = rankFor(1e6);
  assert.equal(top.name, RANKS[RANKS.length - 1].name);
  assert.equal(top.next, null);
  assert.equal(top.progress, 1);
});

test("cleanProgress drops junk and recomputes XP from what is done", () => {
  const raw = {
    xp: 999999,
    missions: {
      blink: { done: ["ran", "ran", "faster", "bogus"] },
      unknown: { done: ["ran"] },
      fade: "nope",
    },
  };
  const p = cleanProgress(raw, STARTERS);
  assert.deepEqual(Object.keys(p.missions), ["blink"]);
  assert.deepEqual(p.missions.blink.done, ["ran", "faster"]);
  assert.equal(p.xp, 2 * XP_PER_OBJECTIVE);
  assert.deepEqual(cleanProgress(null, STARTERS), emptyProgress());
  assert.deepEqual(cleanProgress("x", STARTERS), emptyProgress());
});
