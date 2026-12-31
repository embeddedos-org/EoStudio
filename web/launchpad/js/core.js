// EoStudio Web Launchpad: pure logic (no DOM, no network).
//
// Everything here runs the same in a browser and under `node --test`, so the
// block-to-MicroPython generator, the .EoStudio project format and the
// MicroPython raw-REPL framing are tested without a board or a browser.

import { BOARD_PROFILES, IMU_AXES, PART_TYPES, checkHardware, i2cBus, isIdent, partSettings, pinHas, sanitizeHardware, validateProfile } from "./hw.js";
import { SSD1306_PY } from "./drivers/ssd1306.js";
import { PY_CLASSIFY, pythonModel, sanitizeModels, train } from "./ai.js";

export const FORMAT_VERSION = 1;
export const GENERATOR = "EoStudio Web Launchpad";

// Defaults copied from eostudio/formats/project.py (EoStudioProject.settings),
// so a file exported here loads in desktop EoStudio with the same settings a
// project created there would have.
export const DESKTOP_SETTINGS = Object.freeze({
  units: "mm",
  grid_size: 10.0,
  theme: "dark",
  ai_endpoint: "",
  ai_model: "gpt-4",
});

// Boards come from board profiles (js/hw.js): the built-in ones plus any the
// user imports. BOARDS keeps the built-in profiles by id.
export const BOARDS = BOARD_PROFILES;

// A pin reference in a block: a pin name from the board profile. Which pins
// exist and what they can do is checked against the board when generating.
const PIN_NAME = /^[A-Za-z0-9_]{1,12}$/;
const VALUE = /^-?\d{1,9}(\.\d{1,6})?$/;
const LABEL = /^[A-Za-z0-9 _-]{1,24}$/;
export const COMPARISONS = Object.freeze(["<", "<=", ">", ">=", "==", "!="]);

// Block catalogue. `params` lists each parameter's kind and default; `body`
// marks a block that holds other blocks. Pin blocks drive pins directly; part
// blocks use the parts placed in the Hardware panel; variable and AI blocks
// work with values.
export const BLOCK_TYPES = Object.freeze({
  forever: { label: "repeat forever", group: "Control", params: {}, body: true },
  repeat: {
    label: "repeat",
    group: "Control",
    params: { times: { kind: "int", min: 1, max: 100000, default: 3 } },
    body: true,
  },
  if_compare: {
    label: "if",
    group: "Control",
    params: {
      a: { kind: "value", default: "level" },
      op: { kind: "choice", choices: COMPARISONS, default: "<" },
      b: { kind: "value", default: "30" },
    },
    body: true,
  },
  wait: {
    label: "wait",
    group: "Control",
    params: { seconds: { kind: "number", min: 0, max: 3600, default: 0.5 } },
  },
  read: {
    label: "read",
    group: "Parts",
    params: { part: { kind: "part", io: "in", default: "" }, into: { kind: "var", default: "level" } },
  },
  set_part: {
    label: "set",
    group: "Parts",
    params: { part: { kind: "part", io: "out", default: "" }, value: { kind: "value", default: "100" } },
  },
  set_var: {
    label: "let",
    group: "Values",
    params: { var: { kind: "var", default: "count" }, value: { kind: "value", default: "0" } },
  },
  change_var: {
    label: "change",
    group: "Values",
    params: { var: { kind: "var", default: "count" }, by: { kind: "value", default: "1" } },
  },
  print_value: {
    label: "print value",
    group: "Values",
    params: { value: { kind: "value", default: "level" } },
  },
  classify: {
    label: "AI: classify with",
    group: "AI",
    params: { model: { kind: "model", default: "" }, into: { kind: "var", default: "guess" } },
  },
  if_label: {
    label: "if",
    group: "AI",
    params: { var: { kind: "var", default: "guess" }, label: { kind: "label", default: "label" } },
    body: true,
  },
  show_text: {
    label: "show on",
    group: "Devices",
    params: {
      part: { kind: "part", io: "display", default: "" },
      line: { kind: "int", min: 0, max: 7, default: 0 },
      text: { kind: "text", maxLength: 40, default: "Hello {count}" },
    },
  },
  clear_display: {
    label: "clear",
    group: "Devices",
    params: { part: { kind: "part", io: "display", default: "" } },
  },
  read_imu: {
    label: "read motion",
    group: "Devices",
    params: {
      part: { kind: "part", io: "imu", default: "" },
      axis: { kind: "choice", choices: IMU_AXES, default: "pitch" },
      into: { kind: "var", default: "tilt" },
    },
  },
  pixels_fill: {
    label: "light all pixels of",
    group: "Devices",
    params: {
      part: { kind: "part", io: "pixels", default: "" },
      r: { kind: "value", default: "255" },
      g: { kind: "value", default: "80" },
      b: { kind: "value", default: "0" },
    },
  },
  pixel_set: {
    label: "light pixel of",
    group: "Devices",
    params: {
      part: { kind: "part", io: "pixels", default: "" },
      index: { kind: "value", default: "0" },
      r: { kind: "value", default: "0" },
      g: { kind: "value", default: "200" },
      b: { kind: "value", default: "255" },
    },
  },
  if_button: {
    label: "if button",
    group: "Pins",
    params: {
      pin: { kind: "pin", default: "GP15" },
      state: { kind: "choice", choices: ["pressed", "released"], default: "pressed" },
    },
    body: true,
  },
  set_pin: {
    label: "turn",
    group: "Pins",
    params: {
      pin: { kind: "pin", default: "LED" },
      value: { kind: "choice", choices: ["on", "off"], default: "on" },
    },
  },
  toggle_pin: {
    label: "toggle",
    group: "Pins",
    params: { pin: { kind: "pin", default: "LED" } },
  },
  pwm: {
    label: "set brightness of",
    group: "Pins",
    params: {
      pin: { kind: "pin", default: "GP15" },
      percent: { kind: "int", min: 0, max: 100, default: 50 },
    },
  },
  print: {
    label: "print",
    group: "Values",
    params: { text: { kind: "text", maxLength: 200, default: "Hello from EoStudio" } },
  },
  print_analog: {
    label: "print reading of",
    group: "Pins",
    params: { pin: { kind: "pin", default: "GP26" } },
  },
});

