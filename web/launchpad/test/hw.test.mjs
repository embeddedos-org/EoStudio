// Run with: node --test web/launchpad/test/hw.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { fromEoStudio, generateMicroPython, makeBlock, newProject, toEoStudio } from "../js/core.js";
import { BOARD_PROFILES, PART_TYPES, autoPins, checkHardware, nextPartId, partSettings, sanitizeHardware, validateProfile } from "../js/hw.js";
import { classify, pythonModel, sanitizeModels, train } from "../js/ai.js";
import { Simulator } from "../js/sim.js";

const pico = BOARD_PROFILES.pico;
const esp32 = BOARD_PROFILES.esp32_devkitc;
const EXAMPLE = fileURLToPath(new URL("../profiles/example-board.json", import.meta.url));

test("built-in profiles are internally consistent", () => {
  for (const prof of Object.values(BOARD_PROFILES)) {
    for (const name of [...prof.layout.left, ...prof.layout.right]) assert.ok(prof.pins[name], `${prof.id}: ${name}`);
    if (prof.led) assert.ok(prof.pins[prof.led].caps.includes("out"));
    // Every usable pin has an id the generator can pass to Pin().
    for (const [name, p] of Object.entries(prof.pins)) if (p.caps.length) assert.ok(p.id !== undefined, `${prof.id}: ${name}`);
  }
});

test("ESP32 facts: input-only pins, ADC1 only, flash and REPL pins reserved", () => {
  assert.deepEqual(esp32.pins.GPIO34.caps, ["in", "adc"]);
  assert.ok(!esp32.pins.GPIO25.caps.includes("adc"), "ADC2 is not offered");
  assert.ok(esp32.pins.GPIO32.caps.includes("adc"));
  for (const n of [1, 3, 6, 7, 8, 9, 10, 11]) assert.deepEqual(esp32.pins[`GPIO${n}`].caps, []);
  assert.equal(esp32.led, null);
});

test("checkHardware reports missing pins, wrong capabilities and clashes", () => {
  const hw = sanitizeHardware([
    { id: "led1", type: "led", pins: { pin: "GP15" } },
    { id: "pot1", type: "potentiometer", pins: { pin: "GP2" } },
    { id: "btn1", type: "button", pins: { pin: "GP15" } },
    { id: "srv1", type: "servo", pins: { signal: "GP40" } },
  ]);
  const errs = checkHardware(hw, pico);
  assert.ok(errs.some((e) => /pot1: GP2 .* cannot read analog values/.test(e)));
  assert.ok(errs.some((e) => /GP15 is used by both led1 and btn1/.test(e)));
  assert.ok(errs.some((e) => /srv1: Raspberry Pi Pico has no pin GP40/.test(e)));
  const motor = sanitizeHardware([{ id: "motor1", type: "motor", pins: { speed: "GPIO34", direction: "GPIO35" } }]);
  assert.ok(checkHardware(motor, esp32).some((e) => /GPIO34 .* cannot do PWM/.test(e)), "input-only pin refused");
});

test("sanitizeHardware rejects bad parts", () => {
  assert.throws(() => sanitizeHardware([{ id: "x", type: "laser" }]), /unknown part type/);
  assert.throws(() => sanitizeHardware([{ id: "Bad Name", type: "led", pins: { pin: "GP1" } }]), /lowercase name/);
  assert.throws(() => sanitizeHardware([{ id: "led1", type: "led", pins: {} }]), /choose a pin/);
  assert.throws(
    () =>
      sanitizeHardware([
        { id: "a", type: "led", pins: { pin: "GP1" } },
        { id: "a", type: "led", pins: { pin: "GP2" } },
      ]),
    /two parts are called a/,
  );
});

// The Pico has three ADC pins (GP26-28); the library has four analog parts.
const FITS_PICO = Object.keys(PART_TYPES).filter((t) => t !== "analog_in");

