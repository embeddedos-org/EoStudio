// Virtual board: runs a block program in the page, with the same meaning as
// the MicroPython that generateMicroPython() writes for it. Pure logic; the
// caller supplies the clock, the outputs and the inputs, so tests drive it
// with a fake clock and the page drives the 3D board with it.

import { BLOCK_TYPES, PLACEHOLDER, generateMicroPython } from "./core.js";
import { PART_TYPES } from "./hw.js";
import { classify, train } from "./ai.js";

// Pin -> "out" | "in" | "pwm" | "adc", for drawing the parts a program uses.
export function pinPlan(blocks) {
  const plan = new Map();
  const walk = (list) => {
    for (const b of list) {
      const p = b.params || {};
      if (b.type === "set_pin" || b.type === "toggle_pin") plan.set(p.pin, plan.get(p.pin) || "out");
      if (b.type === "pwm") plan.set(p.pin, "pwm");
      if (b.type === "if_button") plan.set(p.pin, "in");
      if (b.type === "print_analog") plan.set(p.pin, "adc");
      if (b.body) walk(b.body);
    }
  };
  walk(blocks);
  return plan;
}

// Numbers as MicroPython on these boards has them: an int, or a 32-bit float
// (both the rp2 and esp32 ports use single precision). { n, f } with f true
// for floats; AI labels are plain strings.
export const num = (n, f) => ({ n: f ? Math.fround(n) : n, f });
const isNum = (v) => v !== null && typeof v === "object" && "n" in v;
export function pyFormat(v) {
  if (!isNum(v)) return String(v);
  if (!v.f) return String(v.n);
  if (!Number.isFinite(v.n)) return v.n > 0 ? "inf" : v.n < 0 ? "-inf" : "nan";
  let s = v.n.toPrecision(7);
  if (s.includes("e")) {
    const [m, e] = s.split("e");
    s = `${m.includes(".") ? m.replace(/0+$/, "").replace(/\.$/, "") : m}e${e[0] === "-" ? "-" : "+"}${e.replace(/^[+-]/, "").padStart(2, "0")}`;
    return s;
  }
  if (s.includes(".")) s = s.replace(/0+$/, "").replace(/\.$/, ".0");
  else s += ".0"; // e.g. 1234567 (7 significant digits, no point yet)
  return s;
}

export class Stopped extends Error {
  constructor() {
    super("stopped");
    this.name = "Stopped";
  }
}

// A loop body that never waits would spin the page; after this many
// statements without a wait the simulator yields for one frame.
const YIELD_EVERY = 200;
const FRAME_MS = 16;

export class Simulator {
  /**
   * @param {object} io
   * @param {(ms:number)=>Promise<void>} io.sleep   resolves after ms
   * @param {(pin:string, level:number)=>void} io.output  level 0..1
   * @param {(text:string)=>void} io.print
   * @param {(pin:string)=>boolean} io.pressed     is the button on pin held
   * @param {(pin:string)=>number} io.analog       0..65535
   * @param {(part:object)=>number} [io.readPart]  value of an input part
   * @param {(part:object, value:number)=>void} [io.writePart]  drive an output part
   * @param {(part:object, row:number|null, text:string)=>void} [io.display]  OLED line (row null = clear)
   * @param {(part:object, axis:string)=>number} [io.readImu]  IMU reading
   * @param {(part:object, index:number|null, rgb:number[])=>void} [io.pixels]  NeoPixel (index null = all)
   */
  constructor(io) {
    this.io = io;
    this.levels = new Map();
    this.vars = new Map();
    this.parts = new Map();
    this.models = new Map();
    this.stopped = false;
    this.sinceYield = 0;
  }

  stop() {
    this.stopped = true;
  }

  // Runs to the end (or until stop()). Rejects with the program's problems
  // if generateMicroPython would refuse it, so both paths agree.
  async run(blocks, board = "pico", { hardware = [], models = [], profile = null } = {}) {
    const { errors } = generateMicroPython(blocks, board, { hardware, models, profile });
    if (errors.length) throw new Error(errors.join("; "));
    this.parts = new Map(hardware.map((p) => [p.id, p]));
    for (const m of models) {
      try {
        this.models.set(m.name, { model: m, trained: train(m) });
      } catch {
        // Only models a classify block uses must train; generate() checked those.
      }
    }
    for (const part of hardware) if (this.io.writePart && ["led", "relay", "buzzer", "servo", "motor", "digital_out", "pwm_out"].includes(part.type)) this.io.writePart(part, part.type === "servo" ? 90 : 0);
    for (const [pin, mode] of pinPlan(blocks)) {
      if (mode === "out" || mode === "pwm") this.set(pin, 0);
    }
    try {
      await this.block(blocks);
      return "finished";
    } catch (err) {
      if (err instanceof Stopped) return "stopped";
      throw err;
    }
  }

