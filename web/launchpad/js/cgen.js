// C/EoS export: turns the same blocks and hardware design into an EmbeddedOS
// (EoS) C application built with ebuild/CMake. Pure logic, tested under
// `node --test` (and, when an EoS checkout is present, compiled against the
// real EoS headers).
//
// The EoS API used (eos/hal/include/eos/hal.h, hal_extended.h):
//   eos_hal_init, eos_delay_ms, eos_gpio_init/write/read/toggle,
//   eos_adc_init/read/read_mv, eos_pwm_init/set_duty/set_freq,
//   eos_i2c_init/write/write_reg/read_reg; printf for the console.
//
// Targets:
//   esp32 - the EoS ESP32 port (boards/esp32): ADC channel n = ADC1 channel n,
//           PWM channel n (0-3) drives EOS_BOARD_PWM_GPIOS[n], I2C pins set by
//           EOS_BOARD_I2Cn_SDA_GPIO / _SCL_GPIO. The project sets those from
//           the design.
//   host  - a native build (EoS hal_linux.c / stubs) to test program logic on
//           a PC; pins do nothing useful there.
// EoS has no RP2040/RP2350 HAL yet, so Pico boards export for the host only.

import { PART_TYPES, isIdent, partSettings } from "./hw.js";
import { PLACEHOLDER, programVars, resolveProfile } from "./core.js";
import { train } from "./ai.js";
import { FONT8X8_H } from "./drivers/font8x8.js";

export const C_TARGETS = Object.freeze({
  esp32: { label: "ESP32 (EoS esp32 port)", board: "esp32", pwmChannels: 4, profiles: ["esp32_devkitc"] },
  host: { label: "Host PC (logic test build)", board: null, pwmChannels: 16, profiles: null },
});

export function cTargetsFor(profile) {
  return Object.entries(C_TARGETS)
    .filter(([, t]) => !t.profiles || t.profiles.includes(profile.id))
    .map(([id]) => id);
}

// A C string literal; everything outside printable ASCII is an octal escape.
export function cString(s) {
  let out = '"';
  for (const ch of String(s)) {
    const c = ch.codePointAt(0);
    if (ch === "\\" || ch === '"') out += `\\${ch}`;
    else if (ch === "\n") out += "\\n";
    else if (c >= 0x20 && c < 0x7f && ch !== "?") out += ch;
    else for (const b of new TextEncoder().encode(ch)) out += `\\${b.toString(8).padStart(3, "0")}`;
  }
  return `${out}"`;
}

