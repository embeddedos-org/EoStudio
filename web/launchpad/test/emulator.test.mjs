// Run with: node --test web/launchpad/test/emulator.test.mjs
//
// Boots the official MicroPython firmware on the emulated RP2040 and runs a
// program the launchpad generates, with emulated parts around the chip.
// Skipped when the RP2040 boot ROM file is absent (see vendor/README.txt).
import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { ENTER_RAW, ReplFilter, generateMicroPython, makeBlock, rawExec } from "../js/core.js";
import { EmulatedBoard, Mpu6050Device, Ssd1306Device } from "../js/emulator.js";

const vendor = (p) => fileURLToPath(new URL(`../vendor/${p}`, import.meta.url));
const HAVE_ROM = existsSync(vendor("rp2040-bootrom.js"));

async function load() {
  const rp2040js = await import("../vendor/rp2040js/index.js");
  const { bootromB1 } = await import("../vendor/rp2040-bootrom.js");
  return { rp2040js, bootromB1, firmware: new Uint8Array(readFileSync(vendor("micropython/RPI_PICO-v1.24.1.uf2"))) };
}

const wait = (ms) => new Promise((r) => setTimeout(r, ms));

test("SSD1306 device decodes the column/page window and data", () => {
  const frames = [];
  const d = new Ssd1306Device((fb) => frames.push(fb));
  const tx = (bytes) => {
    d.start();
    bytes.forEach((b) => d.write(b));
    d.stop();
  };
  for (const c of [0x21, 10, 11, 0x22, 2, 3]) tx([0x80, c]);
  tx([0x40, 1, 2, 3, 4]);
  assert.equal(frames.length, 1);
  assert.deepEqual([...frames[0].subarray(2 * 128 + 10, 2 * 128 + 12)], [1, 2]);
  assert.deepEqual([...frames[0].subarray(3 * 128 + 10, 3 * 128 + 12)], [3, 4]);
});

test("MPU-6050 device reports the tilt as acceleration", () => {
  const d = new Mpu6050Device(() => ({ pitch: 0, roll: 90 }));
  d.start();
  d.write(0x3d); // AY high byte
  const ay = ((d.read() << 8) | d.read()) << 16 >> 16;
  assert.equal(ay, 16384);
  d.start();
  d.write(0x75);
  assert.equal(d.read(), 0x68);
});

test("MicroPython on the emulated RP2040 runs a generated program with emulated parts", { skip: !HAVE_ROM && "RP2040 boot ROM not present", timeout: 60000 }, async () => {
  const hardware = [
    { id: "led1", type: "led", pins: { pin: "GP15" } },
    { id: "pot1", type: "potentiometer", pins: { pin: "GP26" } },
    { id: "screen1", type: "oled", pins: { sda: "GP4", scl: "GP5" } },
    { id: "imu1", type: "imu", pins: { sda: "GP4", scl: "GP5" } },
    { id: "sonar1", type: "distance", pins: { trigger: "GP16", echo: "GP17" } },
    { id: "servo1", type: "servo", pins: { signal: "GP18" } },
    { id: "strip1", type: "neopixel", pins: { pin: "GP2" } },
  ];
  const blocks = [
    makeBlock("read", { part: "pot1", into: "level" }),
    makeBlock("read_imu", { part: "imu1", axis: "roll", into: "tilt" }),
    makeBlock("read", { part: "sonar1", into: "cm" }),
    makeBlock("show_text", { part: "screen1", line: 0, text: "L{level}" }),
    makeBlock("set_part", { part: "led1", value: "50" }),
    makeBlock("set_part", { part: "servo1", value: "90" }),
    makeBlock("pixels_fill", { part: "strip1", r: "10", g: "20", b: "30" }),
    makeBlock("print_value", { value: "level" }),
    makeBlock("print_value", { value: "tilt" }),
    makeBlock("print_value", { value: "cm" }),
    makeBlock("wait", { seconds: 0.3 }),
    makeBlock("print", { text: "end" }),
  ];
  const { code, errors } = generateMicroPython(blocks, "pico", { hardware });
  assert.deepEqual(errors, []);

  let out = "";
  const filter = new ReplFilter();
  const pinsSeen = [];
  const frames = [];
  const pixels = [];
  const board = new EmulatedBoard({
    load,
    onText: (t) => {
      out += filter.push(t);
    },
    onState: () => {},
    onPins: (m) => pinsSeen.push(m),
  });
  await board.connect();
  board.setAdc(0, 4095 * 0.42); // pot at 42 %
  board.addI2cDevice(0, 0x3c, new Ssd1306Device((fb) => frames.push(fb)));
  board.addI2cDevice(0, 0x68, new Mpu6050Device(() => ({ pitch: 0, roll: 30 })));
  board.setRanger(16, 17, () => 25);
  board.addNeoPixel(2, 8, (c) => pixels.push(c));
  try {
    for (let i = 0; i < 100 && !out.includes(">>>"); i += 1) await wait(50);
    await board.write(ENTER_RAW);
    await wait(200);
    filter.expectOk();
    await board.write(rawExec(code));
    for (let i = 0; i < 400 && !out.includes("end") && !out.includes("Traceback"); i += 1) await wait(50);
    await wait(300);
  } finally {
    await board.disconnect();
  }
  assert.doesNotMatch(out, /Traceback/, out.slice(-600));
  const lines = out.split("\n").map((s) => s.trim());
  const at = lines.indexOf("end");
  assert.ok(at > 3, out.slice(-300));
  const [level, tilt, cm] = lines.slice(at - 3, at).map(Number);
  assert.ok(Math.abs(level - 42) <= 1, `pot read ${level}`);
  assert.ok(Math.abs(tilt - 30) <= 0.5, `IMU roll ${tilt}`);
  assert.ok(Math.abs(cm - 25) <= 1.5, `distance ${cm}`);
  // The OLED received a frame with lit pixels in the first text row.
  assert.ok(frames.length > 0 && frames.at(-1).subarray(0, 128).some((b) => b !== 0), "OLED shows text");
  // The NeoPixel strip latched the fill colour.
  assert.deepEqual(pixels.at(-1)?.[0], [10, 20, 30]);
  // LED PWM at 50 %, servo at 1.5 ms of a 20 ms period (7.5 %).
  const last = pinsSeen.filter((m) => m.get(15)?.freq > 100).at(-1);
  assert.ok(last && Math.abs(last.get(15).duty - 0.5) < 0.05, `LED duty ${last?.get(15).duty}`);
  const servo = pinsSeen.filter((m) => m.get(18)?.freq > 30).at(-1);
  assert.ok(servo && Math.abs(servo.get(18).duty - 0.075) < 0.01, `servo duty ${servo?.get(18).duty}`);
});