test("autoPins picks free pins with the right capability, keeping ADC pins for sensors", () => {
  const hw = [];
  for (const type of FITS_PICO) {
    const pins = autoPins(type, pico, hw);
    assert.ok(pins, type);
    hw.push({ id: nextPartId(type, hw), type, pins });
  }
  assert.deepEqual(checkHardware(hw, pico), []);
  assert.equal(autoPins("analog_in", pico, hw), null, "no fourth ADC pin on a Pico");
  assert.deepEqual(autoPins("led", pico, hw.slice(0, 1)), { pin: "GP1" });
  const servoPin = autoPins("servo", esp32, []).signal;
  assert.ok(!esp32.pins[servoPin].caps.includes("adc"));
  assert.ok(!esp32.avoid.includes(servoPin), "strapping pins are left till last");
  const sonar = autoPins("distance", esp32, []);
  assert.ok(!esp32.avoid.includes(sonar.trigger) && !esp32.avoid.includes(sonar.echo));
});

test("every part type generates MicroPython on the Pico and the ESP32", () => {
  for (const prof of [pico, esp32]) {
    const hw = [];
    const blocks = [];
    for (const type of prof === pico ? FITS_PICO : Object.keys(PART_TYPES)) {
      const id = nextPartId(type, hw);
      hw.push({ id, type, pins: autoPins(type, prof, hw) });
      const io = PART_TYPES[type].io;
      if (io === "in") blocks.push(makeBlock("read", { part: id, into: `x_${id}` }));
      else if (io === "out") blocks.push(makeBlock("set_part", { part: id, value: "50" }));
      else if (io === "display") blocks.push(makeBlock("show_text", { part: id, line: 1, text: "v={x_pot1}" }));
      else if (io === "imu") blocks.push(makeBlock("read_imu", { part: id, axis: "roll", into: "tilt" }));
      else if (io === "pixels") blocks.push(makeBlock("pixel_set", { part: id, index: "3", r: "255", g: "0", b: "tilt" }));
    }
    const { code, errors } = generateMicroPython(blocks, prof.id, { hardware: hw });
    assert.deepEqual(errors, [], prof.id);
    assert.match(code, /from machine import Pin, ADC, PWM, I2C, time_pulse_us\nfrom neopixel import NeoPixel\nimport math\nimport time/);
    assert.match(code, /class SSD1306_I2C\(SSD1306\):/);
    assert.match(code, /_show\(p_screen1, 1, "v=" \+ str\(v_x_pot1\)\)/);
    assert.match(code, /v_tilt = p_imu1\.read\("roll"\)/);
    assert.match(code, /p_strip1\[int\(3\) % 8\] = \(_c\(255\), _c\(0\), _c\(v_tilt\)\)\np_strip1\.write\(\)/);
    // The OLED and the IMU share one I2C bus object.
    assert.equal((code.match(/= I2C\(/g) || []).length, 1);
    assert.match(code, /def _servo\(p, a\):/);
    assert.match(code, /def _distance\(t, e\):/);
    assert.match(code, /_motor\(p_motor1__speed, p_motor1__direction, 50\)/);
    assert.match(code, /v_x_pot1 = round\(p_pot1\.read_u16\(\) \/ 655\.35\)/);
    assert.match(code, /v_x_button1 = \(1 - p_button1\.value\(\)\)/);
  }
});

test("variables, comparisons and part blocks generate the expected program", () => {
  const hw = [
    { id: "light1", type: "light", pins: { pin: "GP26" } },
    { id: "led1", type: "led", pins: { pin: "GP15" } },
  ];
  const loop = makeBlock("forever");
  const dark = makeBlock("if_compare", { a: "level", op: "<", b: "30" });
  dark.body.push(makeBlock("set_part", { part: "led1", value: "100" }));
  loop.body.push(makeBlock("read", { part: "light1", into: "level" }), dark, makeBlock("change_var", { var: "n", by: "1" }));
  const { code, errors } = generateMicroPython([loop], "pico", { hardware: hw });
  assert.deepEqual(errors, []);
  assert.match(code, /p_light1 = ADC\(Pin\(26\)\)/);
  assert.match(code, /p_led1 = PWM\(Pin\(15\)\)\np_led1\.freq\(1000\)\np_led1\.duty_u16\(0\)/);
  assert.match(code, /v_level = 0\nv_n = 0/);
  assert.match(code, /while True:\n {4}v_level = round\(p_light1\.read_u16\(\) \/ 655\.35\)\n {4}if v_level < 30:\n {8}p_led1\.duty_u16\(_pct\(100\)\)\n {4}v_n = v_n \+ 1/);
});

test("part blocks report missing, unchosen and wrong-direction parts", () => {
  const hw = [{ id: "led1", type: "led", pins: { pin: "GP15" } }];
  const { errors } = generateMicroPython(
    [makeBlock("read", { part: "led1", into: "a" }), makeBlock("set_part", { part: "nope" }), makeBlock("set_part", { part: "" })],
    "pico",
    { hardware: hw },
  );
  assert.ok(errors.some((e) => /led1 is not an input, so it cannot be read/.test(e)));
  assert.ok(errors.some((e) => /no part called nope/.test(e)));
  assert.ok(errors.some((e) => /choose a part/.test(e)));
});

test("a pin block and a part cannot share a pin", () => {
  const hw = [{ id: "led1", type: "led", pins: { pin: "GP15" } }];
  const { errors } = generateMicroPython([makeBlock("toggle_pin", { pin: "GP15" })], "pico", { hardware: hw });
  assert.ok(errors.some((e) => /GP15 is used by both a pin block and led1/.test(e)));
});

test("ESP32 programs use plain GPIO numbers and refuse the missing on-board LED", () => {
  const { code, errors } = generateMicroPython([makeBlock("toggle_pin", { pin: "GPIO2" })], "esp32_devkitc");
  assert.deepEqual(errors, []);
  assert.match(code, /pin_GPIO2 = Pin\(2, Pin\.OUT\)/);
  assert.match(generateMicroPython([makeBlock("toggle_pin", { pin: "LED" })], "esp32_devkitc").errors[0], /has no pin LED/);
});

test("validateProfile accepts the documented example and rejects bad profiles", () => {
  const ex = validateProfile(JSON.parse(readFileSync(EXAMPLE, "utf8")));
  assert.equal(ex.custom, true);
  const { errors } = generateMicroPython([makeBlock("toggle_pin", { pin: ex.led })], ex.id, { profile: ex });
  assert.deepEqual(errors, []);
  const bad = (patch, re) => assert.throws(() => validateProfile({ ...JSON.parse(readFileSync(EXAMPLE, "utf8")), ...patch }), re);
  bad({ id: "pico" }, /built-in/);
  bad({ runtime: "arduino" }, /micropython/);
  bad({ pins: { "A B": { id: 1, caps: ["out"] } } }, /pin name/);
  bad({ pins: { P1: { id: 1, caps: ["laser"] } } }, /unknown capability/);
  bad({ firmware: { url: "javascript:alert(1)" } }, /https link/);
  bad({ layout: { left: ["NOPE"] } }, /not a pin/);
});

test("a project on an imported board round-trips through .EoStudio", () => {
  const prof = validateProfile(JSON.parse(readFileSync(EXAMPLE, "utf8")));
  const hw = [{ id: "led1", type: "led", pins: { pin: Object.keys(prof.pins).find((p) => prof.pins[p].caps.includes("pwm")) } }];
  const p = newProject({ name: "Custom", board: prof.id, profile: prof, hardware: hw, blocks: [makeBlock("set_part", { part: "led1", value: "100" })] });
  const data = JSON.parse(JSON.stringify(toEoStudio(p)));
  assert.deepEqual(data.components, hw);
  const back = fromEoStudio(data);
  assert.equal(back.profile.id, prof.id);
  assert.deepEqual(back.hardware, hw);
  data.metadata.launchpad.profile.id = "other";
  assert.throws(() => fromEoStudio(data), /does not match/);
});

// --- Physical AI ------------------------------------------------------------------

const model = () => ({
  name: "mood",
  inputs: ["light", "dist"],
  labels: ["day", "night"],
  examples: [
    { label: "day", values: [90, 100] },
    { label: "day", values: [80, 120] },
    { label: "night", values: [10, 20] },
    { label: "night", values: [5, 30] },
  ],
});

test("train and classify separate clear examples", () => {
  const t = train(model());
  assert.equal(classify(t, [85, 110]), "day");
  assert.equal(classify(t, [8, 25]), "night");
  assert.throws(() => train({ ...model(), examples: model().examples.slice(0, 2) }), /at least one example of night/);
});

test("the generated MicroPython model is the same model", () => {
  const t = train(model());
  const line = pythonModel("mood", t);
  assert.match(line, /^_m_mood = \(\[[-\d., ]+\], \[[-\d., ]+\], \["day","night"\], \[\[/);
  const blocks = [makeBlock("classify", { model: "mood", into: "guess" }), makeBlock("print_value", { value: "guess" })];
  const { code, errors } = generateMicroPython(blocks, "pico", { models: [model()] });
  assert.deepEqual(errors, []);
  assert.match(code, /def _classify\(m, x\):/);
  assert.match(code, /v_guess = _classify\(_m_mood, \[v_light, v_dist\]\)/);
  assert.match(code, /v_dist = 0\nv_guess = 0\nv_light = 0/);
});

test("an untrained or missing model is reported", () => {
  const blocks = [makeBlock("classify", { model: "mood", into: "g" })];
  assert.match(generateMicroPython(blocks, "pico", { models: [{ ...model(), examples: [] }] }).errors[0], /teach mood/);
  assert.match(generateMicroPython(blocks, "pico").errors[0], /no AI model called mood/);
});

test("sanitizeModels rejects bad models", () => {
  assert.throws(() => sanitizeModels([{ ...model(), name: "Bad" }]), /lowercase/);
  assert.throws(() => sanitizeModels([{ ...model(), labels: ["one"] }]), /2 to/);
  assert.throws(() => sanitizeModels([{ ...model(), labels: ["a", "a"] }]), /must differ/);
  assert.throws(() => sanitizeModels([{ ...model(), examples: [{ label: "day", values: [1] }] }]), /one number per input/);
  assert.throws(() => sanitizeModels([{ ...model(), labels: ['x"]; import os #', "y"] }]), /labels use/);
});

test("the simulator runs parts, variables and the AI model", async () => {
  const hw = [
    { id: "light1", type: "light", pins: { pin: "GP26" } },
    { id: "srv1", type: "servo", pins: { signal: "GP15" } },
  ];
  const writes = [];
  let light = 90;
  let now = 0;
  const sim = new Simulator({
    sleep: async (ms) => {
      now += ms;
      light = 10;
      if (now > 250) sim.stop();
    },
    output: () => {},
    print: (t) => writes.push(["print", t.trim()]),
    pressed: () => false,
    analog: () => 0,
    readPart: (part) => (part.id === "light1" ? light : 0),
    writePart: (part, v) => writes.push([part.id, v]),
  });
  const loop = makeBlock("forever");
  const isNight = makeBlock("if_label", { var: "guess", label: "night" });
  isNight.body.push(makeBlock("set_part", { part: "srv1", value: "180" }));
  loop.body.push(
    makeBlock("read", { part: "light1", into: "light" }),
    makeBlock("set_var", { var: "dist", value: "20" }),
    makeBlock("classify", { model: "mood", into: "guess" }),
    makeBlock("print_value", { value: "guess" }),
    isNight,
    makeBlock("wait", { seconds: 0.1 }),
  );
  assert.equal(await sim.run([loop], "pico", { hardware: hw, models: [model()] }), "stopped");
  assert.deepEqual(writes[0], ["srv1", 90], "servo starts centred");
  const prints = writes.filter(([k]) => k === "print").map(([, v]) => v);
  assert.ok(prints.includes("night"), "dark readings classify as night");
  assert.ok(writes.some(([k, v]) => k === "srv1" && v === 180), "the servo moves on night");
});

test("part missions fit and compile on every built-in board, including the ESP32", async () => {
  const { STARTERS } = await import("../js/starters.js");
  for (const m of STARTERS.filter((s) => s.hardware)) {
    for (const prof of Object.values(BOARD_PROFILES)) {
      const hardware = m.hardware(prof);
      assert.ok(hardware, `${m.id} on ${prof.id}`);
      const models = (m.models?.() ?? []).map((x) => ({ ...x, examples: x.labels.map((label, i) => ({ label, values: x.inputs.map(() => i) })) }));
      const { errors } = generateMicroPython(m.build(), prof.id, { hardware, models });
      assert.deepEqual(errors, [], `${m.id} on ${prof.id}`);
    }
  }
});

test("I2C parts share a bus, use a hardware controller when they can, and refuse address clashes", () => {
  const hw = [];
  for (const type of ["oled", "imu"]) hw.push({ id: nextPartId(type, hw), type, pins: autoPins(type, pico, hw) });
  assert.deepEqual(hw[0].pins, hw[1].pins, "the IMU joins the OLED's bus");
  assert.deepEqual(checkHardware(hw, pico), []);
  const { code } = generateMicroPython([], "pico", { hardware: hw });
  assert.match(code, new RegExp(`i2c_${hw[0].pins.sda}_${hw[0].pins.scl} = I2C\\(0, sda=Pin\\(`));
  // A pair that is not a hardware bus falls back to SoftI2C.
  const soft = [{ id: "screen1", type: "oled", pins: { sda: "GP0", scl: "GP2" } }];
  assert.match(generateMicroPython([], "pico", { hardware: soft }).code, /= SoftI2C\(sda=Pin\(0\), scl=Pin\(2\), freq=400000\)/);
  // Two OLEDs on one bus clash; an I2C pin cannot also be a button.
  const two = [...soft, { id: "screen2", type: "oled", pins: { sda: "GP0", scl: "GP2" } }];
  assert.ok(checkHardware(two, pico).some((e) => /share I2C address 0x3c/.test(e)));
  const mixed = [...soft, { id: "b1", type: "button", pins: { pin: "GP0" } }];
  assert.ok(checkHardware(mixed, pico).some((e) => /GP0 is used by both screen1 and b1/.test(e)));
});

test("display text placeholders become string concatenation and cannot inject code", () => {
  const hw = [{ id: "screen1", type: "oled", pins: { sda: "GP4", scl: "GP5" } }];
  const show = (text) => generateMicroPython([makeBlock("show_text", { part: "screen1", line: 0, text })], "pico", { hardware: hw }).code;
  assert.match(show("T: {temp} C"), /_show\(p_screen1, 0, "T: " \+ str\(v_temp\) \+ " C"\)/);
  assert.match(show("{a}{b}"), /_show\(p_screen1, 0, str\(v_a\) \+ str\(v_b\)\)/);
  assert.match(show('"); import os #'), /_show\(p_screen1, 0, "\\"\); import os #"\)/);
  assert.match(show("{Not A Var}"), /"\{Not A Var\}"/);
});

test("the simulator drives the OLED, IMU and NeoPixel parts", async () => {
  const hw = [
    { id: "screen1", type: "oled", pins: { sda: "GP4", scl: "GP5" } },
    { id: "imu1", type: "imu", pins: { sda: "GP4", scl: "GP5" } },
    { id: "strip1", type: "neopixel", pins: { pin: "GP2" } },
  ];
  const seen = [];
  const sim = new Simulator({
    sleep: async () => {},
    output: () => {},
    print: () => {},
    pressed: () => false,
    analog: () => 0,
    readImu: (part, axis) => (axis === "roll" ? 12.5 : 0),
    display: (part, row, text) => seen.push(["oled", part.id, row, text]),
    pixels: (part, index, rgb) => seen.push(["px", part.id, index, rgb]),
  });
  await sim.run(
    [
      makeBlock("read_imu", { part: "imu1", axis: "roll", into: "tilt" }),
      makeBlock("show_text", { part: "screen1", line: 2, text: "roll {tilt} deg and more text" }),
      makeBlock("pixel_set", { part: "strip1", index: "-1", r: "300", g: "tilt", b: "0" }),
      makeBlock("clear_display", { part: "screen1" }),
    ],
    "pico",
    { hardware: hw },
  );
  assert.deepEqual(seen, [
    ["oled", "screen1", 2, "roll 12.5 deg an"],
    ["px", "strip1", 7, [255, 12, 0]],
    ["oled", "screen1", null, ""],
  ]);
});

test("servo pulse range: defaults are not stored, custom values round-trip and reach both generators", async () => {
  const { generateEosC } = await import("../js/cgen.js");
  const plain = { id: "srv1", type: "servo", pins: { signal: "GP15" } };
  // A default value is dropped, so old and untouched projects save unchanged.
  assert.deepEqual(sanitizeHardware([{ ...plain, settings: { min_us: 500, max_us: 2500 } }]), [plain]);
  assert.deepEqual(partSettings(plain), { min_us: 500, max_us: 2500 });
  const sg90 = { ...plain, settings: { min_us: 1000, max_us: 2000 } };
  assert.deepEqual(sanitizeHardware([sg90]), [sg90]);
  for (const bad of [{ min_us: 399 }, { max_us: 2601 }, { min_us: 1500 }, { max_us: 1500 }, { min_us: 1000.5 }, { min_us: "1000" }]) {
    assert.throws(() => sanitizeHardware([{ ...plain, settings: bad }]), /must be a whole number/, JSON.stringify(bad));
  }
  assert.throws(() => sanitizeHardware([{ ...plain, settings: [] }]), /settings must be an object/);

  const p = newProject("pico");
  p.hardware = [sg90];
  p.blocks = [makeBlock("set_part", { part: "srv1", value: "45" })];
  const back = fromEoStudio(JSON.parse(JSON.stringify(toEoStudio(p))));
  assert.deepEqual(back.hardware, [sg90]);
  p.hardware = [plain];
  assert.ok(!("settings" in toEoStudio(p).components[0]), "no settings key without a change");

  const py = (hw) => generateMicroPython(p.blocks, "pico", { hardware: hw });
  assert.match(py([plain]).code, /_servo\(p_srv1, 45\)\n/);
  assert.match(py([sg90]).code, /_servo\(p_srv1, 45, 1000, 2000\)/);
  // One helper, with the range, when only some servos have one.
  const both = py([sg90, { id: "srv2", type: "servo", pins: { signal: "GP14" } }]).code;
  assert.equal((both.match(/def _servo/g) || []).length, 1);
  assert.match(both, /def _servo\(p, a, lo=500, hi=2500\):/);
  // A project without ranges saves the same file as before ranges existed.
  assert.match(py([plain]).code, /def _servo\(p, a\):\n    a = max\(0, min\(180, a\)\)\n    p\.duty_u16\(int\(\(500 \+ a \* 2000 \/ 180\) \* 65535 \/ 20000\)\)/);
  assert.deepEqual(py([sg90]).errors, []);

  const c = generateEosC(p.blocks, "esp32_devkitc", { hardware: [{ ...sg90, pins: { signal: "GPIO13" } }], target: "esp32" });
  assert.deepEqual(c.errors, []);
  assert.match(c.files["main.c"], /servo\(\d+, 45\.0, 1000\.0, 2000\.0\);/);
  assert.match(c.files["main.c"], /static void servo\(uint8_t ch, double deg, double lo_us, double hi_us\)/);
});

test("servo pulse range: bom.csv lists both ends of a changed range, in plain ASCII", async () => {
  const { bomCsv } = await import("../js/cad.js");
  const p = newProject("pico");
  p.hardware = [
    { id: "srv1", type: "servo", pins: { signal: "GP15" }, settings: { min_us: 1000 } },
    { id: "srv2", type: "servo", pins: { signal: "GP14" } },
  ];
  const csv = bomCsv(p, BOARD_PROFILES.pico);
  const rows = csv.split("\r\n");
  assert.match(rows.find((r) => r.startsWith('"srv1"')), /min_us=1000 max_us=2500/);
  assert.doesNotMatch(rows.find((r) => r.startsWith('"srv2"')), /_us=/);
  assert.match(csv, /^\uFEFF[\x00-\x7f]*$/, "the range notes are ASCII");
});

test("servo pulse range: the MicroPython helper gives the right pulse at each end", (t) => {
  try {
    execFileSync("python3", ["--version"]);
  } catch {
    t.skip("no python3");
    return;
  }
  const helper = (settings) =>
    generateMicroPython([makeBlock("set_part", { part: "srv1", value: "0" })], "pico", { hardware: [{ id: "srv1", type: "servo", pins: { signal: "GP15" }, ...settings }] }).code.match(/def _servo[\s\S]*?\n(?=\S)/)[0];
  const run = (code, calls) => execFileSync("python3", ["-c", `${code}\nclass P:\n    def duty_u16(self, d):\n        print(round(d * 20000 / 65535))\n${calls}`], { encoding: "utf8" }).trim().split("\n").map(Number);
  // Errors from python3 now fail the test rather than skip it.
  assert.deepEqual(run(helper({ settings: { min_us: 1000, max_us: 2000 } }), "for a, lo, hi in ((0, 500, 2500), (180, 500, 2500), (90, 500, 2500), (0, 1000, 2000), (180, 1000, 2000), (-30, 1000, 2000), (999, 1000, 2000)):\n    _servo(P(), a, lo, hi)\n_servo(P(), 90)"), [500, 2500, 1500, 1000, 2000, 1000, 2000, 1500]);
  assert.deepEqual(run(helper({}), "for a in (0, 90, 180, -5, 200):\n    _servo(P(), a)"), [500, 1500, 2500, 500, 2500]);
});