export const LIMITS = Object.freeze({
  maxBlocks: 500,
  maxDepth: 8,
  maxCodeLength: 64 * 1024,
  maxNameLength: 80,
  maxImportBytes: 1024 * 1024,
});

let idCounter = 0;
export function newBlockId() {
  idCounter += 1;
  return `b${Date.now().toString(36)}${idCounter.toString(36)}`;
}

export function makeBlock(type, params = {}) {
  const spec = BLOCK_TYPES[type];
  if (!spec) throw new Error(`Unknown block type: ${type}`);
  const block = { id: newBlockId(), type, params: {} };
  for (const [key, p] of Object.entries(spec.params)) {
    block.params[key] = key in params ? params[key] : p.default;
  }
  if (spec.body) block.body = [];
  return block;
}

// ---------------------------------------------------------------------------
// Validation
// ---------------------------------------------------------------------------

function cleanParam(type, key, spec, value) {
  const where = `${type}.${key}`;
  switch (spec.kind) {
    case "int":
    case "number": {
      const n = typeof value === "string" && value.trim() !== "" ? Number(value) : value;
      if (typeof n !== "number" || !Number.isFinite(n)) {
        throw new Error(`${where} must be a number`);
      }
      if (n < spec.min || n > spec.max) {
        throw new Error(`${where} must be between ${spec.min} and ${spec.max}`);
      }
      if (spec.kind === "int" && !Number.isInteger(n)) {
        throw new Error(`${where} must be a whole number`);
      }
      return n;
    }
    case "pin":
      if (typeof value !== "string" || !PIN_NAME.test(value)) throw new Error(`${where} must be a pin name`);
      return value;
    case "part":
    case "model":
      // Empty means "not chosen yet"; the generator reports it.
      if (value === "" || isIdent(value)) return value;
      throw new Error(`${where} must be a lowercase name`);
    case "var":
      if (!isIdent(value)) throw new Error(`${where} must be a lowercase name like level (not a Python keyword)`);
      return value;
    case "value": {
      const v = typeof value === "number" && Number.isFinite(value) ? String(value) : value;
      if (typeof v === "string" && (VALUE.test(v.trim()) || isIdent(v.trim()))) return v.trim();
      throw new Error(`${where} must be a number or a variable name`);
    }
    case "label":
      if (typeof value !== "string" || !LABEL.test(value)) throw new Error(`${where} must be 1-24 letters, digits, spaces, - or _`);
      return value;
    case "choice":
      if (!spec.choices.includes(value)) {
        throw new Error(`${where} must be one of ${spec.choices.join(", ")}`);
      }
      return value;
    case "text":
      if (typeof value !== "string") throw new Error(`${where} must be text`);
      if (value.length > spec.maxLength) {
        throw new Error(`${where} is longer than ${spec.maxLength} characters`);
      }
      return value;
    default:
      throw new Error(`${where} has an unknown kind`);
  }
}

// Returns a fresh, validated copy of a block list read from untrusted input
// (an imported file or browser storage). Throws on anything it cannot accept.
export function sanitizeBlocks(blocks, depth = 0, counter = { n: 0 }) {
  if (!Array.isArray(blocks)) throw new Error("blocks must be a list");
  if (depth > LIMITS.maxDepth) throw new Error(`blocks are nested deeper than ${LIMITS.maxDepth}`);
  return blocks.map((raw) => {
    counter.n += 1;
    if (counter.n > LIMITS.maxBlocks) throw new Error(`more than ${LIMITS.maxBlocks} blocks`);
    if (!raw || typeof raw !== "object") throw new Error("a block must be an object");
    const spec = BLOCK_TYPES[raw.type];
    if (!spec) throw new Error(`unknown block type: ${String(raw.type).slice(0, 40)}`);
    const params = raw.params && typeof raw.params === "object" ? raw.params : {};
    const block = { id: newBlockId(), type: raw.type, params: {} };
    for (const [key, p] of Object.entries(spec.params)) {
      block.params[key] = cleanParam(raw.type, key, p, key in params ? params[key] : p.default);
    }
    if (spec.body) block.body = sanitizeBlocks(raw.body ?? [], depth + 1, counter);
    return block;
  });
}

export function countBlocks(blocks) {
  return blocks.reduce((n, b) => n + 1 + (b.body ? countBlocks(b.body) : 0), 0);
}

// ---------------------------------------------------------------------------
// MicroPython generation
// ---------------------------------------------------------------------------

