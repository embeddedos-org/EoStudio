// Missions: starter projects with objectives. Each is original EmbeddedOS
// content under the repository's MIT licence, so every one may be opened,
// remixed and exported.
//
// An objective's `check` receives { project, events, blocks } where `blocks`
// is every block in the program, nested ones included, and `events` holds
// what happened while the mission was open: ran (on the virtual or a real
// board), saved, exported, pressed (a virtual button) and analog (the knob).

import { makeBlock } from "./core.js";
import { BOARD_PROFILES, PART_TYPES, autoPins } from "./hw.js";

// Parts for a mission on the chosen board: fixed names, pins picked from the
// board's free pins with the right capability. Null if the board lacks them.
function kit(profile, parts) {
  const hw = [];
  for (const [id, type] of parts) {
    const pins = autoPins(type, profile, hw);
    if (!pins) return null;
    hw.push({ id, type, pins });
  }
  return hw;
}

const ran = {
  id: "ran",
  text: "Press Run: on the virtual board or a real one",
  check: ({ events }) => events.has("ran"),
};
const kept = {
  id: "kept",
  text: "Save it to your board, or export it",
  check: ({ events }) => events.has("saved") || events.has("exported"),
};
const exported = {
  id: "exported",
  text: "Export the project for desktop EoStudio",
  check: ({ events }) => events.has("exported"),
};

// Runs the program without a board and tells whether `output` was on while the
// sensor gave `reading`, after it had settled on `before`: a set holding true,
// false or both. The rules are those of sim.js. Other inputs are left alone:
// buttons up, other sensors at 0, no AI answer. Null if the program has no
// "repeat forever", or does too much work per pass to follow here.
const PASSES = 14; // one more than the 13 steps of Radar's sweep
const MAX_STEPS = 2000000; // for all the readings of one check together
function outputAt(blocks, { sensor, output }, before, reading, budget) {
  const vars = new Map();
  const value = (v) => (typeof v === "number" || /^-?\d/.test(v) ? Number(v) : vars.has(v) ? vars.get(v) : 0);
  let on = false;
  let pass = 0;
  let settled = null; // the state after the pass before, within the same phase
  const waited = new Set(); // what the output was during the waits
  const between = new Set(); // what it was at the end of each pass
  const done = {};
  const run = (list) => {
    for (const b of list) {
      if ((budget.steps -= 1) < 0) throw done;
      const p = b.params;
      if (b.type === "forever") {
        for (;;) {
          run(b.body);
          budget.steps -= 1;
          if (pass >= 2 * PASSES) between.add(on);
          // A pass that ends in the state it began with repeats for ever, so
          // go straight to the next phase.
          const state = JSON.stringify([on, ...vars]);
          pass = state === settled ? (Math.floor(pass / PASSES) + 1) * PASSES : pass + 1;
          settled = pass % PASSES === 0 ? null : state;
          if (pass === 3 * PASSES || budget.steps < 0) throw done;
        }
      } else if (b.type === "repeat") {
        for (let i = 0; i < p.times; i += 1) {
          if ((budget.steps -= 1) < 0) throw done;
          run(b.body);
        }
      } else if (b.type === "if_compare") {
        const x = value(p.a);
        const y = value(p.b);
        if ({ "<": x < y, "<=": x <= y, ">": x > y, ">=": x >= y, "==": x === y, "!=": x !== y }[p.op]) run(b.body);
      } else if (b.type === "if_button") {
        if (p.state !== "pressed") run(b.body);
      } else if (b.type === "set_var") vars.set(p.var, value(p.value));
      else if (b.type === "change_var") vars.set(p.var, value(p.var) + value(p.by));
      else if (b.type === "read") vars.set(p.into, p.part !== sensor ? 0 : pass < PASSES ? before : reading);
      else if (b.type === "read_imu") vars.set(p.into, 0);
      else if (b.type === "classify") vars.set(p.into, NaN);
      else if (b.type === "set_part" && p.part === output) on = value(p.value) > 0;
      else if (b.type === "wait" && p.seconds > 0 && pass >= 2 * PASSES) waited.add(on);
    }
  };
  try {
    run(blocks);
  } catch (err) {
    if (err !== done) throw err;
  }
  if (pass < 3 * PASSES) return null;
  // Without a wait in the loop, the end of the pass is all there is to see.
  return waited.size ? waited : between;
}