// Text for a C comment or a YAML/Markdown line: no comment terminator, no
// control characters.
export const commentSafe = (s) => String(s).replace(/\p{Cc}/gu, " ").replace(/\*\//g, "* /").replace(/\/\*/g, "/ *");

const cNum = (n) => {
  const s = String(Number(n));
  return /[.e]/.test(s) ? s : `${s}.0`;
};

const OLED_C = `/* SSD1306 128x64 over EoS I2C: init sequence as in micropython-lib's driver. */
static uint8_t oled_fb[1 + 1024];
static void oled_cmd(uint8_t port, uint8_t c)
{
    uint8_t b[2] = { 0x80, c };
    eos_i2c_write(port, 0x3C, b, 2);
}
static void oled_flush(uint8_t port)
{
    static const uint8_t win[] = { 0x21, 0, 127, 0x22, 0, 7 };
    for (size_t i = 0; i < sizeof win; i++) oled_cmd(port, win[i]);
    oled_fb[0] = 0x40;
    eos_i2c_write(port, 0x3C, oled_fb, sizeof oled_fb);
}
static void oled_init(uint8_t port)
{
    static const uint8_t init[] = { 0xAE, 0x20, 0x00, 0x40, 0xA1, 0xA8, 63, 0xC8, 0xD3, 0x00, 0xDA, 0x12,
                                    0xD5, 0x80, 0xD9, 0xF1, 0xDB, 0x30, 0x81, 0xFF, 0xA4, 0xA6, 0xAD, 0x30,
                                    0x8D, 0x14, 0xAF };
    for (size_t i = 0; i < sizeof init; i++) oled_cmd(port, init[i]);
    memset(oled_fb, 0, sizeof oled_fb);
    oled_flush(port);
}
static void oled_line(uint8_t port, int row, const char *text)
{
    uint8_t *line = &oled_fb[1 + row * 128];
    memset(line, 0, 128);
    for (int i = 0; i < 16 && text[i]; i++) {
        unsigned char ch = (unsigned char)text[i];
        if (ch < 32 || ch > 127) ch = 127;
        memcpy(&line[i * 8], &font_petme128_8x8[(ch - 32) * 8], 8);
    }
    oled_flush(port);
}`;

const OLED_CLEAR_C = `static void oled_clear(uint8_t port)
{
    memset(oled_fb, 0, sizeof oled_fb);
    oled_flush(port);
}`;

const IMU_C = `/* MPU-6050: wake it, read big-endian 16-bit registers (+-2 g, +-250 deg/s). */
static double imu_reg(uint8_t port, uint8_t reg)
{
    uint8_t b[2] = { 0, 0 };
    eos_i2c_read_reg(port, 0x68, reg, b, 2);
    return (double)(int16_t)((b[0] << 8) | b[1]);
}
static void imu_init(uint8_t port)
{
    uint8_t zero = 0;
    eos_i2c_write_reg(port, 0x68, 0x6B, &zero, 1);
}
static double imu_read(uint8_t port, const char *axis)
{
    if (!strcmp(axis, "pitch") || !strcmp(axis, "roll")) {
        double x = imu_reg(port, 0x3B) / 16384.0, y = imu_reg(port, 0x3D) / 16384.0, z = imu_reg(port, 0x3F) / 16384.0;
        double deg = !strcmp(axis, "pitch") ? atan2(-x, sqrt(y * y + z * z)) : atan2(y, z);
        return round(deg * 1800.0 / M_PI) / 10.0;
    }
    static const char *names[] = { "ax", "ay", "az", "gx", "gy", "gz" };
    for (int i = 0; i < 6; i++)
        if (!strcmp(axis, names[i])) {
            double v = imu_reg(port, (uint8_t)(0x3B + 2 * (i % 3) + (i >= 3 ? 8 : 0)));
            return i < 3 ? round(v / 16384.0 * 1000.0) / 1000.0 : round(v / 131.0 * 10.0) / 10.0;
        }
    return 0.0;
}`;

// HC-SR04 on the ESP32 port: a 10 us trigger pulse, then the echo's high time
// measured with the CPU cycle counter (EOS_ESP32_CPU_MHZ cycles per us).
const DISTANCE_C = `static uint32_t us_since(uint32_t t0)
{
    return (eos_esp32_ccount() - t0) / EOS_ESP32_CPU_MHZ;
}
static double distance_cm(uint16_t trig, uint16_t echo)
{
    eos_gpio_write(trig, false);
    uint32_t t = eos_esp32_ccount();
    while (us_since(t) < 2U) {}
    eos_gpio_write(trig, true);
    t = eos_esp32_ccount();
    while (us_since(t) < 10U) {}
    eos_gpio_write(trig, false);
    t = eos_esp32_ccount();
    while (!eos_gpio_read(echo))
        if (us_since(t) > 30000U) return -1.0;
    t = eos_esp32_ccount();
    while (eos_gpio_read(echo))
        if (us_since(t) > 30000U) return -1.0;
    return round(us_since(t) * 0.0343 / 2.0 * 10.0) / 10.0;
}`;

const CLASSIFY_C = `static const char *classify(const double *x, int n, const double *means, const double *stds,
                            const double *cents, const char *const *labels, int k)
{
    int best = 0;
    double best_d = 1e30;
    for (int c = 0; c < k; c++) {
        double d = 0.0;
        for (int i = 0; i < n; i++) {
            double t = (x[i] - means[i]) / stds[i] - cents[c * n + i];
            d += t * t;
        }
        if (d < best_d) {
            best_d = d;
            best = c;
        }
    }
    return labels[best];
}`;

/**
 * @returns {{ files: Record<string,string>, errors: string[], name: string }}
 */
export function generateEosC(blocks, board, { hardware = [], models = [], profile = null, target = "host", name = "launchpad_app" } = {}) {
  const prof = resolveProfile(board, profile);
  const errors = [];
  const err = (m) => {
    if (!errors.includes(m)) errors.push(m);
  };
  const T = C_TARGETS[target];
  if (!T) err(`unknown C target: ${target}`);
  if (!prof) err(`unknown board: ${board}`);
  if (T && prof && T.profiles && !T.profiles.includes(prof.id)) err(`the EoS ${target} target is for ${T.profiles.join(", ")}, not the ${prof.name}`);
  const app = String(name).toLowerCase().replace(/[^a-z0-9_]+/g, "_").replace(/^_+|_+$/g, "").slice(0, 40) || "launchpad_app";

  const gpioNum = (pin) => {
    const id = prof?.pins?.[pin]?.id;
    if (!Number.isInteger(id)) {
      err(`${pin} has no GPIO number EoS can use${pin === prof?.led ? " (use a numbered pin for the LED)" : ""}`);
      return 0;
    }
    return id;
  };

  // Variable types: labels from AI models are strings, everything else a double.
  const strVars = new Set();
  const walkTypes = (list) => {
    for (const b of list) {
      if (b.type === "classify") strVars.add(b.params.into);
      if (b.body) walkTypes(b.body);
    }
  };
  walkTypes(blocks);
  const vars = programVars(blocks, models);
  const num = (v, where) => {
    if (isIdent(v)) {
      if (strVars.has(v)) err(`${v} holds an AI label (text), so it cannot be used as a number in "${where}"`);
      return `v_${v}`;
    }
    return cNum(v);
  };

  const partById = new Map(hardware.map((p) => [p.id, p]));
  const gpioInit = new Map(); // gpio -> mode
  const useGpio = (gpio, mode) => {
    const prev = gpioInit.get(gpio);
    if (prev && prev !== mode) err(`GPIO${gpio} is used both as ${prev} and ${mode}`);
    gpioInit.set(gpio, mode);
  };
  const pwm = new Map(); // gpio -> { ch, freq }
  const usePwm = (gpio, freq) => {
    if (!pwm.has(gpio)) pwm.set(gpio, { ch: pwm.size, freq });
    return pwm.get(gpio).ch;
  };
  const adc = new Map(); // channel -> pin
  const useAdc = (pin) => {
    const ch = prof?.pins?.[pin]?.adc;
    if (!Number.isInteger(ch)) {
      err(`${pin} has no ADC channel number in the ${prof?.name} profile`);
      return 0;
    }
    adc.set(ch, pin);
    return ch;
  };
  const i2cPorts = new Map(); // "sda/scl" -> { port, sda, scl }
  const useI2c = (part) => {
    const key = `${part.pins.sda}/${part.pins.scl}`;
    if (!i2cPorts.has(key)) i2cPorts.set(key, { port: i2cPorts.size, sda: gpioNum(part.pins.sda), scl: gpioNum(part.pins.scl) });
    return i2cPorts.get(key).port;
  };
  const helpers = new Set();
  let needMath = false;

  // Per-part setup, done once.
  const setupDone = new Set();
  const setup = [];
  const partSetup = (part) => {
    if (setupDone.has(part.id)) return;
    setupDone.add(part.id);
    const g = (role) => gpioNum(part.pins[role]);
    switch (part.type) {
      case "led":
      case "pwm_out":
        usePwm(g("pin"), 1000);
        break;
      case "buzzer":
        usePwm(g("pin"), 1000);
        break;
      case "servo":
        usePwm(g("signal"), 50);
        break;
      case "motor":
        usePwm(g("speed"), 1000);
        useGpio(g("direction"), "output");
        break;
      case "relay":
      case "digital_out":
        useGpio(g("pin"), "output");
        break;
      case "button":
        useGpio(g("pin"), "input-pullup");
        break;
      case "pir":
      case "digital_in":
        useGpio(g("pin"), "input");
        break;
      case "potentiometer":
      case "light":
      case "analog_in":
      case "temperature":
        useAdc(part.pins.pin);
        break;
      case "oled":
        helpers.add("oled");
        setup.push(`oled_init(${useI2c(part)});`);
        break;
      case "imu":
        helpers.add("imu");
        needMath = true;
        setup.push(`imu_init(${useI2c(part)});`);
        break;
      case "distance":
        // EoS has no portable microsecond timer; the ESP32 port's CPU cycle
        // counter (eos_esp32_ccount, boards/esp32/board_esp32.h) times the echo.
        if (target !== "esp32") err(`${part.id}: timing the ultrasonic echo needs the ESP32 port's cycle counter; export for esp32 or use MicroPython`);
        else {
          helpers.add("distance");
          needMath = true;
          useGpio(g("trigger"), "output");
          useGpio(g("echo"), "input");
        }
        break;
      case "neopixel":
        err(`${part.id}: NeoPixel strips need a board-specific bit-timing driver that EoS does not have yet; use MicroPython for this part`);
        break;
      default:
        err(`${part.id}: ${part.type} is not supported in C yet`);
    }
  };
  const getPart = (id, io) => {
    const part = partById.get(id);
    if (!part) {
      err(id ? `there is no part called ${id}` : "choose a part in every part block");
      return null;
    }
    if (PART_TYPES[part.type].io !== io) {
      err(`${id} cannot be used that way`);
      return null;
    }
    partSetup(part);
    return part;
  };

  const readExpr = (part) => {
    const g = (role) => gpioNum(part.pins[role]);
    switch (part.type) {
      case "button":
        return `(eos_gpio_read(${g("pin")}) ? 0.0 : 1.0)`;
      case "pir":
      case "digital_in":
        return `(eos_gpio_read(${g("pin")}) ? 1.0 : 0.0)`;
      case "potentiometer":
      case "light":
      case "analog_in":
        needMath = true;
        return `round(eos_adc_read(${useAdc(part.pins.pin)}) * 100.0 / 4095.0)`;
      case "temperature":
        needMath = true;
        return `round(((double)eos_adc_read_mv(${useAdc(part.pins.pin)}) - 500.0)) / 10.0`;
      case "distance":
        return `distance_cm(${g("trigger")}, ${g("echo")})`;
      default:
        return "0.0";
    }
  };

  const writeLines = (part, val) => {
    const g = (role) => gpioNum(part.pins[role]);
    switch (part.type) {
      case "led":
      case "pwm_out":
        helpers.add("pct");
        return [`eos_pwm_set_duty(${usePwm(g("pin"), 1000)}, pct_x10(${val}));`];
      case "relay":
      case "digital_out":
        return [`eos_gpio_write(${g("pin")}, (${val}) > 0.0);`];
      case "buzzer":
        helpers.add("tone");
        return [`tone(${usePwm(g("pin"), 1000)}, ${val});`];
      case "servo":
        helpers.add("servo");
        return [`servo(${usePwm(g("signal"), 50)}, ${val}, ${partSettings(part).min_us}.0, ${partSettings(part).max_us}.0);`];
      case "motor":
        helpers.add("motor");
        return [`motor(${usePwm(g("speed"), 1000)}, ${g("direction")}, ${val});`];
      default:
        return [];
    }
  };

  const textFmt = (text) => {
    let fmt = "";
    const args = [];
    let last = 0;
    for (const m of text.matchAll(PLACEHOLDER)) {
      fmt += text.slice(last, m.index).replace(/%/g, "%%");
      fmt += strVars.has(m[1]) ? "%s" : "%g";
      args.push(`v_${m[1]}`);
      last = m.index + m[0].length;
    }
    fmt += text.slice(last).replace(/%/g, "%%");
    return { fmt, args };
  };

  const body = [];
  let loopVar = 0;
  const walk = (list, depth) => {
    const pad = "    ".repeat(depth);
    const emit = (s) => body.push(pad + s);
    for (const b of list) {
      const p = b.params;
      switch (b.type) {
        case "forever":
          emit("for (;;) {");
          walk(b.body, depth + 1);
          emit("}");
          break;
        case "repeat": {
          const i = `i${loopVar++}`;
          emit(`for (int ${i} = 0; ${i} < ${p.times}; ${i}++) {`);
          walk(b.body, depth + 1);
          emit("}");
          break;
        }
        case "wait":
          emit(`eos_delay_ms(${Math.round(p.seconds * 1000)}U);`);
          break;
        case "if_compare":
          emit(`if (${num(p.a, "if")} ${p.op} ${num(p.b, "if")}) {`);
          walk(b.body, depth + 1);
          emit("}");
          break;
        case "if_label":
          if (!strVars.has(p.var)) err(`"if ${p.var} is ${p.label}" needs ${p.var} to come from an AI classify block`);
          emit(`if (strcmp(v_${p.var}, ${cString(p.label)}) == 0) {`);
          walk(b.body, depth + 1);
          emit("}");
          break;
        case "set_var":
          if (strVars.has(p.var)) err(`${p.var} holds an AI label, so "let" cannot set it to a number`);
          emit(`v_${p.var} = ${num(p.value, "let")};`);
          break;
        case "change_var":
          emit(`v_${p.var} = ${num(p.var, "change")} + ${num(p.by, "change")};`);
          break;
        case "print":
          emit(`printf("%s\\n", ${cString(p.text)});`);
          break;
        case "print_value":
          if (isIdent(p.value) && strVars.has(p.value)) emit(`printf("%s\\n", v_${p.value});`);
          else emit(`printf("%g\\n", ${num(p.value, "print value")});`);
          break;
        case "read": {
          const part = getPart(p.part, "in");
          if (strVars.has(p.into)) err(`${p.into} holds an AI label, so "read" cannot store a number in it`);
          if (part) emit(`v_${p.into} = ${readExpr(part)};`);
          break;
        }
        case "set_part": {
          const part = getPart(p.part, "out");
          if (part) writeLines(part, num(p.value, "set")).forEach(emit);
          break;
        }
        case "show_text": {
          const part = getPart(p.part, "display");
          if (!part) break;
          const { fmt, args } = textFmt(p.text);
          emit("{");
          emit("    char text[48];");
          emit(`    snprintf(text, sizeof text, ${cString(fmt)}${args.map((a) => `, ${a}`).join("")});`);
          emit(`    oled_line(${useI2c(part)}, ${p.line}, text);`);
          emit("}");
          break;
        }
        case "clear_display": {
          const part = getPart(p.part, "display");
          if (part) {
            helpers.add("oled_clear");
            emit(`oled_clear(${useI2c(part)});`);
          }
          break;
        }
        case "read_imu": {
          const part = getPart(p.part, "imu");
          if (strVars.has(p.into)) err(`${p.into} holds an AI label, so "read motion" cannot store a number in it`);
          if (part) emit(`v_${p.into} = imu_read(${useI2c(part)}, ${cString(p.axis)});`);
          break;
        }
        case "pixels_fill":
        case "pixel_set": {
          const part = partById.get(p.part);
          if (part) partSetup(part);
          else err("choose a part in every pixel block");
          break;
        }
        case "classify": {
          const model = models.find((m) => m.name === p.model);
          if (!model) {
            err(`there is no AI model called ${p.model}`);
            break;
          }
          try {
            train(model);
          } catch (e) {
            err(e.message);
            break;
          }
          helpers.add("classify");
          helpers.add(`model:${model.name}`);
          emit(`{`);
          emit(`    const double x[] = { ${model.inputs.map((i) => num(i, "AI")).join(", ")} };`);
          emit(`    v_${p.into} = classify_${model.name}(x);`);
          emit(`}`);
          break;
        }
        case "if_button": {
          const gpio = gpioNum(p.pin);
          useGpio(gpio, "input-pullup");
          emit(`if (eos_gpio_read(${gpio}) == ${p.state === "pressed" ? "false" : "true"}) {`);
          walk(b.body, depth + 1);
          emit("}");
          break;
        }
        case "set_pin": {
          const gpio = gpioNum(p.pin);
          useGpio(gpio, "output");
          emit(`eos_gpio_write(${gpio}, ${p.value === "on" ? "true" : "false"});`);
          break;
        }
        case "toggle_pin": {
          const gpio = gpioNum(p.pin);
          useGpio(gpio, "output");
          emit(`eos_gpio_toggle(${gpio});`);
          break;
        }
        case "pwm":
          emit(`eos_pwm_set_duty(${usePwm(gpioNum(p.pin), 1000)}, ${p.percent * 10});`);
          break;
        case "print_analog":
          emit(`printf("%u\\n", (unsigned)eos_adc_read(${useAdc(p.pin)}));`);
          break;
        default:
          err(`${b.type} is not supported in C yet`);
      }
    }
  };
  walk(blocks, 1);
  // Parts no block uses still get set up, so outputs start in a known state.
  for (const part of hardware) partSetup(part);

  if (T && pwm.size > T.pwmChannels) err(`the EoS ${target} port has ${T.pwmChannels} PWM channels; this design needs ${pwm.size}`);
  for (const gpio of pwm.keys()) if (gpioInit.has(gpio)) err(`GPIO${gpio} is used both as PWM and as a plain pin`);
  for (const [, pin] of adc) if (gpioInit.has(gpioNum(pin))) err(`${pin} is used both as an analog input and a plain pin`);

  const H = [];
  H.push(`/* Generated by the EoStudio Web Launchpad for the ${commentSafe(prof?.name ?? board)}; EoS target: ${target}. */`);
  H.push("#include <eos/hal.h>", "#include <eos/hal_extended.h>", "#include <stdbool.h>", "#include <stdint.h>", "#include <stdio.h>", "#include <string.h>");
  if (needMath || helpers.has("servo")) H.push("#include <math.h>");
  if (helpers.has("distance")) H.push("#include <board_esp32.h>");
  if (helpers.has("imu")) H.push("#ifndef M_PI", "#define M_PI 3.14159265358979323846", "#endif");
  H.push("");
  if (helpers.has("oled")) H.push(FONT8X8_H.replace(/^\/\*[\s\S]*?\*\/\s*/, "/* font_petme128_8x8: MicroPython, MIT licence, (c) 2013, 2014 Damien P. George */\n").trim(), "", OLED_C, "");
  if (helpers.has("oled_clear")) H.push(OLED_CLEAR_C, "");
  if (helpers.has("imu")) H.push(IMU_C, "");
  if (helpers.has("pct")) H.push("static uint16_t pct_x10(double v)\n{\n    return (uint16_t)(v < 0.0 ? 0.0 : v > 100.0 ? 1000.0 : v * 10.0);\n}", "");
  if (helpers.has("tone")) H.push("static void tone(uint8_t ch, double hz)\n{\n    if (hz > 0.0) {\n        eos_pwm_set_freq(ch, (uint32_t)hz);\n        eos_pwm_set_duty(ch, 500);\n    } else {\n        eos_pwm_set_duty(ch, 0);\n    }\n}", "");
  if (helpers.has("servo")) H.push("static void servo(uint8_t ch, double deg, double lo_us, double hi_us)\n{\n    deg = deg < 0.0 ? 0.0 : deg > 180.0 ? 180.0 : deg;\n    /* lo_us at 0 degrees to hi_us at 180, of a 20 ms period, in tenths of a percent */\n    eos_pwm_set_duty(ch, (uint16_t)lround((lo_us + deg * (hi_us - lo_us) / 180.0) / 20000.0 * 1000.0));\n}", "");
  if (helpers.has("motor")) H.push("static void motor(uint8_t ch, uint16_t dir_pin, double speed)\n{\n    speed = speed < -100.0 ? -100.0 : speed > 100.0 ? 100.0 : speed;\n    eos_gpio_write(dir_pin, speed < 0.0);\n    eos_pwm_set_duty(ch, (uint16_t)((speed < 0.0 ? -speed : speed) * 10.0));\n}", "");
  if (helpers.has("distance")) H.push(DISTANCE_C, "");
  if (helpers.has("classify")) H.push(CLASSIFY_C, "");
  for (const h of helpers) {
    if (!h.startsWith("model:")) continue;
    const model = models.find((m) => m.name === h.slice(6));
    const t = train(model);
    const arr = (a) => a.map((x) => cNum(Number(x.toFixed(6)))).join(", ");
    const n = model.inputs.length;
    H.push(
      `/* AI model "${model.name}": inputs ${model.inputs.join(", ")}; nearest centroid on standardised inputs. */`,
      `static const double ${model.name}_means[] = { ${arr(t.means)} };`,
      `static const double ${model.name}_stds[] = { ${arr(t.stds)} };`,
      `static const double ${model.name}_cents[] = { ${arr(t.centroids.flat())} };`,
      `static const char *const ${model.name}_labels[] = { ${t.labels.map(cString).join(", ")} };`,
      `static const char *classify_${model.name}(const double *x)\n{\n    return classify(x, ${n}, ${model.name}_means, ${model.name}_stds, ${model.name}_cents, ${model.name}_labels, ${t.labels.length});\n}`,
      "",
    );
  }
  for (const v of [...vars].sort()) H.push(strVars.has(v) ? `static const char *v_${v} = "";` : `static double v_${v} = 0.0;`);
  if (vars.size) H.push("");

  const init = ["    eos_hal_init();"];
  for (const [gpio, mode] of gpioInit) {
    const m = mode === "output" ? "EOS_GPIO_OUTPUT" : "EOS_GPIO_INPUT";
    const pull = mode === "input-pullup" ? "EOS_GPIO_PULL_UP" : "EOS_GPIO_PULL_NONE";
    init.push(`    eos_gpio_init(&(eos_gpio_config_t){ .pin = ${gpio}, .mode = ${m}, .pull = ${pull}, .speed = EOS_GPIO_SPEED_LOW });`);
  }
  for (const [, { ch, freq }] of pwm) init.push(`    eos_pwm_init(&(eos_pwm_config_t){ .channel = ${ch}, .frequency_hz = ${freq}, .duty_pct_x10 = 0 });`);
  for (const ch of adc.keys()) init.push(`    eos_adc_init(&(eos_adc_config_t){ .channel = ${ch}, .resolution_bits = 12, .sample_rate_hz = 1000 });`);
  for (const { port } of i2cPorts.values()) init.push(`    eos_i2c_init(&(eos_i2c_config_t){ .port = ${port}, .clock_hz = 400000, .own_addr = 0 });`);
  for (const s of setup) init.push(`    ${s}`);

  // On the ESP32 there is nothing to return to: the EoS port stops with
  // "EOS FATAL code=6" when main() returns, so a finished program idles.
  const end = target === "esp32" ? "    for (;;) eos_delay_ms(1000U); /* finished: stay here */" : "    return 0;";
  const main = [...H, "int main(void)", "{", ...init, "", ...(body.length ? body : ["    /* (empty program) */"]), end, "}", ""].join("\n");

  // Build definitions: EoS optional drivers, and the design's pins for the
  // ESP32 port's PWM channels and I2C buses.
  const defs = ["EOS_ENABLE_ADC=1", "EOS_ENABLE_PWM=1"];
  if (target === "esp32") {
    const gpios = [...pwm.entries()].sort((a, b) => a[1].ch - b[1].ch).map(([g]) => g);
    const fill = [2, 4, 5, 13, 14, 15, 21, 22].filter((g) => !gpios.includes(g));
    if (pwm.size) defs.push(`EOS_BOARD_PWM_GPIOS={${[...gpios, ...fill].slice(0, 8).join(",")}}`);
    for (const { port, sda, scl } of i2cPorts.values()) defs.push(`EOS_BOARD_I2C${port}_SDA_GPIO=${sda}U`, `EOS_BOARD_I2C${port}_SCL_GPIO=${scl}U`);
  }
  const cmakeHead = (extra) => [
    "cmake_minimum_required(VERSION 3.16)",
    `project(${app} LANGUAGES C${target === "esp32" ? " ASM" : ""})`,
    "",
    "# Path to an EoS checkout (https://github.com/embeddedos-org/eos):",
    ...extra,
    "if(NOT DEFINED EOS_ROOT)",
    "  if(DEFINED ENV{EOS_ROOT})",
    "    set(EOS_ROOT $ENV{EOS_ROOT})",
    "  else()",
    '    message(FATAL_ERROR "Set EOS_ROOT to your EoS checkout")',
    "  endif()",
    "endif()",
    "",
  ];
  const quoted = defs.map((d) => `"${d}"`).join(" ");
  // EoS's root CMakeLists.txt is not an ESP32 build (no startup code, linker
  // script or flash image); sim/qemu_esp32 is, and takes an application's
  // sources.
  const cmake = target === "esp32"
    ? [
      ...cmakeHead([
        "#   cmake -S . -B build -G Ninja -DEOS_ROOT=/path/to/eos \\",
        "#     -DCMAKE_TOOLCHAIN_FILE=/path/to/eos/toolchains/xtensa-esp32.cmake",
      ]),
      "# Optional EoS drivers this app uses, and the design's pin assignments.",
      `add_compile_definitions(${quoted})`,
      "",
      "# EoS's ESP32 image build, with this program as the application.",
      'set(EOS_ESP32_APP_SOURCES "${CMAKE_CURRENT_SOURCE_DIR}/main.c" CACHE STRING "" FORCE)',
      "add_subdirectory(${EOS_ROOT}/sim/qemu_esp32 ${CMAKE_BINARY_DIR}/eos)",
      "# printf's %g prints nothing with newlib-nano unless its float support is linked.",
      "target_link_options(esp32_image PRIVATE -Wl,-u,_printf_float)",
      "# The maths library (round, sqrt), then the C library it needs itself.",
      "target_link_libraries(esp32_image PRIVATE -lm -lc_nano -lgcc)",
      "",
    ].join("\n")
    : [
      ...cmakeHead(["#   cmake -S . -B build -DEOS_ROOT=/path/to/eos"]),
      "# Optional EoS drivers this app uses.",
      `add_compile_definitions(${quoted})`,
      "",
      "add_subdirectory(${EOS_ROOT} ${CMAKE_BINARY_DIR}/eos)",
      `add_executable(${app} main.c)`,
      `target_link_libraries(${app} PRIVATE eos_hal)`,
      "if(NOT CMAKE_CROSSCOMPILING)",
      `  target_link_libraries(${app} PRIVATE m)`,
      "endif()",
      `target_include_directories(${app} PRIVATE \${EOS_ROOT}/hal/include \${EOS_ROOT}/include)`,
      "",
    ].join("\n");
  const eosYaml = [
    `# EoS project generated by the EoStudio Web Launchpad (${commentSafe(prof?.name ?? board)})`,
    "project:",
    `  name: ${app}`,
    "  version: 0.1.0",
    "",
    "workspace:",
    "  backend: ninja",
    "  build_dir: .eos/build",
    "",
    "toolchain:",
    `  target: ${target === "host" ? "host" : T?.board}`,
    "",
    "system:",
    "  kind: baremetal",
    ...(target === "host" ? [] : [`  board: ${T?.board}`]),
    "  entry: main.c",
    `  output: ${app}`,
    "",
  ].join("\n");
  const buildYaml = [
    "project:",
    `  name: ${app}`,
    '  version: "0.1.0"',
    "targets:",
    `  - name: ${app}`,
    "    type: executable",
    '    sources: ["main.c"]',
    '    cflags: ["-Wall", "-O2"]',
    "",
  ].join("\n");
  const readme = [
    `# ${app}`,
    "",
    `An EoS application generated by the EoStudio Web Launchpad for the ${commentSafe(prof?.name ?? board)} (target: ${target}).`,
    "",
    "## Build",
    "",
    target === "host"
      ? ["Native build, to test the program's logic on a PC (pins do nothing there):", "", "```sh", "cmake -S . -B build -DEOS_ROOT=/path/to/eos", "cmake --build build", `./build/${app}`, "```"].join("\n")
      : [
        "For the ESP32. This needs an EoS checkout, CMake, Ninja, Espressif's Xtensa",
        "toolchain (`xtensa-esp32-elf-gcc` on `PATH`), and Python 3 with `pip install esptool pyyaml`:",
        "",
        "```sh",
        "export EOS_ROOT=/path/to/eos",
        'cmake -S . -B build -G Ninja -DEOS_ROOT="$EOS_ROOT" -DCMAKE_TOOLCHAIN_FILE="$EOS_ROOT/toolchains/xtensa-esp32.cmake"',
        "cmake --build build",
        "```",
        "",
        "Flash a board (use its serial port), or run it in Espressif's QEMU:",
        "",
        "```sh",
        "esptool --chip esp32 --port /dev/ttyUSB0 write_flash 0x1000 build/esp32_image.bin",
        '"$EOS_ROOT/sim/qemu_esp32/run.sh" build/esp32_image.flash.bin 20 "text the program prints"',
        "```",
        "",
        "`ebuild build --board esp32` does not build this project yet: ebuild ships no ESP32 toolchain.",
        "",
        "CMakeLists.txt sets the PWM and I2C pins of this design for the EoS ESP32 port (EOS_BOARD_PWM_GPIOS, EOS_BOARD_I2Cn_SDA_GPIO/SCL_GPIO).",
      ].join("\n"),
    "",
    "## Pins",
    "",
    ...hardware.map((p) => `- ${p.id} (${PART_TYPES[p.type].label}): ${Object.entries(p.pins).map(([r, v]) => `${r} ${v}`).join(", ")}`),
    "",
  ].join("\n");
  return { name: app, errors, files: { "main.c": main, "CMakeLists.txt": cmake, "eos.yaml": eosYaml, "build.yaml": buildYaml, "README.md": readme } };
}