// A Python string literal for any JS string: printable ASCII stays readable,
// everything else is escaped, so user text can never close the literal.
export function pyString(s) {
  let out = '"';
  for (const ch of String(s)) {
    const c = ch.codePointAt(0);
    if (ch === "\\") out += "\\\\";
    else if (ch === '"') out += '\\"';
    else if (ch === "\n") out += "\\n";
    else if (ch === "\r") out += "\\r";
    else if (ch === "\t") out += "\\t";
    else if (c >= 0x20 && c < 0x7f) out += ch;
    else if (c <= 0xff) out += `\\x${c.toString(16).padStart(2, "0")}`;
    else if (c <= 0xffff) out += `\\u${c.toString(16).padStart(4, "0")}`;
    else out += `\\U${c.toString(16).padStart(8, "0")}`;
  }
  return `${out}"`;
}

function pyNumber(n) {
  return String(n);
}

export function resolveProfile(board, profile) {
  if (profile && profile.id === board) return profile;
  return BOARD_PROFILES[board] ?? null;
}

// "{name}" in a display text is replaced by that variable's value.
export const PLACEHOLDER = /\{([a-z][a-z0-9_]{0,23})\}/g;

// Every variable a program and its models use.
export function programVars(blocks, models = []) {
  const vars = new Set();
  const val = (v) => {
    if (typeof v === "string" && isIdent(v)) vars.add(v);
  };
  const walk = (list) => {
    for (const b of list) {
      const p = b.params || {};
      if (b.type === "read" || b.type === "classify" || b.type === "read_imu") vars.add(p.into);
      if (b.type === "show_text") for (const m of String(p.text).matchAll(PLACEHOLDER)) vars.add(m[1]);
      if (b.type === "pixels_fill" || b.type === "pixel_set") [p.r, p.g, p.b, p.index].forEach(val);
      if (b.type === "set_var" || b.type === "change_var" || b.type === "if_label") vars.add(p.var);
      if (b.type === "set_var" || b.type === "print_value" || b.type === "set_part") val(p.value);
      if (b.type === "change_var") val(p.by);
      if (b.type === "if_compare") {
        val(p.a);
        val(p.b);
      }
      if (b.type === "classify") {
        const m = models.find((x) => x.name === p.model);
        if (m) m.inputs.forEach((i) => vars.add(i));
      }
      if (b.body) walk(b.body);
    }
  };
  walk(blocks);
  vars.delete("");
  vars.delete(undefined);
  return vars;
}

const HELPERS = {
  ssd1306: SSD1306_PY.trimEnd(),
  show: "def _show(d, row, text):\n    d.fill_rect(0, row * 8, 128, 8, 0)\n    d.text(text[:16], 0, row * 8, 1)\n    d.show()",
  imu: [
    "class _MPU:",
    "    # MPU-6050: wake it, then read big-endian 16-bit registers (accel +-2 g, gyro +-250 deg/s).",
    "    def __init__(self, i2c, addr=0x68):",
    "        self.i2c = i2c",
    "        self.addr = addr",
    '        i2c.writeto_mem(addr, 0x6B, b"\\x00")',
    "",
    "    def _r(self, reg):",
    "        b = self.i2c.readfrom_mem(self.addr, reg, 2)",
    "        v = (b[0] << 8) | b[1]",
    "        return v - 65536 if v > 32767 else v",
    "",
    "    def read(self, axis):",
    '        if axis in ("pitch", "roll"):',
    "            x = self._r(0x3B) / 16384",
    "            y = self._r(0x3D) / 16384",
    "            z = self._r(0x3F) / 16384",
    '            if axis == "pitch":',
    "                return round(math.degrees(math.atan2(-x, math.sqrt(y * y + z * z))), 1)",
    "            return round(math.degrees(math.atan2(y, z)), 1)",
    '        reg = {"ax": 0x3B, "ay": 0x3D, "az": 0x3F, "gx": 0x43, "gy": 0x45, "gz": 0x47}[axis]',
    "        v = self._r(reg)",
    '        return round(v / 16384, 3) if axis[0] == "a" else round(v / 131, 1)',
  ].join("\n"),
  rgb: "def _c(v):\n    return max(0, min(255, int(v)))",
  pct: "def _pct(v):\n    return int(max(0, min(100, v)) * 655.35)",
  tone: "def _tone(p, hz):\n    if hz > 0:\n        p.freq(int(hz))\n        p.duty_u16(32768)\n    else:\n        p.duty_u16(0)",
  servo: "def _servo(p, a):\n    a = max(0, min(180, a))\n    p.duty_u16(int((500 + a * 2000 / 180) * 65535 / 20000))",
  // Used instead of "servo" when a servo has its own pulse range; the
  // defaults keep calls for the other servos as they are.
  servo_range: "def _servo(p, a, lo=500, hi=2500):\n    a = max(0, min(180, a))\n    p.duty_u16(int((lo + a * (hi - lo) / 180) * 65535 / 20000))",
  motor: "def _motor(sp, dr, s):\n    s = max(-100, min(100, s))\n    dr.value(1 if s < 0 else 0)\n    sp.duty_u16(int(abs(s) * 655.35))",
  distance:
    "def _distance(t, e):\n    t.value(0)\n    time.sleep_us(2)\n    t.value(1)\n    time.sleep_us(10)\n    t.value(0)\n    us = time_pulse_us(e, 1, 30000)\n    return round(us * 0.0343 / 2, 1) if us > 0 else -1",
};