// True if the program has the output on at readings below `edge` and off at
// readings above it, whatever the reading was before. At the edge itself either
// will do, as long as it does not depend on the reading before. `range` is what
// the sensor can give, `step` its smallest step, `from` the edge the mission
// starts with.
function switchesAt(blocks, parts, { from, edge, step, range: [min, max] }, budget) {
  // What a program does changes only at the numbers written in it, so try those,
  // the readings next to them, and an even spread over the range.
  const marks = [from, edge];
  const collect = (list) => {
    for (const b of list) {
      for (const v of [b.params.a, b.params.b, b.params.value, b.params.by]) if (/^-?\d/.test(v)) marks.push(Number(v));
      if (b.body) collect(b.body);
    }
  };
  collect(blocks);
  const readings = new Set([min, max]);
  for (let i = 1; i < 10; i += 1) readings.add(Math.round(min + ((max - min) * i) / 10));
  for (const m of marks) {
    for (const v of [m - step, m, m + step]) {
      const r = Math.round(v / step) / Math.round(1 / step);
      if (r >= min && r <= max) readings.add(r);
    }
  }
  return [...readings].every((v) => {
    const [low, high] = [min, max].map((before) => outputAt(blocks, parts, before, v, budget));
    if (!low || !high) return false;
    if (v < edge) return low.has(true) && high.has(true);
    if (v > edge) return !low.has(true) && !high.has(true);
    return low.size === high.size && low.has(true) === high.has(true);
  });
}

// The part a mission placed under `id`. If the player renamed it, any part of
// that type may stand in for it.
function partIds(project, id, type) {
  const hardware = project.hardware || [];
  const others = hardware.filter((h) => h.type === type).map((h) => h.id);
  return hardware.some((h) => h.id === id) || others.length === 0 ? [id] : others;
}

// switchesAt for a mission's own sensor and output, each given as [id, type].
// Objectives are checked at every move of a slider, so the last answer is kept
// until the program or its parts change.
let lastCheck = {};
function missionSwitchesAt(project, sensor, output, edges) {
  const key = JSON.stringify([sensor, output, edges, project.blocks, project.hardware]);
  if (lastCheck.key !== key) {
    const range = PART_TYPES[sensor[1]].sim;
    const budget = { steps: MAX_STEPS };
    const met = partIds(project, ...sensor).some((s) =>
      partIds(project, ...output).some((o) => switchesAt(project.blocks, { sensor: s, output: o }, { ...edges, range }, budget)),
    );
    lastCheck = { key, met };
  }
  return lastCheck.met;
}

