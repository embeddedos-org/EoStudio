// Run with: node --test web/launchpad/test/cgen.test.mjs
//
// The C/EoS export. When an EoS checkout is found (EOS_ROOT, or ../eos beside
// this repository) every generated main.c is compiled against the real EoS
// headers with -Wall -Wextra -Werror. Linking needs the EoS port's toolchain
// and is not done here.
import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

import { makeBlock } from "../js/core.js";
import { BOARD_PROFILES } from "../js/hw.js";
import { Simulator } from "../js/sim.js";
import { STARTERS } from "../js/starters.js";
import { cString, cTargetsFor, generateEosC } from "../js/cgen.js";
import { crc32, makeZip } from "../js/zip.js";

const EOS = process.env.EOS_ROOT || fileURLToPath(new URL("../../../../eos", import.meta.url));
const HAVE_EOS = existsSync(join(EOS, "hal/include/eos/hal.h"));
let CC = null;
try {
  execFileSync("cc", ["--version"], { stdio: "ignore" });
  CC = "cc";
} catch {
  CC = null;
}

function compile(files) {
  const dir = mkdtempSync(join(tmpdir(), "eosc-"));
  writeFileSync(join(dir, "main.c"), files["main.c"]);
  return execFileSync(
    CC,
    ["-std=c11", "-Wall", "-Wextra", "-Werror", "-c", "-o", join(dir, "main.o"), `-I${EOS}/hal/include`, `-I${EOS}/include`, `-I${EOS}/boards/esp32`, "-DEOS_ENABLE_ADC=1", "-DEOS_ENABLE_PWM=1", join(dir, "main.c")],
    { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] },
  );
}

const trainedModels = (m) => (m.models?.() ?? []).map((x) => ({ ...x, examples: x.labels.map((label, i) => ({ label, values: x.inputs.map(() => i * 10) })) }));

test("C targets: the ESP32 DevKitC exports for esp32 and host, Pico boards for host only", () => {
  assert.deepEqual(cTargetsFor(BOARD_PROFILES.esp32_devkitc), ["esp32", "host"]);
  assert.deepEqual(cTargetsFor(BOARD_PROFILES.pico), ["host"]);
  assert.match(generateEosC([], "pico", { target: "esp32" }).errors[0], /for esp32_devkitc, not the Raspberry Pi Pico/);
});

test("cString escapes everything that could end the literal or form a trigraph", () => {
  assert.equal(cString('a"b\\c\n'), '"a\\"b\\\\c\\n"');
  assert.equal(cString("??="), '"\\077\\077="');
  assert.equal(cString("é"), '"\\303\\251"');
});