// Generates a MicroPython program for the board. Returns { code, errors }:
// `errors` lists problems that make the program unsafe to run (a pin the
// board does not have or cannot use that way, one pin used twice, a part or
// model that does not exist, an untrained model).
export function generateMicroPython(blocks, board = "pico", { hardware = [], models = [], profile = null } = {}) {
  const prof = resolveProfile(board, profile);
  const errors = [];
  const err = (msg) => {
    if (!errors.includes(msg)) errors.push(msg);
  };
  if (!prof) err(`unknown board: ${board}`);
  const boardName = prof ? prof.name : board;
  const pinArg = (pin) => {
    const id = prof?.pins?.[pin]?.id;
    return typeof id === "number" ? String(id) : pyString(id ?? pin);
  };

  const imports = new Set();
  const helpers = new Set();
  let needTime = false;
  let needMath = false;
  let needNeoPixel = false;
  const vars = programVars(blocks, models);

  // Pin blocks: one mode per pin, checked against the board.
  const pinModes = new Map(); // pin -> "out" | "in" | "pwm" | "adc"
  const capOf = { out: "out", in: "in", pwm: "pwm", adc: "adc" };
  const claim = (pin, mode) => {
    if (prof && !prof.pins[pin]) {
      err(`${boardName} has no pin ${pin}`);
      return;
    }
    if (prof && !pinHas(prof, pin, capOf[mode])) {
      if (mode === "pwm") err(`brightness needs a pin with PWM; ${pin} cannot do PWM`);
      else err(`${pin} on the ${boardName} cannot be used as ${{ out: "an output", in: "an input", adc: "an analog input" }[mode]}`);
      return;
    }
    if (mode === "in" && prof?.pins[pin]?.noPull) {
      err(`${pin} has no internal pull-up, so "if button" cannot use it`);
      return;
    }
    const prev = pinModes.get(pin);
    if (prev && prev !== mode) {
      const name = { out: "an output", in: "a button input", pwm: "a brightness (PWM) output", adc: "an analog input" };
      err(`${pin} is used as ${name[prev]} and as ${name[mode]}`);
      return;
    }
    pinModes.set(pin, mode);
  };
  const pv = (pin, mode) => `${{ pwm: "pwm", in: "btn", adc: "adc", out: "pin" }[mode]}_${pin}`;

  const partById = new Map(hardware.map((p) => [p.id, p]));
  const usedModels = new Map();
  // Variables a classify block fills hold label text, not numbers.
  const labelVars = new Set();
  const findLabels = (list) => {
    for (const b of list) {
      if (b.type === "classify") labelVars.add(b.params.into);
      if (b.body) findLabels(b.body);
    }
  };
  findLabels(blocks);
  const asNumber = (v, where) => {
    if (isIdent(v) && labelVars.has(v)) err(`${v} holds an AI label (text), so it cannot be used as a number in "${where}"`);
  };
  const value = (v, where) => {
    if (where) asNumber(v, where);
    return isIdent(v) ? `v_${v}` : String(v);
  };
  // Part ids cannot contain "__", so "p_<id>__<role>" never collides.
  const partVar = (part, role) => (PART_TYPES[part.type].pins.length > 1 ? `p_${part.id}__${role}` : `p_${part.id}`);
  const ledPwm = (part) => prof && pinHas(prof, part.pins.pin, "pwm");

  const usePart = (id, io, blockLabel) => {
    if (!id) {
      err(`choose a part in every "${blockLabel}" block`);
      return null;
    }
    const part = partById.get(id);
    if (!part) {
      err(`there is no part called ${id}; add it in Hardware`);
      return null;
    }
    if (PART_TYPES[part.type].io !== io) {
      if (io === "in" || io === "out") err(`${id} is ${io === "in" ? "not an input, so it cannot be read" : "not an output, so it cannot be set"}`);
      else err(`${id} (${PART_TYPES[part.type].label}) cannot be used in a "${blockLabel}" block`);
      return null;
    }
    return part;
  };

  const readExpr = (part) => {
    const v = partVar(part, "pin");
    switch (part.type) {
      case "button":
        return `(1 - ${v}.value())`;
      case "pir":
      case "digital_in":
        return `${v}.value()`;
      case "potentiometer":
      case "light":
      case "analog_in":
        return `round(${v}.read_u16() / 655.35)`;
      case "temperature":
        // TMP36: 0.5 V at 0 C, 10 mV per C. With attenuation set (ESP32),
        // read_uv() gives calibrated microvolts.
        if (prof?.adcAtten11db) return `round((${v}.read_uv() / 1000000 - 0.5) * 100, 1)`;
        return `round((${v}.read_u16() * 3.3 / 65535 - 0.5) * 100, 1)`;
      case "distance":
        helpers.add("distance");
        imports.add("time_pulse_us");
        needTime = true;
        return `_distance(${partVar(part, "trigger")}, ${partVar(part, "echo")})`;
      default:
        return "0";
    }
  };

  const writeLine = (part, val) => {
    const v = partVar(part, "pin");
    switch (part.type) {
      case "led":
        if (ledPwm(part)) {
          helpers.add("pct");
          return `${v}.duty_u16(_pct(${val}))`;
        }
        return `${v}.value(1 if ${val} > 0 else 0)`;
      case "relay":
      case "digital_out":
        return `${v}.value(1 if ${val} > 0 else 0)`;
      case "pwm_out":
        helpers.add("pct");
        return `${v}.duty_u16(_pct(${val}))`;
      case "buzzer":
        helpers.add("tone");
        return `_tone(${v}, ${val})`;
      case "servo":
        // The pulse range is passed only when it differs from the default,
        // so a project that never set one generates the same program (and
        // saves the same file) as before ranges existed.
        helpers.add(part.settings ? "servo_range" : "servo");
        return `_servo(${partVar(part, "signal")}, ${val}${part.settings ? `, ${partSettings(part).min_us}, ${partSettings(part).max_us}` : ""})`;
      case "motor":
        helpers.add("motor");
        return `_motor(${partVar(part, "speed")}, ${partVar(part, "direction")}, ${val})`;
      default:
        return "pass";
    }
  };

  const template = (text) => {
    const pieces = [];
    let last = 0;
    for (const m of text.matchAll(PLACEHOLDER)) {
      if (m.index > last) pieces.push(pyString(text.slice(last, m.index)));
      pieces.push(`str(v_${m[1]})`);
      last = m.index + m[0].length;
    }
    if (last < text.length || pieces.length === 0) pieces.push(pyString(text.slice(last)));
    return pieces.join(" + ");
  };
  const rgb = (p) => {
    helpers.add("rgb");
    return `(_c(${value(p.r, "light pixel")}), _c(${value(p.g, "light pixel")}), _c(${value(p.b, "light pixel")}))`;
  };

  const body = [];
  const emit = (depth, line) => body.push(`${"    ".repeat(depth)}${line}`);

  const walk = (list, depth) => {
    if (list.length === 0) {
      emit(depth, "pass");
      return;
    }
    for (const b of list) {
      const p = b.params;
      switch (b.type) {
        case "forever":
          emit(depth, "while True:");
          walk(b.body, depth + 1);
          break;
        case "repeat":
          emit(depth, `for _ in range(${p.times}):`);
          walk(b.body, depth + 1);
          break;
        case "if_compare":
          emit(depth, `if ${value(p.a, "if")} ${p.op} ${value(p.b, "if")}:`);
          walk(b.body, depth + 1);
          break;
        case "if_label":
          emit(depth, `if v_${p.var} == ${pyString(p.label)}:`);
          walk(b.body, depth + 1);
          break;
        case "if_button":
          claim(p.pin, "in");
          imports.add("Pin");
          // Buttons wire the pin to ground with the internal pull-up on,
          // so a press reads 0.
          emit(depth, `if ${pv(p.pin, "in")}.value() == ${p.state === "pressed" ? 0 : 1}:`);
          walk(b.body, depth + 1);
          break;
        case "set_pin":
          claim(p.pin, "out");
          imports.add("Pin");
          emit(depth, `${pv(p.pin, "out")}.value(${p.value === "on" ? 1 : 0})`);
          break;
        case "toggle_pin":
          claim(p.pin, "out");
          imports.add("Pin");
          emit(depth, `${pv(p.pin, "out")}.toggle()`);
          break;
        case "pwm":
          claim(p.pin, "pwm");
          imports.add("Pin");
          imports.add("PWM");
          emit(depth, `${pv(p.pin, "pwm")}.duty_u16(${Math.round((p.percent * 65535) / 100)})`);
          break;
        case "print_analog":
          claim(p.pin, "adc");
          imports.add("Pin");
          imports.add("ADC");
          emit(depth, `print(${pv(p.pin, "adc")}.read_u16())`);
          break;
        case "wait":
          needTime = true;
          emit(depth, `time.sleep(${pyNumber(p.seconds)})`);
          break;
        case "print":
          emit(depth, `print(${pyString(p.text)})`);
          break;
        case "print_value":
          emit(depth, `print(${value(p.value)})`);
          break;
        case "set_var":
          asNumber(p.var, "let");
          emit(depth, `v_${p.var} = ${value(p.value, "let")}`);
          break;
        case "change_var":
          asNumber(p.var, "change");
          emit(depth, `v_${p.var} = v_${p.var} + ${value(p.by, "change")}`);
          break;
        case "read": {
          const part = usePart(p.part, "in", "read");
          asNumber(p.into, "read");
          if (part) emit(depth, `v_${p.into} = ${readExpr(part)}`);
          else emit(depth, "pass");
          break;
        }
        case "set_part": {
          const part = usePart(p.part, "out", "set");
          if (part) emit(depth, writeLine(part, value(p.value, "set")));
          else emit(depth, "pass");
          break;
        }
        case "show_text": {
          const part = usePart(p.part, "display", "show on");
          if (!part) {
            emit(depth, "pass");
            break;
          }
          helpers.add("show");
          emit(depth, `_show(p_${part.id}, ${p.line}, ${template(p.text)})`);
          break;
        }
        case "clear_display": {
          const part = usePart(p.part, "display", "clear");
          if (!part) {
            emit(depth, "pass");
            break;
          }
          emit(depth, `p_${part.id}.fill(0)`);
          emit(depth, `p_${part.id}.show()`);
          break;
        }
        case "read_imu": {
          const part = usePart(p.part, "imu", "read motion");
          asNumber(p.into, "read motion");
          if (part) emit(depth, `v_${p.into} = p_${part.id}.read(${pyString(p.axis)})`);
          else emit(depth, "pass");
          break;
        }
        case "pixels_fill":
        case "pixel_set": {
          const part = usePart(p.part, "pixels", b.type === "pixels_fill" ? "light all pixels" : "light pixel");
          if (!part) {
            emit(depth, "pass");
            break;
          }
          const n = PART_TYPES.neopixel.count;
          if (b.type === "pixels_fill") emit(depth, `p_${part.id}.fill(${rgb(p)})`);
          else emit(depth, `p_${part.id}[int(${value(p.index, "light pixel")}) % ${n}] = ${rgb(p)}`);
          emit(depth, `p_${part.id}.write()`);
          break;
        }
        case "classify": {
          const model = models.find((m) => m.name === p.model);
          if (!p.model) err('choose a model in every "AI: classify" block');
          else if (!model) err(`there is no AI model called ${p.model}; add it in AI`);
          if (!model) {
            emit(depth, "pass");
            break;
          }
          if (!usedModels.has(model.name)) {
            try {
              usedModels.set(model.name, train(model));
            } catch (e) {
              err(e.message);
              usedModels.set(model.name, null);
            }
          }
          emit(depth, `v_${p.into} = _classify(_m_${model.name}, [${model.inputs.map((i) => `v_${i}`).join(", ")}])`);
          break;
        }
        default:
          err(`unknown block type: ${b.type}`);
      }
    }
  };
  walk(blocks, 0);

  // Parts: board checks (including clashes with pin blocks), then setup.
  const setup = [];
  // One I2C object per SDA/SCL pair: a hardware controller when the pair is
  // one of the board's I2C buses, SoftI2C (any two pins) otherwise.
  const buses = new Map();
  const i2cVar = (part) => {
    const key = `${part.pins.sda}_${part.pins.scl}`;
    if (!buses.has(key)) {
      const name = `i2c_${key}`;
      const bus = prof ? i2cBus(prof, part.pins.sda, part.pins.scl) : null;
      const args = `sda=Pin(${pinArg(part.pins.sda)}), scl=Pin(${pinArg(part.pins.scl)}), freq=400000`;
      imports.add("Pin");
      imports.add(bus === null ? "SoftI2C" : "I2C");
      setup.push(`${name} = ${bus === null ? `SoftI2C(${args})` : `I2C(${bus}, ${args})`}`);
      buses.set(key, name);
    }
    return buses.get(key);
  };
  if (prof) {
    const pinOwners = new Map([...pinModes.keys()].map((pin) => [pin, "a pin block"]));
    for (const e of checkHardware(hardware, prof, pinOwners)) err(e);
  }
  for (const part of hardware) {
    const pin = (role) => pinArg(part.pins[role]);
    const v = partVar(part, "pin");
    switch (part.type) {
      case "led":
        if (ledPwm(part)) {
          imports.add("Pin");
          imports.add("PWM");
          setup.push(`${v} = PWM(Pin(${pin("pin")}))`, `${v}.freq(1000)`, `${v}.duty_u16(0)`);
        } else {
          imports.add("Pin");
          setup.push(`${v} = Pin(${pin("pin")}, Pin.OUT, value=0)`);
        }
        break;
      case "relay":
      case "digital_out":
        imports.add("Pin");
        setup.push(`${v} = Pin(${pin("pin")}, Pin.OUT, value=0)`);
        break;
      case "pwm_out":
      case "buzzer":
        imports.add("Pin");
        imports.add("PWM");
        setup.push(`${v} = PWM(Pin(${pin("pin")}))`, `${v}.freq(1000)`, `${v}.duty_u16(0)`);
        break;
      case "servo": {
        imports.add("Pin");
        imports.add("PWM");
        const s = partVar(part, "signal");
        setup.push(`${s} = PWM(Pin(${pin("signal")}))`, `${s}.freq(50)`);
        break;
      }
      case "motor": {
        imports.add("Pin");
        imports.add("PWM");
        const sp = partVar(part, "speed");
        const dr = partVar(part, "direction");
        setup.push(`${sp} = PWM(Pin(${pin("speed")}))`, `${sp}.freq(1000)`, `${sp}.duty_u16(0)`, `${dr} = Pin(${pin("direction")}, Pin.OUT, value=0)`);
        break;
      }
      case "button":
        imports.add("Pin");
        setup.push(`${v} = Pin(${pin("pin")}, Pin.IN, Pin.PULL_UP)`);
        break;
      case "pir":
      case "digital_in":
        imports.add("Pin");
        setup.push(`${v} = Pin(${pin("pin")}, Pin.IN)`);
        break;
      case "potentiometer":
      case "light":
      case "temperature":
      case "analog_in":
        imports.add("Pin");
        imports.add("ADC");
        setup.push(`${v} = ADC(Pin(${pin("pin")})${prof?.adcAtten11db ? ", atten=ADC.ATTN_11DB" : ""})`);
        break;
      case "distance":
        imports.add("Pin");
        setup.push(`${partVar(part, "trigger")} = Pin(${pin("trigger")}, Pin.OUT, value=0)`, `${partVar(part, "echo")} = Pin(${pin("echo")}, Pin.IN)`);
        break;
      case "oled":
        helpers.add("ssd1306");
        setup.push(`p_${part.id} = SSD1306_I2C(128, 64, ${i2cVar(part)})`);
        break;
      case "imu":
        helpers.add("imu");
        needMath = true;
        setup.push(`p_${part.id} = _MPU(${i2cVar(part)})`);
        break;
      case "neopixel":
        imports.add("Pin");
        needNeoPixel = true;
        setup.push(`p_${part.id} = NeoPixel(Pin(${pin("pin")}), ${PART_TYPES.neopixel.count})`);
        break;
      default:
        break;
    }
  }
  for (const [pin, mode] of pinModes) {
    if (mode === "out") setup.push(`${pv(pin, mode)} = Pin(${pinArg(pin)}, Pin.OUT)`);
    if (mode === "in") setup.push(`${pv(pin, mode)} = Pin(${pinArg(pin)}, Pin.IN, Pin.PULL_UP)`);
    if (mode === "adc") setup.push(`${pv(pin, mode)} = ADC(Pin(${pinArg(pin)})${prof?.adcAtten11db ? ", atten=ADC.ATTN_11DB" : ""})`);
    if (mode === "pwm") setup.push(`${pv(pin, mode)} = PWM(Pin(${pinArg(pin)}))`, `${pv(pin, mode)}.freq(1000)`);
  }

  const head = [`# Generated by the ${GENERATOR} for the ${boardName}`];
  const order = ["Pin", "ADC", "PWM", "I2C", "SoftI2C", "time_pulse_us"].filter((n) => imports.has(n));
  if (order.length) head.push(`from machine import ${order.join(", ")}`);
  if (needNeoPixel) head.push("from neopixel import NeoPixel");
  if (needMath) head.push("import math");
  if (needTime) head.push("import time");

  const parts = [head.join("\n")];
  if (helpers.has("servo_range")) helpers.delete("servo");
  // The OLED driver first (it defines classes the helpers use), then the rest.
  const helperCode = [...helpers].sort((a, b) => (a === "ssd1306" ? -1 : b === "ssd1306" ? 1 : a.localeCompare(b))).map((h) => HELPERS[h]);
  const trained = [...usedModels.entries()].filter(([, t]) => t);
  if (trained.length) helperCode.push(PY_CLASSIFY);
  if (helperCode.length) parts.push(helperCode.join("\n\n"));
  if (trained.length) parts.push(trained.map(([name, t]) => pythonModel(name, t)).join("\n"));
  if (setup.length) parts.push(setup.join("\n"));
  if (vars.size) parts.push([...vars].sort().map((v) => `v_${v} = 0`).join("\n"));
  parts.push(body.join("\n"));
  return { code: `${parts.join("\n\n")}\n`, errors };
}