export const STARTERS = [
  {
    id: "blink",
    title: "Blink",
    badge: "First Light",
    color: "amber",
    summary: "Flash the on-board LED. The first program on any board.",
    needs: "Just the board.",
    objectives: [
      ran,
      {
        id: "faster",
        text: "Make it blink faster: set wait below 0.5 s",
        check: ({ blocks }) => blocks.some((b) => b.type === "wait" && b.params.seconds < 0.5),
      },
      kept,
    ],
    build: () => {
      const loop = makeBlock("forever");
      loop.body.push(makeBlock("toggle_pin", { pin: "LED" }), makeBlock("wait", { seconds: 0.5 }));
      return [loop];
    },
  },
  {
    id: "countdown",
    title: "Countdown",
    badge: "Loop Master",
    color: "purple",
    summary: "Blink a few times, then say hello. Learn repeat and print.",
    needs: "Just the board.",
    objectives: [
      ran,
      {
        id: "five",
        text: "Change repeat to count 5 times",
        check: ({ blocks }) => blocks.some((b) => b.type === "repeat" && b.params.times === 5),
      },
      {
        id: "message",
        text: "Print your own message instead of the default",
        check: ({ blocks }) =>
          blocks.some((b) => b.type === "print" && b.params.text.trim() && b.params.text !== "Hello from EoStudio"),
      },
      exported,
    ],
    build: () => {
      const rep = makeBlock("repeat", { times: 3 });
      rep.body.push(
        makeBlock("set_pin", { pin: "LED", value: "on" }),
        makeBlock("wait", { seconds: 0.3 }),
        makeBlock("set_pin", { pin: "LED", value: "off" }),
        makeBlock("wait", { seconds: 0.3 }),
      );
      return [rep, makeBlock("print", { text: "Hello from EoStudio" })];
    },
  },
  {
    id: "button-light",
    title: "Button light",
    badge: "Reflexes",
    color: "teal",
    summary: "Light the LED while a button is held down.",
    needs: "A push button between GP15 and GND.",
    objectives: [
      ran,
      {
        id: "press",
        text: "Press the button on the virtual board while it runs",
        check: ({ events }) => events.has("pressed"),
      },
      {
        id: "say-pressed",
        text: "Add a print block inside “if button pressed”",
        check: ({ blocks }) =>
          blocks.some(
            (b) => b.type === "if_button" && b.params.state === "pressed" && b.body.some((c) => c.type === "print"),
          ),
      },
      kept,
    ],
    build: () => {
      const loop = makeBlock("forever");
      const pressed = makeBlock("if_button", { pin: "GP15", state: "pressed" });
      pressed.body.push(makeBlock("set_pin", { pin: "LED", value: "on" }));
      const released = makeBlock("if_button", { pin: "GP15", state: "released" });
      released.body.push(makeBlock("set_pin", { pin: "LED", value: "off" }));
      loop.body.push(pressed, released, makeBlock("wait", { seconds: 0.02 }));
      return [loop];
    },
  },
  {
    id: "light-meter",
    title: "Sensor reader",
    badge: "Data Scout",
    color: "green",
    summary: "Print an analog reading and watch it change in the console.",
    needs: "A potentiometer or light sensor on GP26.",
    objectives: [
      ran,
      {
        id: "turn",
        text: "Turn the sensor knob while it runs",
        check: ({ events }) => events.has("analog"),
      },
      {
        id: "quick",
        text: "Read 4 times a second: wait 0.25 s or less",
        check: ({ blocks }) => blocks.some((b) => b.type === "wait" && b.params.seconds <= 0.25),
      },
      exported,
    ],
    build: () => {
      const loop = makeBlock("forever");
      loop.body.push(makeBlock("print_analog", { pin: "GP26" }), makeBlock("wait", { seconds: 0.5 }));
      return [loop];
    },
  },
  {
    id: "fade",
    title: "Fade",
    badge: "Dimmer Switch",
    color: "amber",
    summary: "Step an LED through brightness levels with PWM.",
    needs: "An LED and 330 Ω resistor on GP15.",
    objectives: [
      ran,
      {
        id: "six-steps",
        text: "Add a sixth brightness step",
        check: ({ blocks }) => blocks.filter((b) => b.type === "pwm").length >= 6,
      },
      kept,
    ],
    build: () => {
      const loop = makeBlock("forever");
      for (const percent of [0, 25, 50, 75, 100]) {
        loop.body.push(makeBlock("pwm", { pin: "GP15", percent }), makeBlock("wait", { seconds: 0.2 }));
      }
      return [loop];
    },
  },
  {
    id: "night-light",
    title: "Night light",
    badge: "Light Keeper",
    color: "teal",
    summary: "A light sensor switches a lamp on when it gets dark. Your first sensor-to-actuator loop.",
    needs: "A light sensor (LDR) and an LED. Any board.",
    objectives: [
      ran,
      {
        id: "dark",
        text: "Make it dark: drag the light sensor down while it runs",
        check: ({ events }) => events.has("analog"),
      },
      {
        id: "threshold",
        text: "Make it switch on sooner: change 30 to 50 in both “if level” blocks",
        check: ({ project }) => missionSwitchesAt(project, ["light1", "light"], ["lamp1", "led"], { from: 30, edge: 50, step: 1 }),
      },
      kept,
    ],
    hardware: (profile = BOARD_PROFILES.pico) => kit(profile, [["light1", "light"], ["lamp1", "led"]]),
    build: () => {
      const loop = makeBlock("forever");
      const dark = makeBlock("if_compare", { a: "level", op: "<", b: "30" });
      dark.body.push(makeBlock("set_part", { part: "lamp1", value: "100" }));
      const bright = makeBlock("if_compare", { a: "level", op: ">=", b: "30" });
      bright.body.push(makeBlock("set_part", { part: "lamp1", value: "0" }));
      loop.body.push(makeBlock("read", { part: "light1", into: "level" }), dark, bright, makeBlock("wait", { seconds: 0.1 }));
      return [loop];
    },
  },
  {
    id: "radar",
    title: "Radar",
    badge: "Sentinel",
    color: "purple",
    summary: "A servo sweeps an ultrasonic sensor and a buzzer sounds when something comes close.",
    needs: "An ultrasonic sensor, a servo and a buzzer. Any board.",
    objectives: [
      ran,
      {
        id: "obstacle",
        text: "Bring an obstacle close: drag the distance down while it runs",
        check: ({ events }) => events.has("analog"),
      },
      {
        id: "range",
        text: "Widen the alarm zone to 30 cm: change 20 to 30 in both “if cm” blocks",
        check: ({ project }) => missionSwitchesAt(project, ["sonar1", "distance"], ["beeper1", "buzzer"], { from: 20, edge: 30, step: 0.1 }),
      },
      kept,
    ],
    hardware: (profile = BOARD_PROFILES.pico) => kit(profile, [["sonar1", "distance"], ["servo1", "servo"], ["beeper1", "buzzer"]]),
    build: () => {
      const loop = makeBlock("forever");
      const wrap = makeBlock("if_compare", { a: "angle", op: ">", b: "180" });
      wrap.body.push(makeBlock("set_var", { var: "angle", value: "0" }));
      const near = makeBlock("if_compare", { a: "cm", op: "<", b: "20" });
      near.body.push(makeBlock("set_part", { part: "beeper1", value: "880" }));
      const far = makeBlock("if_compare", { a: "cm", op: ">=", b: "20" });
      far.body.push(makeBlock("set_part", { part: "beeper1", value: "0" }));
      loop.body.push(
        makeBlock("change_var", { var: "angle", by: "15" }),
        wrap,
        makeBlock("set_part", { part: "servo1", value: "angle" }),
        makeBlock("read", { part: "sonar1", into: "cm" }),
        near,
        far,
        makeBlock("wait", { seconds: 0.15 }),
      );
      return [loop];
    },
  },
  {
    id: "teach-room",
    title: "Teach the room",
    badge: "AI Trainer",
    color: "green",
    summary: "Physical AI: teach the board what “comfy”, “too hot” and “too dark” feel like, then let it run a fan and a lamp.",
    needs: "A light sensor, a temperature sensor, a DC motor (fan) and an LED. Any board.",
    objectives: [
      {
        id: "taught",
        text: "Teach it: record 3 examples of every label (AI tab)",
        check: ({ project }) => (project.models || []).some((m) => m.labels.every((l) => m.examples.filter((e) => e.label === l).length >= 3)),
      },
      ran,
      {
        id: "decide",
        text: "Change the room while it runs and watch it decide",
        check: ({ events }) => events.has("analog"),
      },
      kept,
    ],
    hardware: (profile = BOARD_PROFILES.pico) =>
      kit(profile, [
        ["light1", "light"],
        ["temp1", "temperature"],
        ["fan1", "motor"],
        ["lamp1", "led"],
      ]),
    models: () => [{ name: "room", inputs: ["light", "temp"], labels: ["comfy", "too hot", "too dark"], examples: [] }],
    build: () => {
      const loop = makeBlock("forever");
      const hot = makeBlock("if_label", { var: "feel", label: "too hot" });
      hot.body.push(makeBlock("set_part", { part: "fan1", value: "80" }));
      const notHot = makeBlock("if_label", { var: "feel", label: "comfy" });
      notHot.body.push(makeBlock("set_part", { part: "fan1", value: "0" }), makeBlock("set_part", { part: "lamp1", value: "0" }));
      const dark = makeBlock("if_label", { var: "feel", label: "too dark" });
      dark.body.push(makeBlock("set_part", { part: "lamp1", value: "100" }));
      loop.body.push(
        makeBlock("read", { part: "light1", into: "light" }),
        makeBlock("read", { part: "temp1", into: "temp" }),
        makeBlock("classify", { model: "room", into: "feel" }),
        makeBlock("print_value", { value: "feel" }),
        hot,
        notHot,
        dark,
        makeBlock("wait", { seconds: 0.3 }),
      );
      return [loop];
    },
  },
  {
    id: "tilt-display",
    title: "Tilt display",
    badge: "Gyro Pilot",
    color: "purple",
    summary: "Drivers in action: an IMU over I2C measures tilt, an OLED shows it, an RGB strip glows by direction.",
    needs: "An MPU-6050 IMU and an SSD1306 OLED (I2C), and a NeoPixel strip. Any board.",
    objectives: [
      ran,
      {
        id: "tilt",
        text: "Tilt the board: move the IMU sliders while it runs",
        check: ({ events }) => events.has("analog"),
      },
      {
        id: "words",
        text: "Show your own words on the display",
        check: ({ blocks }) => blocks.some((b) => b.type === "show_text" && !/^(Roll|Pitch) \{/.test(b.params.text)),
      },
      kept,
    ],
    hardware: (profile = BOARD_PROFILES.pico) =>
      kit(profile, [
        ["imu1", "imu"],
        ["screen1", "oled"],
        ["strip1", "neopixel"],
      ]),
    build: () => {
      const loop = makeBlock("forever");
      const right = makeBlock("if_compare", { a: "roll", op: ">", b: "20" });
      right.body.push(makeBlock("pixels_fill", { part: "strip1", r: "255", g: "60", b: "0" }));
      const left = makeBlock("if_compare", { a: "roll", op: "<", b: "-20" });
      left.body.push(makeBlock("pixels_fill", { part: "strip1", r: "0", g: "120", b: "255" }));
      // Level: -20 < roll < 20.
      const level = makeBlock("if_compare", { a: "roll", op: ">", b: "-20" });
      const under = makeBlock("if_compare", { a: "roll", op: "<", b: "20" });
      under.body.push(makeBlock("pixels_fill", { part: "strip1", r: "0", g: "255", b: "80" }));
      level.body.push(under);
      loop.body.push(
        makeBlock("read_imu", { part: "imu1", axis: "roll", into: "roll" }),
        makeBlock("read_imu", { part: "imu1", axis: "pitch", into: "pitch" }),
        makeBlock("show_text", { part: "screen1", line: 0, text: "Roll {roll}" }),
        makeBlock("show_text", { part: "screen1", line: 1, text: "Pitch {pitch}" }),
        level,
        right,
        left,
        makeBlock("wait", { seconds: 0.1 }),
      );
      return [loop];
    },
  },
  {
    id: "motion-alarm",
    title: "Motion alarm",
    badge: "Guardian",
    color: "amber",
    summary: "A motion sensor guards the room: a buzzer and a warning light come on when someone walks past, for as long as the sensor holds its output.",
    needs: "A PIR sensor (5 V power; give it a minute to settle), a passive buzzer and an LED. Any board.",
    objectives: [
      ran,
      {
        id: "intruder",
        text: "Walk past it: switch the virtual motion sensor on while it runs",
        check: ({ events }) => events.has("analog"),
      },
      {
        id: "pitch",
        text: "Make the alarm lower: set the buzzer to 440 Hz",
        // Judged on the program's shape, so only a working alarm at 440 Hz
        // counts: in the main loop, the sensor is read, the motion branch's
        // last siren write is 440, the quiet branch's is 0, and nothing
        // else sets the siren.
        check: ({ project }) => {
          const isSiren = (b) => b.type === "set_part" && b.params?.part === "siren1";
          const lastSiren = (list) => (list || []).filter(isSiren).at(-1)?.params.value;
          const branchIn = (body, v) => (body || []).find((b) => b.type === "if_compare" && b.params?.a === "motion" && b.params.op === "==" && b.params.b === v);
          // The loop that does the work (an empty one before it is ignored).
          const loop = (project.blocks || []).find((b) => b.type === "forever" && branchIn(b.body, "1"));
          if (!loop) return false;
          const body = loop.body || [];
          const branch = (v) => branchIn(body, v);
          const on = branch("1");
          const off = branch("0");
          const reads = body.some((b) => b.type === "read" && b.params?.part === "pir1" && b.params.into === "motion");
          let sirens = 0;
          const walk = (list) => (list || []).forEach((b) => {
            if (isSiren(b)) sirens += 1;
            walk(b.body);
          });
          // Writes outside the loop run once at most (setup), so only the loop counts.
          walk(body);
          const expected = (on?.body || []).filter(isSiren).length + (off?.body || []).filter(isSiren).length;
          return Boolean(on && off && reads) && lastSiren(on.body) === "440" && lastSiren(off.body) === "0" && sirens === expected;
        },
      },
      kept,
    ],
    hardware: (profile = BOARD_PROFILES.pico) =>
      kit(profile, [
        ["pir1", "pir"],
        ["siren1", "buzzer"],
        ["warn1", "led"],
      ]),
    build: () => {
      const loop = makeBlock("forever");
      const seen = makeBlock("if_compare", { a: "motion", op: "==", b: "1" });
      seen.body.push(makeBlock("set_part", { part: "siren1", value: "880" }), makeBlock("set_part", { part: "warn1", value: "100" }));
      const quiet = makeBlock("if_compare", { a: "motion", op: "==", b: "0" });
      quiet.body.push(makeBlock("set_part", { part: "siren1", value: "0" }), makeBlock("set_part", { part: "warn1", value: "0" }));
      // Print once when motion starts, not on every pass.
      const started = makeBlock("if_compare", { a: "motion", op: ">", b: "was" });
      started.body.push(makeBlock("print", { text: "Motion!" }));
      loop.body.push(makeBlock("read", { part: "pir1", into: "motion" }), seen, quiet, started, makeBlock("set_var", { var: "was", value: "motion" }), makeBlock("wait", { seconds: 0.2 }));
      return [makeBlock("set_var", { var: "was", value: "0" }), loop];
    },
  },
  {
    id: "thermometer",
    title: "Thermometer",
    badge: "Weather Station",
    color: "teal",
    summary: "Read a temperature sensor, show it on a screen, and colour an RGB strip blue, green or red, without flickering at the edges.",
    needs: "A TMP36 temperature sensor, an SSD1306 OLED (I2C) and a NeoPixel strip. Any board.",
    objectives: [
      ran,
      {
        id: "warm",
        text: "Warm it up: move the virtual temperature while it runs",
        check: ({ events }) => events.has("analog"),
      },
      {
        id: "hot-at-25",
        text: "Make it call 25 °C hot: change “let hot” from 30 to 25",
        // Works out the edges the setup blocks (before the loop) leave, so
        // the tick means the program really calls 25 °C hot with its 1 °C
        // margins intact, however the blocks were edited.
        check: ({ project }) => {
          const top = project.blocks;
          const at = top.findIndex((b) => b.type === "forever");
          if (at < 0) return false;
          const edges = ["cold", "hot", "warmer", "cooler"];
          // A block that stores into an edge (read, classify, ...) other than
          // let/change would make the edge something the setup cannot know.
          const storesEdge = (b) => edges.includes(b.params?.into);
          const vars = new Map();
          const num = (v) => (vars.has(v) ? vars.get(v) : Number(v));
          for (const b of top.slice(0, at)) {
            if (b.body || storesEdge(b)) return false;
            if (b.type === "set_var") vars.set(b.params.var, num(b.params.value));
            if (b.type === "change_var") vars.set(b.params.var, num(b.params.var) + num(b.params.by));
          }
          const loop = [];
          const walk = (list) => list.forEach((b) => (loop.push(b), walk(b.body || [])));
          walk(top[at].body);
          const has = (op, b) => loop.some((x) => x.type === "if_compare" && x.params.a === "temp" && x.params.op === op && x.params.b === b);
          return (
            vars.get("hot") === 25 &&
            vars.get("cooler") === 24 &&
            vars.get("warmer") === vars.get("cold") + 1 &&
            vars.get("warmer") < vars.get("cooler") &&
            !loop.some((x) => storesEdge(x) || (["set_var", "change_var"].includes(x.type) && edges.includes(x.params.var))) &&
            has("<", "cold") &&
            has(">", "hot") &&
            has(">=", "warmer") &&
            has("<=", "cooler")
          );
        },
      },
      kept,
    ],
    hardware: (profile = BOARD_PROFILES.pico) =>
      kit(profile, [
        ["temp1", "temperature"],
        ["screen1", "oled"],
        ["strip1", "neopixel"],
      ]),
    build: () => {
      const let_ = (name, value) => makeBlock("set_var", { var: name, value });
      const when = (a, op, b, ...body) => {
        const block = makeBlock("if_compare", { a, op, b });
        block.body.push(...body);
        return block;
      };
      const band = (n, r, g, b, text) => when("band", "==", n, makeBlock("pixels_fill", { part: "strip1", r, g, b }), makeBlock("show_text", { part: "screen1", line: 2, text }));
      const loop = makeBlock("forever");
      loop.body.push(
        makeBlock("read", { part: "temp1", into: "temp" }),
        makeBlock("show_text", { part: "screen1", line: 0, text: "Temperature" }),
        makeBlock("show_text", { part: "screen1", line: 1, text: "{temp} C" }),
        when("temp", "<", "cold", let_("band", "0")),
        when("temp", ">", "hot", let_("band", "2")),
        // Cold and Hot are left only 1 °C past their edge, so a reading
        // that wobbles across an edge does not flicker between two colours.
        when("band", "==", "0", when("temp", ">=", "warmer", let_("band", "1"))),
        when("band", "==", "2", when("temp", "<=", "cooler", let_("band", "1"))),
        band("0", "0", "90", "255", "Cold"),
        band("1", "0", "220", "90", "Comfy"),
        band("2", "255", "40", "0", "Hot"),
        makeBlock("wait", { seconds: 0.5 }),
      );
      // band: 0 Cold (below cold), 1 Comfy, 2 Hot (above hot).
      return [
        let_("cold", "15"),
        let_("hot", "30"),
        let_("warmer", "cold"),
        makeBlock("change_var", { var: "warmer", by: "1" }),
        let_("cooler", "hot"),
        makeBlock("change_var", { var: "cooler", by: "-1" }),
        let_("band", "1"),
        loop,
      ];
    },
  },
  {
    id: "servo-dial",
    title: "Servo dial",
    badge: "Steady Hand",
    color: "purple",
    summary: "Turn a knob and a servo follows it: the basis of every robot arm and remote-control steering.",
    needs: "A potentiometer (knob) and a servo. Any board.",
    objectives: [
      ran,
      {
        id: "turn",
        text: "Turn the virtual knob while it runs and watch the servo follow",
        check: ({ events }) => events.has("analog"),
      },
      {
        id: "show-angle",
        text: "Print the angle: add “print value” with angle inside the loop",
        check: ({ blocks }) => blocks.some((b) => b.type === "print_value" && b.params.value === "angle"),
      },
      kept,
    ],
    hardware: (profile = BOARD_PROFILES.pico) =>
      kit(profile, [
        ["knob1", "potentiometer"],
        ["servo1", "servo"],
      ]),
    build: () => {
      const loop = makeBlock("forever");
      // The knob reads 0-100 %. angle = 2 x knob - 10, kept to 0-180, so
      // the middle of the knob is 90 degrees and only the last 5 % at each
      // end is past the servo's range.
      const low = makeBlock("if_compare", { a: "angle", op: "<", b: "0" });
      low.body.push(makeBlock("set_var", { var: "angle", value: "0" }));
      const high = makeBlock("if_compare", { a: "angle", op: ">", b: "180" });
      high.body.push(makeBlock("set_var", { var: "angle", value: "180" }));
      loop.body.push(
        makeBlock("read", { part: "knob1", into: "angle" }),
        makeBlock("change_var", { var: "angle", by: "angle" }),
        makeBlock("change_var", { var: "angle", by: "-10" }),
        low,
        high,
        makeBlock("set_part", { part: "servo1", value: "angle" }),
        makeBlock("wait", { seconds: 0.05 }),
      );
      return [loop];
    },
  },
  {
    id: "pixel-counter",
    title: "Pixel counter",
    badge: "Pixel Artist",
    color: "green",
    summary: "Every press of a button lights the next pixel of an RGB strip, however long you hold it. The ninth press clears the strip and starts again.",
    needs: "A button between its pin and GND (the board's pull-up does the rest) and a NeoPixel strip (8 pixels). Any board.",
    objectives: [
      ran,
      {
        id: "press",
        text: "Press the virtual button while it runs",
        check: ({ events }) => events.has("analog") || events.has("pressed"),
      },
      {
        id: "colour",
        text: "Pick your own colour for the pixels",
        check: ({ blocks }) => blocks.some((b) => b.type === "pixel_set" && !(b.params.r === "0" && b.params.g === "200" && b.params.b === "255")),
      },
      kept,
    ],
    hardware: (profile = BOARD_PROFILES.pico) =>
      kit(profile, [
        ["button1", "button"],
        ["strip1", "neopixel"],
      ]),
    build: () => {
      const loop = makeBlock("forever");
      // React to the moment of a press (press goes from 0 to 1), so holding
      // the button lights one pixel, not one per pass.
      const pressed = makeBlock("if_compare", { a: "press", op: ">", b: "was" });
      // A full strip stays lit until the next press clears it.
      const wrap = makeBlock("if_compare", { a: "count", op: ">", b: "7" });
      wrap.body.push(makeBlock("set_var", { var: "count", value: "0" }), makeBlock("pixels_fill", { part: "strip1", r: "0", g: "0", b: "0" }));
      pressed.body.push(
        wrap,
        makeBlock("pixel_set", { part: "strip1", index: "count", r: "0", g: "200", b: "255" }),
        makeBlock("change_var", { var: "count", by: "1" }),
        makeBlock("print_value", { value: "count" }),
      );
      // 50 ms between reads also rides out contact bounce.
      loop.body.push(makeBlock("read", { part: "button1", into: "press" }), pressed, makeBlock("set_var", { var: "was", value: "press" }), makeBlock("wait", { seconds: 0.05 }));
      return [
        makeBlock("set_var", { var: "count", value: "0" }),
        makeBlock("set_var", { var: "was", value: "0" }),
        makeBlock("pixels_fill", { part: "strip1", r: "0", g: "0", b: "0" }),
        loop,
      ];
    },
  },
];
