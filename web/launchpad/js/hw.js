// Hardware model: board profiles and the parts library. Pure data and logic
// (no DOM), tested under `node --test`.
//
// A board profile describes any MicroPython board as data: its pins and what
// each can do, how to install firmware, how to find it over USB, and how to
// draw it. Built-in profiles cover the Raspberry Pi Pico family and the
// ESP32 DevKitC; any other board can be added by importing a profile file
// (see profiles/README.md), which validateProfile() checks.
//
// A part type describes a component as data plus the MicroPython it needs.
// Generic digital, PWM and analog parts cover devices the library does not
// name. Pin facts come from the boards' published pinouts and data sheets.

export const CAPS = Object.freeze(["in", "out", "pwm", "adc"]);
export const IDENT = /^[a-z][a-z0-9_]{0,23}$/;
const PY_KEYWORDS = new Set(
  "and as assert async await break class continue def del elif else except false finally for from global if import in is lambda none nonlocal not or pass raise return true try while with yield print".split(" "),
);

export function isIdent(s) {
  return typeof s === "string" && IDENT.test(s) && !PY_KEYWORDS.has(s);
}

// --- Board profiles -------------------------------------------------------------

function picoProfile(id, name, chip, drive, firmware) {
  const pins = {};
  for (let n = 0; n <= 28; n += 1) {
    if (n >= 23 && n <= 25) continue; // not on the edge pads
    pins[`GP${n}`] = n >= 26 ? { id: n, caps: ["in", "out", "pwm", "adc"], adc: n - 26 } : { id: n, caps: ["in", "out", "pwm"] };
  }
  pins.LED = { id: "LED", caps: ["out"] };
  for (const p of ["GND", "AGND", "VBUS", "VSYS", "3V3", "3V3_EN", "ADC_VREF", "RUN"]) pins[p] = { caps: [] };
  return {
    id,
    name,
    chip,
    runtime: "micropython",
    usb: [{ usbVendorId: 0x2e8a }],
    led: "LED",
    // Hardware I2C: each bus can use these SDA/SCL pins (RP2040 and RP2350
    // data sheets, GPIO function table).
    i2c: [
      { bus: 0, sda: ["GP0", "GP4", "GP8", "GP12", "GP16", "GP20"], scl: ["GP1", "GP5", "GP9", "GP13", "GP17", "GP21"] },
      { bus: 1, sda: ["GP2", "GP6", "GP10", "GP14", "GP18", "GP26"], scl: ["GP3", "GP7", "GP11", "GP15", "GP19", "GP27"] },
    ],
    // RP2040 boards can run on the in-browser chip emulator (js/emulator.js);
    // the on-board LED is GPIO25 there.
    emulator: chip === "RP2040" ? { chip: "rp2040", ledGpio: 25 } : null,
    firmware: {
      url: firmware,
      steps: [
        "Unplug the board. Hold down BOOTSEL and plug the USB cable in, then let go.",
        `A drive called ${drive} appears on your computer.`,
        "Download the MicroPython .uf2 file for your board and drag it onto that drive.",
        "The board restarts by itself. Click Connect and choose the board.",
      ],
    },
    layout: {
      style: "pico",
      width: 21,
      length: 51,
      left: ["GP0", "GP1", "GND", "GP2", "GP3", "GP4", "GP5", "GND", "GP6", "GP7", "GP8", "GP9", "GND", "GP10", "GP11", "GP12", "GP13", "GND", "GP14", "GP15"],
      right: ["VBUS", "VSYS", "GND", "3V3_EN", "3V3", "ADC_VREF", "GP28", "AGND", "GP27", "GP26", "RUN", "GP22", "GND", "GP21", "GP20", "GP19", "GP18", "GND", "GP17", "GP16"],
    },
    pins,
  };
}