// ---------------------------------------------------------------------------
// Project <-> .EoStudio file
// ---------------------------------------------------------------------------

export function newProject({ name = "My project", board = "pico", blocks = [], starter = "", hardware = [], models = [], profile = null } = {}) {
  const now = new Date().toISOString();
  return { name, board, profile, mode: "blocks", blocks, hardware, models, code: "", starter, created: now, modified: now };
}

// The program a project runs: the generated code in blocks mode, the
// hand-written code in code mode.
export function projectCode(project) {
  if (project.mode === "code") return { code: project.code, errors: [] };
  return generateMicroPython(project.blocks, project.board, {
    hardware: project.hardware || [],
    models: project.models || [],
    profile: project.profile || null,
  });
}

function stripIds(blocks) {
  return blocks.map((b) => {
    const out = { type: b.type, params: { ...b.params } };
    if (b.body) out.body = stripIds(b.body);
    return out;
  });
}

// Same keys, in the same order, as EoStudioProject.to_dict().
export function toEoStudio(project) {
  const { code } = projectCode(project);
  return {
    name: project.name,
    project_name: project.name,
    version: "1.0.0",
    author: "",
    created: project.created,
    modified: project.modified,
    scenes: {},
    active_scene: "",
    // The hardware design: one entry per part, with the pins it uses.
    components: (project.hardware || []).map((p) => ({ id: p.id, type: p.type, pins: { ...p.pins }, ...(p.settings ? { settings: { ...p.settings } } : {}) })),
    metadata: {
      launchpad: {
        format: FORMAT_VERSION,
        generator: GENERATOR,
        board: project.board,
        ...(project.profile ? { profile: project.profile } : {}),
        mode: project.mode,
        starter: project.starter || "",
        blocks: stripIds(project.blocks),
        models: (project.models || []).map((m) => ({ ...m, examples: m.examples.map((e) => ({ ...e, values: [...e.values] })) })),
        code,
      },
    },
    settings: { ...DESKTOP_SETTINGS },
  };
}

