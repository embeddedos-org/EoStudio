// Run with: node --test web/launchpad/test/sim.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";

import { makeBlock } from "../js/core.js";
import { Simulator, pinPlan } from "../js/sim.js";
import { STARTERS } from "../js/starters.js";

// A fake clock: sleep() resolves at once and advances virtual time; the run
// is stopped after `budgetMs` of virtual time so forever-loops end.
function harness({ budgetMs = 3000, pressed = () => false, analog = () => 1234 } = {}) {
  const log = [];
  let now = 0;
  const sim = new Simulator({
    sleep: async (ms) => {
      now += ms;
      if (now >= budgetMs) sim.stop();
    },
    output: (pin, level) => log.push([now, pin, level]),
    print: (text) => log.push([now, "print", text]),
    pressed,
    analog,
  });
  return { sim, log, time: () => now };
}

const starter = (id) => STARTERS.find((s) => s.id === id).build();

test("pinPlan lists every pin a program uses with its role", () => {
  assert.deepEqual([...pinPlan(starter("button-light"))], [["GP15", "in"], ["LED", "out"]]);
  assert.deepEqual([...pinPlan(starter("fade"))], [["GP15", "pwm"]]);
  assert.deepEqual([...pinPlan(starter("light-meter"))], [["GP26", "adc"]]);
});

test("blink toggles the LED every 0.5 s until stopped", async () => {
  const { sim, log } = harness({ budgetMs: 2000 });
  assert.equal(await sim.run(starter("blink")), "stopped");
  const led = log.filter(([, pin]) => pin === "LED");
  // Starts off, then toggles at t=0, 500, 1000, 1500.
  assert.deepEqual(led.map(([t, , v]) => [t, v]), [[0, 0], [0, 1], [500, 0], [1000, 1], [1500, 0]]);
});

test("countdown blinks three times, prints and finishes", async () => {
  const { sim, log, time } = harness();
  assert.equal(await sim.run(starter("countdown")), "finished");
  assert.equal(log.filter(([, pin, v]) => pin === "LED" && v === 1).length, 3);
  assert.deepEqual(log.at(-1).slice(1), ["print", "Hello from EoStudio\n"]);
  assert.equal(Math.round(time()), 1800);
});

test("button light follows the button", async () => {
  let down = false;
  const { sim, log } = harness({ budgetMs: 200, pressed: () => down });
  const run = sim.run(starter("button-light"));
  down = true;
  assert.equal(await run, "stopped");
  assert.ok(log.some(([, pin, v]) => pin === "LED" && v === 1), "LED lit while pressed");
});

test("sensor reader prints the analog value, clamped", async () => {
  const { sim, log } = harness({ budgetMs: 1000, analog: () => 99999 });
  await sim.run(starter("light-meter"));
  const prints = log.filter(([, k]) => k === "print").map(([, , t]) => t);
  assert.ok(prints.length >= 2);
  assert.equal(prints[0], "65535\n");
});

test("fade sets PWM levels as fractions", async () => {
  const { sim, log } = harness({ budgetMs: 1000 });
  await sim.run(starter("fade"));
  const levels = log.filter(([, pin]) => pin === "GP15").map(([, , v]) => v);
  assert.deepEqual(levels.slice(0, 6), [0, 0, 0.25, 0.5, 0.75, 1]);
});

test("a forever loop with no wait still yields and can be stopped", async () => {
  const loop = makeBlock("forever");
  loop.body.push(makeBlock("toggle_pin", { pin: "LED" }));
  const { sim, log } = harness({ budgetMs: 100 });
  assert.equal(await sim.run([loop]), "stopped");
  assert.ok(log.length > 100, "it ran many iterations between yields");
});

test("programs the generator refuses are refused here too", async () => {
  const { sim } = harness();
  const b = makeBlock("if_button", { pin: "GP15" });
  await assert.rejects(sim.run([makeBlock("set_pin", { pin: "GP15", value: "on" }), b]), /GP15 is used as/);
});