// ESP32-DevKitC (38-pin): GPIO34-39 are input-only; ADC1 (GPIO32-39) works
// with Wi-Fi on, ADC2 does not, so only ADC1 is offered; GPIO6-11 drive the
// flash and GPIO1/3 carry the REPL, so they are reserved.
function esp32Profile() {
  const pins = {};
  const io = [0, 2, 4, 5, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23, 25, 26, 27, 32, 33];
  // ADC1 channel numbers (ESP32 data sheet).
  const adc1 = { 36: 0, 37: 1, 38: 2, 39: 3, 32: 4, 33: 5, 34: 6, 35: 7 };
  for (const n of io) pins[`GPIO${n}`] = n >= 32 ? { id: n, caps: ["in", "out", "pwm", "adc"], adc: adc1[n] } : { id: n, caps: ["in", "out", "pwm"] };
  // Input-only pins with no internal pull-up/down resistors.
  for (const n of [34, 35, 36, 39]) pins[`GPIO${n}`] = { id: n, caps: ["in", "adc"], adc: adc1[n], noPull: true };
  for (const n of [1, 3, 6, 7, 8, 9, 10, 11]) pins[`GPIO${n}`] = { caps: [] };
  for (const p of ["GND", "3V3", "5V", "EN"]) pins[p] = { caps: [] };
  return {
    id: "esp32_devkitc",
    name: "ESP32 DevKitC",
    chip: "ESP32",
    runtime: "micropython",
    usb: [{ usbVendorId: 0x10c4 }, { usbVendorId: 0x1a86 }, { usbVendorId: 0x0403 }],
    led: null,
    // Strapping pins: usable, but a part holding one at power-up can stop the
    // board booting, so automatic pin choice leaves them till last.
    avoid: ["GPIO0", "GPIO2", "GPIO12", "GPIO15"],
    // The ESP32 ADC reads 0-1 V by default; 11 dB attenuation covers about
    // 0-3.1 V, the range of a 3.3 V sensor (MicroPython esp32 ADC docs).
    adcAtten11db: true,
    // The ESP32's I2C controllers route to any input/output pin.
    i2c: [0, 1].map((bus) => ({ bus, sda: io.map((n) => `GPIO${n}`), scl: io.map((n) => `GPIO${n}`) })),
    emulator: null,
    firmware: {
      url: "https://micropython.org/download/ESP32_GENERIC/",
      steps: [
        "Download the MicroPython .bin file for ESP32 from micropython.org.",
        "Install esptool (pip install esptool) and plug the board in.",
        "Erase it: esptool.py --chip esp32 erase_flash",
        "Flash it: esptool.py --chip esp32 write_flash -z 0x1000 <file>.bin",
        "Press EN to restart, then click Connect and choose the board.",
      ],
    },
    layout: {
      style: "module",
      width: 28,
      length: 54,
      left: ["3V3", "EN", "GPIO36", "GPIO39", "GPIO34", "GPIO35", "GPIO32", "GPIO33", "GPIO25", "GPIO26", "GPIO27", "GPIO14", "GPIO12", "GND", "GPIO13", "GPIO9", "GPIO10", "GPIO11", "5V"],
      right: ["GND", "GPIO23", "GPIO22", "GPIO1", "GPIO3", "GPIO21", "GND", "GPIO19", "GPIO18", "GPIO5", "GPIO17", "GPIO16", "GPIO4", "GPIO0", "GPIO2", "GPIO15", "GPIO8", "GPIO7", "GPIO6"],
    },
    pins,
  };
}

export const BOARD_PROFILES = Object.freeze({
  pico: picoProfile("pico", "Raspberry Pi Pico", "RP2040", "RPI-RP2", "https://micropython.org/download/RPI_PICO/"),
  pico_w: picoProfile("pico_w", "Raspberry Pi Pico W", "RP2040", "RPI-RP2", "https://micropython.org/download/RPI_PICO_W/"),
  pico2: picoProfile("pico2", "Raspberry Pi Pico 2", "RP2350", "RP2350", "https://micropython.org/download/RPI_PICO2/"),
  pico2_w: picoProfile("pico2_w", "Raspberry Pi Pico 2 W", "RP2350", "RP2350", "https://micropython.org/download/RPI_PICO2_W/"),
  esp32_devkitc: esp32Profile(),
});