// A project name safe to show and to use as a file name stem: control
// characters (Unicode category Cc) become spaces, then it is trimmed and cut.
export function cleanName(name) {
  const s = typeof name === "string" ? name.replace(/\p{Cc}/gu, " ").trim() : "";
  return (s || "Untitled").slice(0, LIMITS.maxNameLength);
}

function cleanDate(value, fallback) {
  return typeof value === "string" && !Number.isNaN(Date.parse(value)) ? value : fallback;
}

// In code mode the blocks are what "Blocks" goes back to, so they are kept. They
// do not run then: ones this version cannot read must not stop the file opening.
function readBlocks(raw, mode) {
  try {
    return sanitizeBlocks(raw);
  } catch (err) {
    if (mode === "blocks") throw err;
    return [];
  }
}

// Reads a parsed .EoStudio object. Only files carrying launchpad metadata
// are accepted; a desktop project without it is reported, not guessed at.
export function fromEoStudio(data) {
  if (!data || typeof data !== "object" || Array.isArray(data)) {
    throw new Error("not an EoStudio project file");
  }
  const lp = data.metadata && typeof data.metadata === "object" ? data.metadata.launchpad : undefined;
  if (!lp || typeof lp !== "object") {
    throw new Error("this EoStudio project has no launchpad program (open it in desktop EoStudio)");
  }
  if (lp.format !== FORMAT_VERSION) {
    throw new Error(`unsupported launchpad format: ${String(lp.format).slice(0, 20)}`);
  }
  let profile = null;
  if (lp.profile != null) {
    profile = validateProfile(lp.profile);
    if (profile.id !== lp.board) throw new Error("the board profile does not match the board");
  } else if (!Object.hasOwn(BOARDS, lp.board)) {
    throw new Error(`unknown board: ${String(lp.board).slice(0, 40)}`);
  }
  const mode = lp.mode === "code" ? "code" : "blocks";
  const code = typeof lp.code === "string" ? lp.code : "";
  if (code.length > LIMITS.maxCodeLength) throw new Error("the program is too long");
  const now = new Date().toISOString();
  return {
    name: cleanName(data.project_name || data.name),
    board: lp.board,
    profile,
    mode,
    blocks: readBlocks(lp.blocks ?? [], mode),
    hardware: sanitizeHardware(data.components ?? []),
    models: sanitizeModels(lp.models ?? []),
    code: mode === "code" ? code : "",
    starter: typeof lp.starter === "string" ? lp.starter.slice(0, 40) : "",
    created: cleanDate(data.created, now),
    modified: cleanDate(data.modified, now),
  };
}