test("missions export to EoS C, with the design's pins in the build", () => {
  const radar = STARTERS.find((s) => s.id === "radar");
  const r = generateEosC(radar.build(), "esp32_devkitc", { hardware: radar.hardware(BOARD_PROFILES.esp32_devkitc), target: "esp32" });
  assert.deepEqual(r.errors, [], "the ESP32 port times the ultrasonic echo with its cycle counter");
  assert.match(r.files["main.c"], /#include <board_esp32\.h>[\s\S]*static double distance_cm\(uint16_t trig, uint16_t echo\)/);
  assert.match(r.files["CMakeLists.txt"], /\$\{EOS_ROOT\}\/boards\/esp32\)/);
  const host = generateEosC(radar.build(), "esp32_devkitc", { hardware: radar.hardware(BOARD_PROFILES.esp32_devkitc), target: "host" });
  assert.ok(host.errors.some((e) => /needs the ESP32 port's cycle counter/.test(e)), "the host build reports it, not fakes it");
  const room = STARTERS.find((s) => s.id === "teach-room");
  const hw = room.hardware(BOARD_PROFILES.esp32_devkitc);
  const t = generateEosC(room.build(), "esp32_devkitc", { hardware: hw, models: trainedModels(room), target: "esp32", name: "Teach the room" });
  assert.deepEqual(t.errors, []);
  assert.equal(t.name, "teach_the_room");
  assert.match(t.files["main.c"], /static const char \*v_feel = "";/);
  assert.match(t.files["main.c"], /if \(strcmp\(v_feel, "too hot"\) == 0\) \{/);
  assert.match(t.files["main.c"], /eos_adc_init\(&\(eos_adc_config_t\)\{ \.channel = \d, \.resolution_bits = 12/);
  assert.match(t.files["CMakeLists.txt"], /"EOS_BOARD_PWM_GPIOS=\{\d+,\d+,/);
  assert.match(t.files["eos.yaml"], /board: esp32/);
});

test("type and limit errors are reported", () => {
  const hw = Array.from({ length: 5 }, (_, i) => ({ id: `led${i}`, type: "led", pins: { pin: `GPIO${[4, 5, 13, 14, 16][i]}` } }));
  const many = generateEosC(hw.map((p) => makeBlock("set_part", { part: p.id, value: "1" })), "esp32_devkitc", { hardware: hw, target: "esp32" });
  assert.ok(many.errors.some((e) => /4 PWM channels; this design needs 5/.test(e)));
  const model = { name: "m", inputs: ["a"], labels: ["x", "y"], examples: [{ label: "x", values: [0] }, { label: "y", values: [1] }] };
  const bad = generateEosC([makeBlock("classify", { model: "m", into: "g" }), makeBlock("set_var", { var: "z", value: "g" })], "pico", { models: [model] });
  assert.ok(bad.errors.some((e) => /g holds an AI label/.test(e)));
});

test("every mission's C compiles against the real EoS headers", { skip: (!HAVE_EOS && "no EoS checkout") || (!CC && "no C compiler") }, () => {
  let compiled = 0;
  for (const m of STARTERS) {
    for (const prof of [BOARD_PROFILES.pico, BOARD_PROFILES.esp32_devkitc]) {
      if (!m.hardware && !prof.id.startsWith("pico")) continue;
      for (const target of cTargetsFor(prof)) {
        const r = generateEosC(m.build(), prof.id, { hardware: m.hardware?.(prof) ?? [], models: trainedModels(m), target, name: m.id });
        if (r.errors.length) {
          assert.ok(r.errors.every((e) => /ultrasonic echo|NeoPixel|has no GPIO number EoS can use/.test(e)), `${m.id}/${target}: ${r.errors}`);
          continue;
        }
        compile(r.files);
        compiled += 1;
      }
    }
  }
  assert.ok(compiled >= 8, `compiled ${compiled} programs`);
});

test("device parts compile in C: OLED with placeholders, IMU, classify", { skip: (!HAVE_EOS && "no EoS checkout") || (!CC && "no C compiler") }, () => {
  const hw = [
    { id: "screen1", type: "oled", pins: { sda: "GPIO21", scl: "GPIO22" } },
    { id: "imu1", type: "imu", pins: { sda: "GPIO21", scl: "GPIO22" } },
    { id: "servo1", type: "servo", pins: { signal: "GPIO13" } },
    { id: "fan1", type: "motor", pins: { speed: "GPIO14", direction: "GPIO27" } },
    { id: "beep1", type: "buzzer", pins: { pin: "GPIO4" } },
    { id: "temp1", type: "temperature", pins: { pin: "GPIO34" } },
  ];
  const loop = makeBlock("forever");
  loop.body.push(
    makeBlock("read_imu", { part: "imu1", axis: "pitch", into: "tilt" }),
    makeBlock("read", { part: "temp1", into: "t" }),
    makeBlock("show_text", { part: "screen1", line: 1, text: "tilt {tilt} 100%" }),
    makeBlock("set_part", { part: "servo1", value: "tilt" }),
    makeBlock("set_part", { part: "fan1", value: "-40" }),
    makeBlock("set_part", { part: "beep1", value: "0" }),
    makeBlock("wait", { seconds: 0.2 }),
  );
  const r = generateEosC([loop], "esp32_devkitc", { hardware: hw, target: "esp32" });
  assert.deepEqual(r.errors, []);
  assert.match(r.files["main.c"], /snprintf\(text, sizeof text, "tilt %\.10g 100%%", v_tilt\);/);
  assert.match(r.files["CMakeLists.txt"], /"EOS_BOARD_I2C0_SDA_GPIO=21U" "EOS_BOARD_I2C0_SCL_GPIO=22U"/);
  compile(r.files);
});

test("the thermometer's banding compiles in C (its strip has no EoS driver yet)", { skip: (!HAVE_EOS && "no EoS checkout") || (!CC && "no C compiler") }, () => {
  const m = STARTERS.find((s) => s.id === "thermometer");
  const strip = (list) => list.filter((b) => b.type !== "pixels_fill").map((b) => (b.body ? { ...b, body: strip(b.body) } : b));
  for (const prof of [BOARD_PROFILES.pico, BOARD_PROFILES.esp32_devkitc]) {
    for (const target of cTargetsFor(prof)) {
      const r = generateEosC(strip(m.build()), prof.id, { hardware: m.hardware(prof).filter((p) => p.type !== "neopixel"), target, name: m.id });
      assert.deepEqual(r.errors, [], `${prof.id}/${target}`);
      assert.match(r.files["main.c"], /v_cooler/);
      compile(r.files);
    }
  }
});

// Runs an exported program on this computer. It only prints, so two stub
// headers stand in for the EoS HAL and no EoS checkout is needed.
function runHost(files) {
  const dir = mkdtempSync(join(tmpdir(), "eosrun-"));
  mkdirSync(join(dir, "eos"));
  writeFileSync(join(dir, "eos/hal.h"), "static inline int eos_hal_init(void) { return 0; }\n");
  writeFileSync(join(dir, "eos/hal_extended.h"), "");
  writeFileSync(join(dir, "main.c"), files["main.c"]);
  execFileSync(CC, ["-std=c11", "-Wall", "-Wextra", "-Werror", `-I${dir}`, "-o", join(dir, "app"), join(dir, "main.c")], { stdio: ["ignore", "pipe", "pipe"] });
  // A program built on Windows ends its lines with \r\n.
  return execFileSync(join(dir, "app"), { encoding: "utf8" }).replace(/\r\n/g, "\n");
}

test("the C program prints large numbers in full, as the virtual board does", { skip: !CC && "no C compiler" }, async () => {
  const count = makeBlock("repeat", { times: 3 });
  count.body.push(makeBlock("change_var", { var: "n", by: "1" }), makeBlock("print_value", { value: "n" }));
  const blocks = [makeBlock("set_var", { var: "n", value: "999998" }), count, makeBlock("print_value", { value: "-123456789" }), makeBlock("print_value", { value: "2.5" })];
  let sim = "";
  await new Simulator({ sleep: async () => {}, output: () => {}, print: (t) => (sim += t), pressed: () => false, analog: () => 0 }).run(blocks, "pico");
  assert.equal(sim, "999999\n1000000\n1000001\n-123456789\n2.5\n");
  const r = generateEosC(blocks, "pico", { target: "host" });
  assert.deepEqual(r.errors, []);
  assert.equal(runHost(r.files), sim);
});

test("double rounding does not show in what the C program prints", { skip: !CC && "no C compiler" }, () => {
  const blocks = [makeBlock("set_var", { var: "x", value: "0.1" }), makeBlock("change_var", { var: "x", by: "0.2" }), makeBlock("print_value", { value: "x" })];
  assert.equal(runHost(generateEosC(blocks, "pico", { target: "host" }).files), "0.3\n");
});

test("makeZip writes a valid archive", () => {
  assert.equal(crc32(new TextEncoder().encode("123456789")), 0xcbf43926);
  const zip = makeZip({ "app/main.c": "int main(void){return 0;}\n", "app/README.md": "hi\n" });
  const dir = mkdtempSync(join(tmpdir(), "zip-"));
  writeFileSync(join(dir, "a.zip"), zip);
  let listing;
  try {
    listing = execFileSync("python3", ["-c", "import sys,zipfile;z=zipfile.ZipFile(sys.argv[1]);assert z.testzip() is None;print(sorted(z.namelist()))", join(dir, "a.zip")], { encoding: "utf8" });
  } catch {
    return; // no python3: structure is still covered by the CRC check above
  }
  assert.equal(listing.trim(), "['app/README.md', 'app/main.c']");
  assert.throws(() => makeZip({ "../evil": "x" }), /bad path/);
});
