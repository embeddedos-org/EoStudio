// Run with: node --test web/launchpad/test/missions.test.mjs
// The device missions do what their summaries say, on the simulator.
import { test } from "node:test";
import assert from "node:assert/strict";

import { BOARD_PROFILES, PART_TYPES } from "../js/hw.js";
import { Simulator } from "../js/sim.js";
import { STARTERS } from "../js/starters.js";

const mission = (id) => STARTERS.find((s) => s.id === id);

// Runs a mission for `ms` of simulated time; `input(part, now)` gives readings.
// `edit` changes the program first, the way a player would.
async function play(id, input, ms = 2000, edit = () => {}) {
  const m = mission(id);
  const blocks = m.build();
  edit(blocks);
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
  assert.equal(await sim.run(blocks, "pico", { hardware }), "stopped");
  return log;
}
const last = (rows, pred) => rows.filter(pred).at(-1);

test("motion alarm: quiet until motion, then siren and light, then quiet again", async () => {
  const log = await play("motion-alarm", (p, now) => (p.id === "pir1" && now >= 500 && now < 1000 ? 1 : 0));
  const at = (t, id) => last(log.parts, ([n, pid]) => n <= t && pid === id)?.[2];
  assert.equal(at(400, "siren1"), 0);
  assert.equal(at(900, "siren1"), 880);
  assert.equal(at(900, "warn1"), 100);
  assert.deepEqual(log.prints.map(([, t]) => t), ["Motion!"], "printed once per detection, not on every pass");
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

test("thermometer: a reading must pass an edge by 1 °C to leave Cold or Hot", async () => {
  // 14 Cold; 15 is no longer below the edge but stays Cold; 16 is Comfy;
  // 31 Hot; 30 stays Hot; 29 is Comfy again.
  const temps = [[0, 14], [600, 15], [1200, 16], [1800, 31], [2400, 30], [3000, 29]];
  const log = await play("thermometer", (p, now) => (p.id === "temp1" ? temps.filter(([t]) => now >= t).at(-1)[1] : 0), 3500);
  const shown = (t) => last(log.display, ([n, row]) => n <= t && row === 2)?.[2];
  assert.deepEqual([550, 1150, 1750, 2350, 2950, 3490].map(shown), ["Cold", "Cold", "Comfy", "Hot", "Hot", "Comfy"]);
});

test("servo dial: knob 0/50/100 % gives 0/90/180 degrees; only 5 % at each end is dead", async () => {
  for (const [knob, angle] of [[0, 0], [5, 0], [6, 2], [50, 90], [94, 178], [95, 180], [100, 180]]) {
    const log = await play("servo-dial", (p) => (p.id === "knob1" ? knob : 0), 200);
    assert.equal(log.parts.filter(([, id]) => id === "servo1").at(-1)[2], angle, `knob ${knob} %`);
  }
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
  const clears = log.pixels.filter(([, index, rgb]) => index === null && rgb.every((c) => c === 0)).map(([n]) => n);
  assert.equal(clears.length, 2, "cleared at the start and by the ninth press");
  assert.ok(clears[1] >= 4000, `the full strip stays lit until the ninth press (cleared at ${clears[1]} ms)`);
});

test("pixel counter: holding the button down lights one pixel, not one per pass", async () => {
  const log = await play("pixel-counter", (p, now) => (p.id === "button1" && now >= 100 && now < 2000 ? 1 : 0), 2500);
  assert.deepEqual(log.pixels.filter(([, index]) => index !== null).map(([, index]) => index), [0]);
});

// Night light and Radar switch a part on in one "if" block and off in another,
// so the edge is written twice. `reading` lies between the old edge and the
// new one: once the edge has moved, the part must be on there.
const EDGES = [
  { id: "night-light", objective: "threshold", name: "level", on: 1, off: 2, from: "30", edge: "50", sensor: "light1", reading: 40, part: "lamp1", value: 100 },
  { id: "radar", objective: "range", name: "cm", on: 4, off: 5, from: "20", edge: "30", sensor: "sonar1", reading: 25, part: "beeper1", value: 880 },
];
for (const e of EDGES) {
  const move = (...at) => (blocks) => at.forEach((i) => { blocks[0].body[i].params.b = e.edge; });
  const ticked = (edit, hardware) => {
    const blocks = mission(e.id).build();
    edit(blocks);
    const flat = [];
    const walk = (list) => list.forEach((b) => { flat.push(b); walk(b.body || []); });
    walk(blocks);
    return mission(e.id).objectives.find((o) => o.id === e.objective).check({ project: { blocks, hardware }, events: new Set(), blocks: flat });
  };
  // What the part is left at when the reading drops from 90 to `reading`.
  const settles = async (edit) => {
    const log = await play(e.id, (p, now) => (p.id !== e.sensor ? 0 : now < 500 ? 90 : e.reading), 2000, edit);
    return last(log.parts, ([, id]) => id === e.part)[2];
  };

  test(`${e.id}: with both "if" blocks changed the part is on, and the objective is met`, async () => {
    assert.equal(await settles(move(e.on, e.off)), e.value);
    assert.ok(ticked(move(e.on, e.off)));
  });

  test(`${e.id}: with only the first "if" changed the part stays off, and the objective is not met`, async () => {
    assert.equal(await settles(move(e.on)), 0);
    assert.ok(!ticked(move(e.on)), "ticked although the part stays off");
  });

  test(`${e.id}: with only the second "if" changed the part stays off, and the objective is not met`, async () => {
    assert.equal(await settles(move(e.off)), 0);
    assert.ok(!ticked(move(e.off)), "ticked although the part stays off");
  });

  // Both "if" blocks changed, then a further edit of the loop.
  const also = (edit) => (blocks) => { move(e.on, e.off)(blocks); edit(blocks[0].body); };
  const offAbove = (op, b, part = e.part) => (body) =>
    body.splice(e.off + 1, 0, { type: "if_compare", params: { a: e.name, op, b }, body: [{ type: "set_part", params: { part, value: "0" } }] });

  test(`${e.id}: other programs that switch at the new edge meet the objective`, () => {
    assert.ok(ticked(also((b) => { for (const i of [e.on, e.off]) b[i].params.b = `${e.edge}.0`; })), "written as a decimal");
    assert.ok(ticked(also((b) => { b[e.on].params.op = "<="; b[e.off].params.op = ">"; })), "<= and >");
    assert.ok(ticked(also((b) => { b.push(b.splice(e.on, 1)[0]); })), "the two blocks in the other order");
    const extra = { type: "if_compare", params: { a: e.name, op: "<", b: "10" }, body: [{ type: "print", params: { text: "very" } }] };
    assert.ok(ticked(also((b) => { b.push(extra); })), "one more test that only prints");
  });

  test(`${e.id}: an extra "off" block above the new edge does no harm, and the objective is met`, async () => {
    const edit = also(offAbove(">=", "80"));
    assert.equal(await settles(edit), e.value);
    assert.ok(ticked(edit));
  });

  test(`${e.id}: an extra "off" block at the old edge keeps the part off, and the objective is not met`, async () => {
    for (const op of [">", ">="]) {
      const edit = also(offAbove(op, e.from));
      assert.equal(await settles(edit), 0, op);
      assert.ok(!ticked(edit), `${op}: ticked although the part stays off`);
    }
  });

  const when = (a, op, b, ...body) => ({ type: "if_compare", params: { a, op, b }, body });
  const set = (value, part = e.part) => ({ type: "set_part", params: { part, value } });

  // Each of these leaves the part off at `reading`, in the simulator too.
  const broken = {
    "the pair drives another part": (b) => { for (const i of [e.on, e.off]) b[i].body[0].params.part = "other1"; },
    "the part is set from a variable that was never set": (b) => { b[e.on].body[0].params.value = "power"; },
    "the pair sits under a condition that is never true": (b) => { b.push(when("never", "==", "1", ...b.splice(e.on, 2))); },
    "a later write in the same block sets it off": (b) => { b[e.on].body.push(set("0")); },
    "an extra < block sets it off": (b) => { b.splice(e.off + 1, 0, when(e.name, "<", String(e.reading + 1), set("0"))); },
    "an extra <= block sets it off": (b) => { b.splice(e.off + 1, 0, when(e.name, "<=", String(e.reading), set("0"))); },
    "an extra == block sets it off": (b) => { b.splice(e.off + 1, 0, when(e.name, "==", String(e.reading), set("0"))); },
  };
  for (const [why, edit] of Object.entries(broken)) {
    test(`${e.id}: not met when ${why}`, async () => {
      if (!why.includes("another part")) assert.equal(await settles(also(edit)), 0);
      assert.ok(!ticked(also(edit)));
    });
  }

  test(`${e.id}: not met when the part keeps its old state at the edge itself`, () => {
    assert.ok(!ticked(also((b) => { b[e.off].params.op = ">"; })), "< and >");
    // Both inclusive: the second block decides, whatever the reading was before.
    assert.ok(ticked(also((b) => { b[e.on].params.op = "<="; })), "<= and >=");
  });

  test(`${e.id}: programs that do the same in another way meet the objective`, async () => {
    const same = {
      "value from a variable": (b) => { b[e.on].body[0].params.value = "power"; b.unshift({ type: "set_var", params: { var: "power", value: String(e.value) } }); },
      "under a condition that is always true": (b) => { b.push(when("never", "==", "0", ...b.splice(e.on, 2))); },
      "off first, then on below the edge": (b) => { b.splice(e.on, 2, set("0"), when(e.name, "<", e.edge, set(String(e.value)))); },
      "off then on in one block": (b) => { b[e.on].body.unshift(set("0")); },
      "edge in a variable": (b) => { for (const i of [e.on, e.off]) b[i].params.b = "edge"; b.unshift({ type: "set_var", params: { var: "edge", value: e.edge } }); },
    };
    for (const [why, edit] of Object.entries(same)) {
      assert.equal(await settles(also(edit)), e.value, why);
      assert.ok(ticked(also(edit)), why);
    }
  });

  // Judged at every reading the sensor can give, not only near the edge.
  const [min, max] = PART_TYPES[mission(e.id).hardware(BOARD_PROFILES.pico).find((h) => h.id === e.sensor).type].sim;
  test(`${e.id}: the whole range of the sensor counts, and nothing outside it`, () => {
    const on = String(e.value);
    assert.ok(!ticked(also((b) => { b.splice(e.off + 1, 0, when(e.name, ">", String(max - 5), set(on))); })), "on again near the top");
    assert.ok(!ticked(also((b) => { b.splice(e.off + 1, 0, when(e.name, "==", String(Number(e.edge) + 7), set(on))); })), "on at one reading above the edge");
    assert.ok(!ticked(also((b) => { b.splice(e.off + 1, 0, when(e.name, "==", String(min), set("0"))); })), "off at the lowest reading");
    assert.ok(ticked(also((b) => { b.splice(e.off + 1, 0, when(e.name, "<", String(min), set("0"))); })), "off below the lowest reading");
    assert.ok(ticked(also((b) => { b.splice(e.off + 1, 0, when(e.name, ">", String(max), set(on))); })), "on above the highest reading");
  });

  const wait = (seconds) => ({ type: "wait", params: { seconds } });
  test(`${e.id}: a part that pulses below the edge meets the objective`, () => {
    const pulse = (b) => { b[e.on].body = [set(String(e.value)), wait(0.1), set("0"), wait(0.1)]; };
    assert.ok(ticked(also(pulse)), "< and >=");
    assert.ok(ticked(also((b) => { pulse(b); b[e.on].params.op = "<="; b[e.off].params.op = ">"; })), "<= and >");
  });

  test(`${e.id}: a long but ordinary loop still meets the objective`, () => {
    const sweep = { type: "repeat", params: { times: 120 }, body: [{ type: "change_var", params: { var: "sweep", by: "1.5" } }, { type: "print_value", params: { value: "sweep" } }, wait(0.02)] };
    assert.ok(ticked(also((b) => { b.unshift({ type: "set_var", params: { var: "sweep", value: "0" } }, sweep); })));
  });

  test(`${e.id}: a servo sweep of one degree at a time, there and back, still meets the objective`, () => {
    const turn = (by) => ({ type: "repeat", params: { times: 180 }, body: [{ type: "change_var", params: { var: "turn", by } }, { type: "print_value", params: { value: "turn" } }, wait(0.02)] });
    assert.ok(ticked(also((b) => { b.splice(0, e.on - 1, { type: "set_var", params: { var: "turn", value: "0" } }, turn("1"), turn("-1")); })), "in place of the mission's own sweep");
    assert.ok(ticked(also((b) => { const rest = b.splice(0).slice(e.on - 1); b.push({ type: "set_var", params: { var: "turn", value: "0" } }, { ...turn("1"), body: [turn("1").body[0], ...rest] }); })), "with the rest of the loop inside it");
  });

  test(`${e.id}: a renamed output still counts, a second one of its type does not`, () => {
    const type = mission(e.id).hardware(BOARD_PROFILES.pico).find((h) => h.id === e.part).type;
    const rename = also((b) => { for (const i of [e.on, e.off]) b[i].body[0].params.part = "mine"; });
    assert.ok(ticked(rename, [{ id: e.sensor }, { id: "mine", type }]), "renamed");
    assert.ok(!ticked(rename, [{ id: e.sensor }, { id: e.part, type }, { id: "mine", type }]), "a second part");
  });

  test(`${e.id}: a program with no loop, or a very long one, is not met and does not hang`, () => {
    assert.ok(!ticked((blocks) => { blocks.length = 0; }));
    assert.ok(!ticked(also((b) => { b.push({ type: "repeat", params: { times: 100000 }, body: [{ type: "repeat", params: { times: 100000 }, body: [] }] }); })));
    assert.ok(!ticked(also((b) => { b.push({ type: "forever", params: {}, body: [] }); })), "stuck in an empty inner loop");
  });

  if (e.id === "radar") {
    test("radar: an \"off\" block for another part does not count, at any edge", async () => {
      for (const b of ["80", e.from]) {
        const edit = also(offAbove(">", b, "servo1"));
        assert.equal(await settles(edit), e.value, b);
        assert.ok(ticked(edit), b);
      }
    });
  }
}

test("objectives cannot be ticked by an edit that breaks the program", () => {
  const all = new Set(["ran", "saved", "exported", "pressed", "analog"]);
  const done = (id, edit) => {
    const m = mission(id);
    const blocks = structuredClone(m.build());
    edit(blocks);
    const flat = [];
    const walk = (list) => list.forEach((b) => { flat.push(b); walk(b.body || []); });
    walk(blocks);
    return m.objectives.filter((o) => o.check({ project: { models: [], blocks }, events: all, blocks: flat })).map((o) => o.id);
  };
  // Thermometer: "hot" must be 25 everywhere, and both edges must still follow it.
  assert.ok(done("thermometer", (b) => { b[1].params.value = "25"; }).includes("hot-at-25"));
  assert.ok(!done("thermometer", (b) => { b[7].body[4].params.b = "25"; }).includes("hot-at-25"), "only the hot edge moved, as a number");
  assert.ok(!done("thermometer", (b) => { b[1].params.value = "25"; b[7].body[4].params.b = "30"; }).includes("hot-at-25"), "hot edge left at 30");
  assert.ok(!done("thermometer", (b) => { b[1].params.value = "25"; b[4].params.value = "30"; }).includes("hot-at-25"), "margin left at 30");
  assert.ok(!done("thermometer", (b) => { b[1].params.value = "25"; b[7].body.unshift({ type: "set_var", params: { var: "hot", value: "30" } }); }).includes("hot-at-25"), "set back to 30 in the loop");
  assert.ok(done("thermometer", (b) => { b[1].params.value = "25.0"; }).includes("hot-at-25"), "25.0 is 25");
  const change = (v, by) => ({ type: "change_var", params: { var: v, by } });
  assert.ok(!done("thermometer", (b) => { b[1].params.value = "25"; b.splice(2, 0, change("hot", "5")); }).includes("hot-at-25"), "hot changed back up");
  assert.ok(!done("thermometer", (b) => { b[1].params.value = "25"; b.splice(5, 1); }).includes("hot-at-25"), "margin removed");
  assert.ok(!done("thermometer", (b) => { b[1].params.value = "25"; b[5].params.by = "10"; }).includes("hot-at-25"), "margin above the edge");
  assert.ok(!done("thermometer", (b) => { b[1].params.value = "25"; b.splice(5, 0, b.splice(1, 1)[0]); }).includes("hot-at-25"), "hot set after the margin");
  assert.ok(!done("thermometer", (b) => { b[1].params.value = "25"; b.splice(7, 0, b[7].body.splice(4, 1)[0]); }).includes("hot-at-25"), "hot test outside the loop");
  assert.ok(!done("thermometer", (b) => { b[1].params.value = "25"; b[2].params.value = "16"; }).includes("hot-at-25"), "cold margin broken");
  const readInto = (into) => ({ type: "read", params: { part: "temp1", into } });
  assert.ok(!done("thermometer", (b) => { b[1].params.value = "25"; b[7].body.unshift(readInto("hot")); }).includes("hot-at-25"), "hot read from a sensor in the loop");
  assert.ok(!done("thermometer", (b) => { b[1].params.value = "25"; b.splice(6, 0, readInto("cooler")); }).includes("hot-at-25"), "margin read from a sensor in setup");
  assert.ok(!done("thermometer", (b) => { b[1].params.value = "25"; b[0].params.value = "40"; }).includes("hot-at-25"), "cold above hot");
  // Motion alarm: 440 Hz must be the alarm itself, inside the motion branch.
  assert.ok(!done("motion-alarm", (b) => { b[1].body[2].body[0].params.value = "440"; }).includes("pitch"), "quiet branch at 440");
  assert.ok(!done("motion-alarm", (b) => { b[1].body[1].body[0].params.value = "0"; b[1].body[2].body[0].params.value = "440"; }).includes("pitch"), "alarm inverted");
  assert.ok(done("motion-alarm", (b) => { b[1].body[1].body[0].params.value = "440"; }).includes("pitch"));
  // Programs that would not sound at 440 Hz when someone walks past.
  const siren = (v) => ({ type: "set_part", params: { part: "siren1", value: v } });
  const wrong = {
    "440 then 880": (b) => { b[1].body[1].body[0].params.value = "440"; b[1].body[1].body.splice(1, 0, siren("880")); },
    "quiet branch ends at 440": (b) => { b[1].body[1].body[0].params.value = "440"; b[1].body[2].body.push(siren("440")); },
    "alarm branch moved out of the loop": (b) => { b[1].body[1].body[0].params.value = "440"; b.push(b[1].body.splice(1, 1)[0]); },
    "alarm branch nested in the quiet one": (b) => { b[1].body[1].body[0].params.value = "440"; b[1].body[2].body.push(b[1].body.splice(1, 1)[0]); },
    "sensor never read": (b) => { b[1].body[1].body[0].params.value = "440"; b[1].body.splice(0, 1); },
    "an extra siren write in the loop": (b) => { b[1].body[1].body[0].params.value = "440"; b[1].body.push(siren("880")); },
  };
  for (const [why, edit] of Object.entries(wrong)) assert.ok(!done("motion-alarm", edit).includes("pitch"), why);
  // Harmless setup before the loop, or an empty loop first, still count.
  const fine = {
    "siren off at start-up": (b) => { b[1].body[1].body[0].params.value = "440"; b.unshift(siren("0")); },
    "an empty loop first": (b) => { b[1].body[1].body[0].params.value = "440"; b.unshift({ type: "forever", params: {}, body: [] }); },
  };
  for (const [why, edit] of Object.entries(fine)) assert.ok(done("motion-alarm", edit).includes("pitch"), why);
});