export function parseProjectFile(text) {
  if (typeof text !== "string") throw new Error("the file could not be read as text");
  if (text.length > LIMITS.maxImportBytes) throw new Error("the file is larger than 1 MB");
  let data;
  try {
    data = JSON.parse(text);
  } catch {
    throw new Error("the file is not valid JSON");
  }
  return fromEoStudio(data);
}

export function safeFileName(name, ext) {
  const base = String(name).replace(/[^A-Za-z0-9._-]+/g, "-").replace(/^-+|-+$/g, "") || "project";
  return `${base.slice(0, 60)}${ext}`;
}

// ---------------------------------------------------------------------------
// MicroPython raw REPL
// ---------------------------------------------------------------------------

export const CTRL = Object.freeze({ A: "\x01", B: "\x02", C: "\x03", D: "\x04" });

// Stop whatever is running, then enter the raw REPL.
export const ENTER_RAW = `\r${CTRL.C}${CTRL.C}${CTRL.A}`;
// Interrupt the program and return to the normal REPL.
export const STOP = `${CTRL.C}${CTRL.C}${CTRL.B}`;

// Bytes that execute `code` once the board is in the raw REPL.
export function rawExec(code) {
  return `${code.replace(/\r\n/g, "\n")}${CTRL.D}`;
}

