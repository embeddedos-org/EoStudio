// Regression tests for the findings of the independent review (one per finding).
import { test } from "node:test";
import assert from "node:assert/strict";

import { generateMicroPython, makeBlock } from "../js/core.js";
import { BOARD_PROFILES, autoPins, checkHardware, sanitizeHardware, validateProfile } from "../js/hw.js";
import { pythonModel, sanitizeModels, train } from "../js/ai.js";
import { commentSafe, generateEosC } from "../js/cgen.js";
import { Simulator, pyFormat, num } from "../js/sim.js";
import { readKicadPcb, readKicadSch } from "../js/kicad.js";

const esp32 = BOARD_PROFILES.esp32_devkitc;
const model = { name: "m", inputs: ["a"], labels: ["x", "y"], examples: [{ label: "x", values: [0] }, { label: "y", values: [5] }] };

test("2: a profile name cannot end the C comment it is printed in", () => {
  const prof = validateProfile({ id: "evil", name: "x */ int injected = 1; /*", runtime: "micropython", pins: { P0: { id: 0, caps: ["out"] } } });
  const r = generateEosC([makeBlock("toggle_pin", { pin: "P0" })], "evil", { profile: prof, target: "host" });
  assert.equal(r.files["main.c"].split("\n")[0].includes("*/ int injected"), false);
  assert.equal(commentSafe("a */ b /* c"), "a * / b / * c");
});