const LIMIT = { pins: 80, name: 48, steps: 8, step: 200, row: 40 };

// Checks a profile from an imported file. Returns a clean copy or throws.
export function validateProfile(raw) {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) throw new Error("a board profile must be a JSON object");
  const str = (v, max, what) => {
    if (typeof v !== "string" || !v.trim() || v.length > max) throw new Error(`${what} must be text of up to ${max} characters`);
    return v.replace(/\p{Cc}/gu, " ").trim();
  };
  const id = str(raw.id, 32, "id");
  if (!/^[a-z0-9_]+$/.test(id)) throw new Error("id may contain only a-z, 0-9 and _");
  if (Object.hasOwn(BOARD_PROFILES, id)) throw new Error(`id ${id} is a built-in board`);
  if (raw.runtime !== "micropython") throw new Error('runtime must be "micropython"');
  if (!raw.pins || typeof raw.pins !== "object") throw new Error("pins must be an object");
  const names = Object.keys(raw.pins);
  if (names.length === 0 || names.length > LIMIT.pins) throw new Error(`a board needs 1 to ${LIMIT.pins} pins`);
  const pins = {};
  for (const name of names) {
    if (!/^[A-Za-z0-9_]{1,12}$/.test(name)) throw new Error(`pin name ${name.slice(0, 20)} is not valid`);
    const p = raw.pins[name] || {};
    const caps = Array.isArray(p.caps) ? [...new Set(p.caps)] : [];
    for (const c of caps) if (!CAPS.includes(c)) throw new Error(`pin ${name}: unknown capability ${String(c).slice(0, 12)}`);
    if (caps.length) {
      const okId = (Number.isInteger(p.id) && p.id >= 0 && p.id < 1000) || (typeof p.id === "string" && /^[A-Za-z0-9_]{1,12}$/.test(p.id));
      if (!okId) throw new Error(`pin ${name}: id must be a pin number or a short name`);
    }
    pins[name] = caps.length ? { id: p.id, caps } : { caps: [] };
    if (caps.includes("adc") && Number.isInteger(p.adc) && p.adc >= 0 && p.adc < 32) pins[name].adc = p.adc;
    if (caps.includes("in") && p.noPull === true) pins[name].noPull = true;
  }
  const usb = Array.isArray(raw.usb)
    ? raw.usb.slice(0, 4).map((u) => {
        if (!u || !Number.isInteger(u.usbVendorId) || u.usbVendorId < 0 || u.usbVendorId > 0xffff) throw new Error("usb entries need a usbVendorId");
        return { usbVendorId: u.usbVendorId };
      })
    : [];
  const led = raw.led == null ? null : str(raw.led, 12, "led");
  const i2c = Array.isArray(raw.i2c)
    ? raw.i2c.slice(0, 4).map((b) => {
        if (!b || !Number.isInteger(b.bus) || b.bus < 0 || b.bus > 3) throw new Error("i2c entries need a bus number 0-3");
        const list = (v, what) => {
          if (!Array.isArray(v)) throw new Error(`i2c bus ${b.bus}: ${what} must list pins`);
          for (const n of v) if (!pins[n]) throw new Error(`i2c bus ${b.bus}: ${String(n).slice(0, 12)} is not a pin`);
          return [...v];
        };
        return { bus: b.bus, sda: list(b.sda, "sda"), scl: list(b.scl, "scl") };
      })
    : [];
  const avoid = Array.isArray(raw.avoid) ? raw.avoid.filter((n) => typeof n === "string" && pins[n]).slice(0, LIMIT.pins) : [];
  if (led && !pins[led]?.caps.includes("out")) throw new Error("led must name an output pin");
  const fw = raw.firmware || {};
  let url = "";
  if (fw.url != null) {
    url = str(fw.url, 200, "firmware.url");
    if (!/^https:\/\/[^\s"'<>]+$/.test(url)) throw new Error("firmware.url must be an https link");
  }
  const steps = Array.isArray(fw.steps) ? fw.steps.slice(0, LIMIT.steps).map((s) => str(s, LIMIT.step, "a firmware step")) : [];
  const lay = raw.layout || {};
  const row = (r, what) => {
    if (!Array.isArray(r) || r.length > LIMIT.row) throw new Error(`layout.${what} must list up to ${LIMIT.row} pins`);
    for (const n of r) if (!pins[n]) throw new Error(`layout.${what}: ${String(n).slice(0, 12)} is not a pin`);
    return [...r];
  };
  const left = row(lay.left ?? names.slice(0, Math.ceil(names.length / 2)), "left");
  const right = row(lay.right ?? names.slice(Math.ceil(names.length / 2)), "right");
  const dim = (v, def) => (Number.isFinite(v) && v >= 10 && v <= 120 ? v : def);
  return {
    id,
    name: str(raw.name, LIMIT.name, "name"),
    chip: raw.chip == null ? "MCU" : str(raw.chip, 24, "chip"),
    runtime: "micropython",
    usb,
    led,
    avoid,
    i2c,
    adcAtten11db: raw.adcAtten11db === true,
    emulator: null,
    firmware: { url, steps },
    layout: { style: lay.style === "module" ? "module" : "pico", width: dim(lay.width, 24), length: dim(lay.length, 52), left, right },
    pins,
    custom: true,
  };
}

// "sda" and "scl" need a pin that can be both read and driven: any such pin
// works through SoftI2C, and the generator uses a hardware bus when the pair
// matches one (i2cBus()).
export function pinHas(profile, pin, cap) {
  const caps = profile?.pins?.[pin]?.caps;
  if (!caps) return false;
  if (cap === "sda" || cap === "scl") return caps.includes("in") && caps.includes("out");
  return caps.includes(cap);
}

// The hardware I2C bus whose pins include this SDA/SCL pair, or null.
export function i2cBus(profile, sda, scl) {
  const b = (profile.i2c || []).find((x) => x.sda.includes(sda) && x.scl.includes(scl));
  return b ? b.bus : null;
}

export function pinsWith(profile, cap) {
  return Object.keys(profile.pins).filter((p) => pinHas(profile, p, cap));
}

// --- Parts library -----------------------------------------------------------------
//
// pins: the roles a part needs and the capability each role's pin must have.
// io: "out" parts are driven with a value (`range`, `unit`), "in" parts are
// read and give a value. sim: the simulator's input range for "in" parts.

export const PART_TYPES = Object.freeze({
  led: { label: "LED", group: "Outputs", io: "out", pins: [{ role: "pin", cap: "out" }], range: [0, 100], unit: "% brightness" },
  relay: { label: "Relay", group: "Outputs", io: "out", pins: [{ role: "pin", cap: "out" }], range: [0, 1], unit: "0 off / 1 on" },
  buzzer: { label: "Buzzer", group: "Outputs", io: "out", pins: [{ role: "pin", cap: "pwm" }], range: [0, 5000], unit: "Hz (0 = silent)" },
  // Servos differ in the pulse they take for each end (an SG90 is rated
  // 1000-2000 us, many others 500-2500), so both ends are settings. The two
  // ranges never overlap, so the pulse at 0 degrees is always the shorter.
  servo: {
    label: "Servo",
    group: "Motion",
    io: "out",
    pins: [{ role: "signal", cap: "pwm" }],
    range: [0, 180],
    unit: "degrees",
    settings: [
      { key: "min_us", label: "pulse at 0°", unit: "µs", min: 400, max: 1400, default: 500 },
      { key: "max_us", label: "pulse at 180°", unit: "µs", min: 1600, max: 2600, default: 2500 },
    ],
  },
  motor: {
    label: "DC motor",
    group: "Motion",
    io: "out",
    pins: [
      { role: "speed", cap: "pwm" },
      { role: "direction", cap: "out" },
    ],
    range: [-100, 100],
    unit: "% speed (negative = reverse)",
  },
  button: { label: "Button", group: "Inputs", io: "in", pins: [{ role: "pin", cap: "in" }], sim: [0, 1], unit: "1 pressed" },
  pir: { label: "Motion sensor (PIR)", group: "Inputs", io: "in", pins: [{ role: "pin", cap: "in" }], sim: [0, 1], unit: "1 motion" },
  potentiometer: { label: "Potentiometer", group: "Sensors", io: "in", pins: [{ role: "pin", cap: "adc" }], sim: [0, 100], unit: "%" },
  light: { label: "Light sensor", group: "Sensors", io: "in", pins: [{ role: "pin", cap: "adc" }], sim: [0, 100], unit: "% light" },
  temperature: { label: "Temperature (TMP36)", group: "Sensors", io: "in", pins: [{ role: "pin", cap: "adc" }], sim: [-10, 50], unit: "°C" },
  distance: {
    label: "Distance (ultrasonic)",
    group: "Sensors",
    io: "in",
    pins: [
      { role: "trigger", cap: "out" },
      { role: "echo", cap: "in" },
    ],
    sim: [2, 200],
    unit: "cm",
  },
  oled: {
    label: "OLED display 128×64 (SSD1306, I²C)",
    group: "Devices",
    io: "display",
    bus: { kind: "i2c", addr: 0x3c },
    pins: [
      { role: "sda", cap: "sda" },
      { role: "scl", cap: "scl" },
    ],
    unit: "8 lines of 16 characters",
  },
  imu: {
    label: "Motion sensor IMU (MPU-6050, I²C)",
    group: "Devices",
    io: "imu",
    bus: { kind: "i2c", addr: 0x68 },
    pins: [
      { role: "sda", cap: "sda" },
      { role: "scl", cap: "scl" },
    ],
    sim: [-90, 90],
    unit: "° tilt, g, °/s",
  },
  neopixel: {
    label: "RGB LED strip (NeoPixel, WS2812)",
    group: "Devices",
    io: "pixels",
    pins: [{ role: "pin", cap: "out" }],
    count: 8,
    unit: "8 RGB pixels",
  },
  digital_in: { label: "Any digital input", group: "Generic", io: "in", pins: [{ role: "pin", cap: "in" }], sim: [0, 1], unit: "0 / 1" },
  analog_in: { label: "Any analog sensor", group: "Generic", io: "in", pins: [{ role: "pin", cap: "adc" }], sim: [0, 100], unit: "%" },
  digital_out: { label: "Any digital output", group: "Generic", io: "out", pins: [{ role: "pin", cap: "out" }], range: [0, 1], unit: "0 / 1" },
  pwm_out: { label: "Any PWM output", group: "Generic", io: "out", pins: [{ role: "pin", cap: "pwm" }], range: [0, 100], unit: "% duty" },
});

export function partsOfIo(hardware, io) {
  return hardware.filter((p) => PART_TYPES[p.type]?.io === io);
}

// Validates a parts list from untrusted input (structure only); returns a
// clean copy. Board-specific checks are in checkHardware().
export function sanitizeHardware(raw) {
  if (raw == null) return [];
  if (!Array.isArray(raw) || raw.length > 32) throw new Error("hardware must be a list of up to 32 parts");
  const seen = new Set();
  return raw.map((p) => {
    if (!p || typeof p !== "object") throw new Error("a part must be an object");
    const spec = PART_TYPES[p.type];
    if (!spec) throw new Error(`unknown part type: ${String(p.type).slice(0, 24)}`);
    if (!isIdent(p.id) || p.id.includes("__")) throw new Error(`part name ${String(p.id).slice(0, 24)} must be a lowercase name like led1 (no double underscore)`);
    if (seen.has(p.id)) throw new Error(`two parts are called ${p.id}`);
    seen.add(p.id);
    const pins = {};
    for (const { role } of spec.pins) {
      const v = p.pins?.[role];
      if (typeof v !== "string" || !/^[A-Za-z0-9_]{1,12}$/.test(v)) throw new Error(`${p.id}: choose a pin for ${role}`);
      pins[role] = v;
    }
    if (p.settings != null && (typeof p.settings !== "object" || Array.isArray(p.settings))) throw new Error(`${p.id}: settings must be an object`);
    // Only settings that differ from the default are kept, so a project
    // that never changed one saves exactly as it did before settings existed.
    const settings = {};
    for (const s of spec.settings || []) {
      const v = p.settings?.[s.key];
      if (v === undefined || v === s.default) continue;
      if (!Number.isInteger(v) || v < s.min || v > s.max) throw new Error(`${p.id}: ${s.label} must be a whole number from ${s.min} to ${s.max} ${s.unit}`);
      settings[s.key] = v;
    }
    return Object.keys(settings).length ? { id: p.id, type: p.type, pins, settings } : { id: p.id, type: p.type, pins };
  });
}

// A part's settings with the defaults filled in.
export function partSettings(part) {
  const out = {};
  for (const s of PART_TYPES[part.type]?.settings || []) out[s.key] = part.settings?.[s.key] ?? s.default;
  return out;
}

export const IMU_AXES = Object.freeze(["pitch", "roll", "ax", "ay", "az", "gx", "gy", "gz"]);

// Board-specific checks: each pin exists, can do what the role needs, and is
// used once. Returns a list of problems (empty when the design is valid).
export function checkHardware(hardware, profile, extraPins = new Map()) {
  const errors = [];
  const owner = new Map([...extraPins].map(([pin, id]) => [pin, { id, kind: null }]));
  // Two devices at one address on one bus would answer together.
  const addrs = new Map();
  for (const part of hardware) {
    const b = PART_TYPES[part.type].bus;
    if (b?.kind !== "i2c") continue;
    const key = `${part.pins.sda}/${part.pins.scl}/${b.addr}`;
    if (addrs.has(key)) errors.push(`${addrs.get(key)} and ${part.id} share I2C address 0x${b.addr.toString(16)} on one bus`);
    else addrs.set(key, part.id);
  }
  for (const part of hardware) {
    const spec = PART_TYPES[part.type];
    for (const { role, cap } of spec.pins) {
      const pin = part.pins[role];
      if (!profile.pins[pin]) {
        errors.push(`${part.id}: ${profile.name} has no pin ${pin}`);
        continue;
      }
      if (!pinHas(profile, pin, cap)) {
        const what = { in: "read inputs", out: "drive outputs", pwm: "do PWM", adc: "read analog values" }[cap];
        errors.push(`${part.id}: ${pin} on the ${profile.name} cannot ${what}`);
      }
      if (part.type === "button" && profile.pins[pin]?.noPull) errors.push(`${part.id}: ${pin} has no internal pull-up; use another pin, or an external 10 k pull-up with "Any digital input"`);
      // I2C devices share their bus: the same SDA (or SCL) pin may serve
      // several I2C parts, but nothing else.
      const kind = spec.bus?.kind === "i2c" ? `i2c-${role}` : null;
      const prev = owner.get(pin);
      if (prev && !(kind && prev.kind === kind)) errors.push(`${pin} is used by both ${prev.id ?? prev} and ${part.id}`);
      else if (!prev) owner.set(pin, { id: part.id, kind });
    }
  }
  return errors;
}

// RP2040 and RP2350: GPIO 0-31 share eight PWM slices, and the pins of a slice
// have one frequency. Null for other chips and pins.
function pwmSlice(profile, pin) {
  const id = profile.pins[pin]?.id;
  return /^RP2(040|350)/.test(profile.chip) && Number.isInteger(id) && id < 32 ? (id >> 1) & 7 : null;
}

// The PWM frequency the generated program sets for a part's pin, or null if it
// uses none. A buzzer changes its frequency with every tone.
function pwmFreq(type, role, profile, pin) {
  if (type === "servo") return 50;
  if (type === "buzzer") return "tone";
  if (type === "pwm_out" || (type === "motor" && role === "speed")) return 1000;
  return type === "led" && pinHas(profile, pin, "pwm") ? 1000 : null;
}

// Whether `pin` can run PWM for this part next to the parts already placed.
// Pins 16 apart are the same output of a slice, so they never can.
function pwmFits(type, role, profile, pin, hardware) {
  const freq = pwmFreq(type, role, profile, pin);
  const slice = pwmSlice(profile, pin);
  if (freq === null || slice === null) return true;
  return !hardware.some((p) =>
    PART_TYPES[p.type].pins.some(({ role: r }) => {
      const f = pwmFreq(p.type, r, profile, p.pins[r]);
      if (f === null || pwmSlice(profile, p.pins[r]) !== slice) return false;
      return f !== freq || f === "tone" || (profile.pins[p.pins[r]].id - profile.pins[pin].id) % 2 === 0;
    }),
  );
}

// Suggests free pins for a new part, or null when the board has none left.
export function autoPins(type, profile, hardware, extraUsed = []) {
  if (PART_TYPES[type].bus?.kind === "i2c") return autoI2cPins(profile, hardware, extraUsed);
  const used = new Set(extraUsed);
  for (const p of hardware) for (const v of Object.values(p.pins)) used.add(v);
  const pins = {};
  for (const { role, cap } of PART_TYPES[type].pins) {
    // Prefer a pin that can do only what is needed, so ADC pins stay free.
    // Prefer, in order: pins that do only what is needed (so ADC pins stay
    // free for sensors) and are not strapping pins; then either; then any.
    const avoid = new Set(profile.avoid || []);
    const able = pinsWith(profile, cap).filter((p) => !used.has(p) && p !== profile.led && !(type === "button" && profile.pins[p].noPull));
    // A pin whose PWM would disturb another part is the last resort.
    const fits = able.filter((p) => pwmFits(type, role, profile, p, hardware));
    const free = fits.length ? fits : able;
    const plain = free.filter((p) => !(cap !== "adc" && pinHas(profile, p, "adc")));
    const pick = plain.find((p) => !avoid.has(p)) ?? free.find((p) => !avoid.has(p)) ?? plain[0] ?? free[0];
    if (!pick) return null;
    pins[role] = pick;
    used.add(pick);
  }
  return pins;
}

// An I2C part joins the bus another I2C part already uses; otherwise it takes
// a free hardware-bus pin pair (strapping pins last), or any two free pins.
function autoI2cPins(profile, hardware, extraUsed) {
  const existing = hardware.find((p) => PART_TYPES[p.type].bus?.kind === "i2c");
  if (existing) return { sda: existing.pins.sda, scl: existing.pins.scl };
  const used = new Set(extraUsed);
  for (const p of hardware) for (const v of Object.values(p.pins)) used.add(v);
  const avoid = new Set(profile.avoid || []);
  const ok = (p) => !used.has(p) && p !== profile.led && pinHas(profile, p, "sda");
  for (const pass of [0, 1]) {
    for (const b of profile.i2c || []) {
      const sda = b.sda.filter(ok).filter((p) => pass || !avoid.has(p));
      const scl = b.scl.filter(ok).filter((p) => pass || !avoid.has(p));
      for (const a of sda) {
        const c = scl.find((x) => x !== a);
        if (c) return { sda: a, scl: c };
      }
    }
  }
  const free = Object.keys(profile.pins).filter(ok);
  return free.length >= 2 ? { sda: free[0], scl: free[1] } : null;
}

export function nextPartId(type, hardware) {
  const base = { neopixel: "strip", oled: "screen", potentiometer: "pot", temperature: "temp", digital_in: "input", analog_in: "sensor", digital_out: "output", pwm_out: "pwm" }[type] || type;
  for (let n = 1; ; n += 1) {
    const id = `${base}${n}`;
    if (!hardware.some((p) => p.id === id)) return id;
  }
}