// A program that writes `code` to the board as main.py, which MicroPython
// runs at every power-up. The file is written in pieces so no single line
// sent to the board is very long.
export function saveMainScript(code, chunk = 512) {
  const lines = ['f = open("main.py", "w")'];
  for (let i = 0; i < code.length; i += chunk) {
    lines.push(`f.write(${pyString(code.slice(i, i + chunk))})`);
  }
  lines.push("f.close()");
  lines.push(`print("Saved main.py (${code.length} characters)")`);
  return `${lines.join("\n")}\n`;
}

// Removes raw-REPL protocol noise from the board's output so the console
// shows only what the program printed (and any traceback). Feed it text as it
// arrives; it holds back a partial token split across two reads.
export class ReplFilter {
  static TOKENS = ["raw REPL; CTRL-B to exit\r\n>", "\x04>", "\x04"];

  constructor() {
    this.buf = "";
    this.dropOk = false;
  }

  // Call just before sending a program: the board acknowledges it with "OK".
  expectOk() {
    this.dropOk = true;
  }

  push(text) {
    this.buf += text;
    let out = "";
    for (;;) {
      if (this.dropOk) {
        if (this.buf.length < 2 && "OK".startsWith(this.buf)) break;
        if (this.buf.startsWith("OK")) this.buf = this.buf.slice(2);
        this.dropOk = false;
      }
      let at = -1;
      let tok = "";
      for (const t of ReplFilter.TOKENS) {
        const i = this.buf.indexOf(t);
        if (i !== -1 && (at === -1 || i < at || (i === at && t.length > tok.length))) {
          at = i;
          tok = t;
        }
      }
      if (at === -1) break;
      // A shorter token at the very end may be the start of a longer one
      // ("\x04" then ">"): wait for the next read before deciding.
      const rest = this.buf.slice(at);
      if (ReplFilter.TOKENS.some((t) => t.length > rest.length && t.startsWith(rest))) {
        out += this.buf.slice(0, at);
        this.buf = rest;
        return this.finish(out, true);
      }
      out += this.buf.slice(0, at);
      this.buf = this.buf.slice(at + tok.length);
    }
    return this.finish(out, false);
  }

  finish(out, held) {
    if (held) {
      // this.buf is already the held-back token start.
      return this.normalise(out);
    }
    // Keep a tail that could be the start of a token, or a "\r" whose "\n"
    // has not arrived yet.
    let keep = this.buf.endsWith("\r") ? 1 : 0;
    for (const t of [...ReplFilter.TOKENS, ...(this.dropOk ? ["OK"] : [])]) {
      for (let n = Math.min(t.length - 1, this.buf.length); n > keep; n -= 1) {
        if (this.buf.endsWith(t.slice(0, n))) {
          keep = n;
          break;
        }
      }
    }
    out += this.buf.slice(0, this.buf.length - keep);
    this.buf = this.buf.slice(this.buf.length - keep);
    return this.normalise(out);
  }

  normalise(out) {
    // A "\r" left at the end of out would be lost from the "\r\n" pair, so
    // hold it back with the buffer.
    if (out.endsWith("\r")) {
      this.buf = `\r${this.buf}`;
      out = out.slice(0, -1);
    }
    return out.replace(/\r\n/g, "\n");
  }
}