  // A literal (int, or float if it has a decimal point), or a variable (int
  // 0 until set, as in the generated code). Returns { n, f } or a label.
  typed(v) {
    if (typeof v === "number") return num(v, !Number.isInteger(v));
    if (/^-?\d/.test(v)) return num(Number(v), String(v).includes("."));
    return this.vars.has(v) ? this.vars.get(v) : num(0, false);
  }

  // A variable as a plain number for the page (AI panel readings), or null
  // if it is unset or holds a label.
  numberOf(name) {
    if (!this.vars.has(name)) return null;
    const v = this.vars.get(name);
    return isNum(v) ? v.n : null;
  }

  // The plain number of a value (labels compare as text elsewhere).
  value(v) {
    const t = this.typed(v);
    return isNum(t) ? t.n : t;
  }

  set(pin, level) {
    this.levels.set(pin, level);
    this.io.output(pin, level);
  }

  async tick() {
    if (this.stopped) throw new Stopped();
    this.sinceYield += 1;
    if (this.sinceYield >= YIELD_EVERY) {
      this.sinceYield = 0;
      await this.io.sleep(FRAME_MS);
      if (this.stopped) throw new Stopped();
    }
  }

  async block(list) {
    for (const b of list) {
      await this.tick();
      const p = b.params;
      switch (b.type) {
        case "forever":
          for (;;) {
            await this.block(b.body);
            await this.tick();
          }
        case "repeat":
          for (let i = 0; i < p.times; i += 1) await this.block(b.body);
          break;
        case "if_button": {
          const down = Boolean(this.io.pressed(p.pin));
          if (down === (p.state === "pressed")) await this.block(b.body);
          break;
        }
        case "set_pin":
          this.set(p.pin, p.value === "on" ? 1 : 0);
          break;
        case "toggle_pin":
          this.set(p.pin, this.levels.get(p.pin) ? 0 : 1);
          break;
        case "pwm":
          this.set(p.pin, p.percent / 100);
          break;
        case "wait":
          this.sinceYield = 0;
          await this.io.sleep(p.seconds * 1000);
          if (this.stopped) throw new Stopped();
          break;
        case "print":
          this.io.print(`${p.text}\n`);
          break;
        case "if_compare": {
          const a = this.value(p.a);
          const c = this.value(p.b);
          // Python compares int and float by value; both are numbers here.
          const ok = { "<": a < c, "<=": a <= c, ">": a > c, ">=": a >= c, "==": a === c, "!=": a !== c }[p.op];
          if (ok) await this.block(b.body);
          break;
        }
        case "if_label":
          if (this.vars.get(p.var) === p.label) await this.block(b.body);
          break;
        case "set_var":
          this.vars.set(p.var, this.typed(p.value));
          break;
        case "change_var": {
          const a = this.typed(p.var);
          const c = this.typed(p.by);
          const f = a.f || c.f;
          this.vars.set(p.var, num(a.n + c.n, f));
          break;
        }
        case "print_value":
          this.io.print(`${pyFormat(this.typed(p.value))}\n`);
          break;
        case "read": {
          const part = this.parts.get(p.part);
          const raw = Number(this.io.readPart ? this.io.readPart(part) : 0);
          // round(x) gives an int; round(x, 1) and the distance helper give floats.
          const float = part && (part.type === "temperature" || part.type === "distance");
          this.vars.set(p.into, float ? num(Math.round(raw * 10) / 10, true) : num(Math.round(raw), false));
          break;
        }
        case "set_part":
          this.io.writePart?.(this.parts.get(p.part), Number(this.value(p.value)));
          break;
        case "show_text": {
          const text = p.text.replace(PLACEHOLDER, (_, name) => pyFormat(this.typed(name)));
          this.io.display?.(this.parts.get(p.part), p.line, text.slice(0, 16));
          break;
        }
        case "clear_display":
          this.io.display?.(this.parts.get(p.part), null, "");
          break;
        case "read_imu":
          this.vars.set(p.into, num(Number(this.io.readImu ? this.io.readImu(this.parts.get(p.part), p.axis) : 0), true));
          break;
        case "pixels_fill":
        case "pixel_set": {
          const c = (v) => Math.max(0, Math.min(255, Math.trunc(Number(this.value(v)))));
          const n = PART_TYPES.neopixel.count;
          const index = b.type === "pixel_set" ? ((Math.trunc(Number(this.value(p.index))) % n) + n) % n : null;
          this.io.pixels?.(this.parts.get(p.part), index, [c(p.r), c(p.g), c(p.b)]);
          break;
        }
        case "classify": {
          const m = this.models.get(p.model);
          this.vars.set(p.into, classify(m.trained, m.model.inputs.map((i) => Number(this.value(i)))));
          break;
        }
        case "print_analog":
          this.io.print(`${Math.round(Math.max(0, Math.min(65535, this.io.analog(p.pin))))}\n`);
          break;
        default:
          if (!BLOCK_TYPES[b.type]) throw new Error(`unknown block type: ${b.type}`);
      }
    }
  }
}