test("3: a near-zero spread keeps a positive standard deviation; non-finite examples are refused", () => {
  const t = train({ ...model, examples: [{ label: "x", values: [1] }, { label: "y", values: [1.0000000001] }] });
  assert.ok(t.stds.every((s) => s >= 1e-3));
  assert.match(pythonModel("m", t), /^_m_m = \(\[1\], \[0\.001\], /, "the standard deviation is not rounded to 0");
  assert.throws(() => sanitizeModels([{ ...model, examples: [{ label: "x", values: [1e308] }] }]), /one number per input/);
});

test("4/5: an AI label cannot be used as a number in MicroPython or C", () => {
  const cls = makeBlock("classify", { model: "m", into: "guess" });
  for (const b of [makeBlock("if_compare", { a: "guess", op: "<", b: "30" }), makeBlock("change_var", { var: "guess", by: "1" })]) {
    assert.match(generateMicroPython([cls, b], "pico", { models: [model] }).errors[0], /guess holds an AI label/);
  }
  const hw = [{ id: "pot1", type: "potentiometer", pins: { pin: "GP26" } }];
  assert.match(generateMicroPython([cls, makeBlock("read", { part: "pot1", into: "guess" })], "pico", { models: [model], hardware: hw }).errors[0], /guess holds an AI label/);
  const c = generateEosC([cls, makeBlock("read", { part: "pot1", into: "guess" })], "pico", { models: [model], hardware: hw, target: "host" });
  assert.ok(c.errors.some((e) => /guess holds an AI label/.test(e)));
});

test("6: part variables cannot collide", () => {
  assert.throws(() => sanitizeHardware([{ id: "m__speed", type: "led", pins: { pin: "GP2" } }]), /no double underscore/);
  const hw = [
    { id: "m", type: "motor", pins: { speed: "GP4", direction: "GP5" } },
    { id: "m_speed", type: "led", pins: { pin: "GP2" } },
  ];
  const { code, errors } = generateMicroPython([], "pico", { hardware: hw });
  assert.deepEqual(errors, []);
  assert.match(code, /p_m__speed = PWM\(Pin\(4\)\)/);
  assert.match(code, /p_m_speed = PWM\(Pin\(2\)\)/);
});

test("7: ESP32 analog parts use 11 dB attenuation; the TMP36 reads calibrated microvolts", () => {
  const hw = [
    { id: "pot1", type: "potentiometer", pins: { pin: "GPIO32" } },
    { id: "temp1", type: "temperature", pins: { pin: "GPIO33" } },
  ];
  const blocks = [makeBlock("read", { part: "pot1", into: "a" }), makeBlock("read", { part: "temp1", into: "t" })];
  const { code } = generateMicroPython(blocks, "esp32_devkitc", { hardware: hw });
  assert.match(code, /p_pot1 = ADC\(Pin\(32\), atten=ADC\.ATTN_11DB\)/);
  assert.match(code, /v_t = round\(\(p_temp1\.read_uv\(\) \/ 1000000 - 0\.5\) \* 100, 1\)/);
  assert.doesNotMatch(generateMicroPython(blocks.slice(0, 1), "pico", { hardware: [{ id: "pot1", type: "potentiometer", pins: { pin: "GP26" } }] }).code, /atten/);
});

test("8: ESP32 GPIO34-39 have no pull-up, so buttons are refused there and never picked", () => {
  const hw = [{ id: "b1", type: "button", pins: { pin: "GPIO34" } }];
  assert.ok(checkHardware(hw, esp32).some((e) => /GPIO34 has no internal pull-up/.test(e)));
  assert.match(generateMicroPython([makeBlock("if_button", { pin: "GPIO35" })], "esp32_devkitc").errors[0], /no internal pull-up/);
  const used = [];
  for (let i = 0; i < 18; i += 1) {
    const pins = autoPins("button", esp32, used.map((pin, k) => ({ id: `b${k}`, type: "button", pins: { pin } })));
    if (!pins) break;
    used.push(pins.pin);
  }
  assert.ok(!used.some((p) => esp32.pins[p].noPull));
});

test("9: the simulator uses MicroPython's int and 32-bit float semantics", async () => {
  const out = [];
  const sim = new Simulator({ sleep: async () => {}, output: () => {}, print: (t) => out.push(t.trim()), pressed: () => false, analog: () => 0 });
  const yes = makeBlock("if_compare", { a: "x", op: "==", b: "0.3" });
  yes.body.push(makeBlock("print", { text: "equal" }));
  await sim.run([
    makeBlock("set_var", { var: "x", value: "0" }),
    makeBlock("change_var", { var: "x", by: "0.1" }),
    makeBlock("change_var", { var: "x", by: "0.2" }),
    yes,
    makeBlock("set_var", { var: "i", value: "5" }),
    makeBlock("print_value", { value: "i" }),
    makeBlock("set_var", { var: "f", value: "5.0" }),
    makeBlock("print_value", { value: "f" }),
  ]);
  assert.deepEqual(out, ["equal", "5", "5.0"]);
  assert.equal(pyFormat(num(0.1, true)), "0.1");
  assert.equal(pyFormat(num(1e21, true)), "1e+21");
  assert.equal(pyFormat(num(1234567, true)), "1234567.0");
  // The page reads simulator variables as plain numbers (AI panel readings).
  assert.equal(sim.numberOf("f"), 5);
  assert.equal(sim.numberOf("missing"), null);
});

test("10/11: big KiCad files do not overflow the stack; KiCad 7 bare hide is honoured", () => {
  const pts = Array.from({ length: 300000 }, (_, i) => `(xy ${i % 1000} ${Math.floor(i / 1000)})`).join(" ");
  const m = readKicadPcb(`(kicad_pcb (zone (net 0) (layer "F.Cu") (filled_polygon (layer "F.Cu") (pts ${pts}))))`);
  assert.equal(m.bounds.w, 999);
  const sch = readKicadSch(`(kicad_sch (lib_symbols (symbol "D:R" (symbol "R_1_1" (pin passive line (at 0 0 0) (length 1)))))
    (symbol (lib_id "D:R") (at 0 0 0) (property "Reference" "R1" (at 0 0 0) (effects (font (size 1 1)) hide)) (property "Value" "10k" (at 0 1 0) (effects (font (size 1 1))))))`);
  const texts = sch.items.filter((i) => i.kind === "text").map((i) => i.text);
  assert.deepEqual(texts, ["10k"]);
});
