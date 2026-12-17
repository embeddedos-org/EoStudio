// Run with: node --test web/launchpad/test/missions.test.mjs
// The device missions do what their summaries say, on the simulator.
import { test } from "node:test";
import assert from "node:assert/strict";

import { BOARD_PROFILES } from "../js/hw.js";
import { Simulator } from "../js/sim.js";
import { STARTERS } from "../js/starters.js";

const mission = (id) => STARTERS.find((s) => s.id === id);

// Runs a mission for `ms` of simulated time; `input(part, now)` gives readings.
async function play(id, input, ms = 2000) {
  const m = mission(id);
  const log = { parts: [], prints: [], display: [], pixels: [] };
  let now = 0;
  const sim = new Simulator({
    sleep: async (t) => {
      now += t;
      if (now > ms) sim.stop();
    },
    output: () => {},
    print: (t) => log.prints.push([now, t.trim()]),
    pressed: () => false,
    analog: () => 0,
    readPart: (part) => input(part, now),
    writePart: (part, v) => log.parts.push([now, part.id, v]),
    display: (part, row, text) => log.display.push([now, row, text]),
    pixels: (part, index, rgb) => log.pixels.push([now, index, rgb]),
  });
  const hardware = m.hardware(BOARD_PROFILES.pico);
  assert.equal(await sim.run(m.build(), "pico", { hardware }), "stopped");
  return log;
}
const last = (rows, pred) => rows.filter(pred).at(-1);

test("motion alarm: quiet until motion, then siren and light, then quiet again", async () => {
  const log = await play("motion-alarm", (p, now) => (p.id === "pir1" && now >= 500 && now < 1000 ? 1 : 0));
  const at = (t, id) => last(log.parts, ([n, pid]) => n <= t && pid === id)?.[2];
  assert.equal(at(400, "siren1"), 0);
  assert.equal(at(900, "siren1"), 880);
  assert.equal(at(900, "warn1"), 100);
  assert.ok(log.prints.some(([, t]) => t === "Motion!"));
  assert.equal(at(1900, "siren1"), 0, "stops when the motion ends");
});

test("thermometer: shows the reading and colours the strip by band", async () => {
  const temps = [[0, 5], [700, 22], [1400, 40]];
  const log = await play("thermometer", (p, now) => (p.id === "temp1" ? temps.filter(([t]) => now >= t).at(-1)[1] : 0), 2000);
  const shown = (t) => last(log.display, ([n, row]) => n <= t && row === 2)?.[2];
  const colour = (t) => last(log.pixels, ([n]) => n <= t)?.[2];
  assert.equal(shown(600), "Cold");
  assert.deepEqual(colour(600), [0, 90, 255]);
  assert.equal(shown(1300), "Comfy");
  assert.deepEqual(colour(1300), [0, 220, 90]);
  assert.equal(shown(1990), "Hot");
  assert.deepEqual(colour(1990), [255, 40, 0]);
  assert.ok(log.display.some(([, row, text]) => row === 1 && /^22(\.0)? C$/.test(text)), "the reading is on line 1");
});

test("servo dial: the servo follows the knob and never leaves 0-180 degrees", async () => {
  const log = await play("servo-dial", (p, now) => (p.id === "knob1" ? Math.min(100, Math.floor(now / 15)) : 0), 1600);
  const angles = log.parts.filter(([, id]) => id === "servo1").map(([, , v]) => v);
  assert.ok(angles.every((a) => a >= 0 && a <= 180), `range: ${Math.min(...angles)}-${Math.max(...angles)}`);
  assert.ok(angles.some((a) => a > 0 && a < 180), "moves through the middle");
  assert.equal(angles.at(-1), 180, "full knob = full turn");
});

test("pixel counter: one press lights one pixel; the ninth press starts again", async () => {
  // Nine presses, each 100 ms long, 500 ms apart.
  const log = await play("pixel-counter", (p, now) => (p.id === "button1" && now % 500 < 100 && now < 4500 ? 1 : 0), 4600);
  const lit = log.pixels.filter(([, index]) => index !== null).map(([, index]) => index);
  assert.deepEqual(lit, [0, 1, 2, 3, 4, 5, 6, 7, 0], "each press lights the next pixel, then wraps");
  const clears = log.pixels.filter(([, index, rgb]) => index === null && rgb.every((c) => c === 0));
  assert.equal(clears.length, 2, "cleared at the start and after the eighth pixel");
});
