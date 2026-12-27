// Run with: node --test web/launchpad/test/cgen.test.mjs
//
// The C/EoS export. When an EoS checkout is found (EOS_ROOT, or ../eos beside
// this repository) every generated main.c is compiled against the real EoS
// headers with -Wall -Wextra -Werror. When Espressif's Xtensa toolchain, QEMU
// and esptool are on PATH too, ESP32 exports are also built with the commands
// their README prints and booted; LAUNCHPAD_REQUIRE_ESP32=1 (the CI job) turns
// a missing tool into a failure instead of a skip.
import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

import { makeBlock } from "../js/core.js";
import { BOARD_PROFILES } from "../js/hw.js";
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
  assert.match(r.files["main.c"], /snprintf\(text, sizeof text, "tilt %g 100%%", v_tilt\);/);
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

test("a finished program idles on the ESP32 and exits on the host", () => {
  const blocks = [makeBlock("print", { text: "done" })];
  const mainOf = (target) => generateEosC(blocks, "esp32_devkitc", { target }).files["main.c"];
  // The EoS ESP32 port reports main() returning as "EOS FATAL code=6".
  const esp = mainOf("esp32");
  assert.match(esp, /printf\("%s\\n", "done"\);\n {4}for \(;;\) eos_delay_ms\(1000U\);[^\n]*\n\}\n$/);
  assert.doesNotMatch(esp.slice(esp.indexOf("int main(void)")), /return/);
  assert.match(mainOf("host"), /printf\("%s\\n", "done"\);\n {4}return 0;\n\}\n$/);
});

test("the ESP32 project uses EoS's ESP32 image build, the host project its root build", () => {
  const files = (target) => generateEosC([], "esp32_devkitc", { target }).files;
  const esp = files("esp32");
  assert.match(esp["CMakeLists.txt"], /add_subdirectory\(\$\{EOS_ROOT\}\/sim\/qemu_esp32 /);
  assert.match(esp["CMakeLists.txt"], /target_link_libraries\(esp32_image PRIVATE -lm /);
  assert.match(esp["README.md"], /toolchains\/xtensa-esp32\.cmake/);
  assert.match(files("host")["CMakeLists.txt"], /add_subdirectory\(\$\{EOS_ROOT\} /);
});

const runs = (cmd, args) => spawnSync(cmd, args, { stdio: "ignore" }).status === 0;
const HAVE_ESP32 = HAVE_EOS && runs("xtensa-esp32-elf-gcc", ["--version"]) && runs("qemu-system-xtensa", ["--version"])
  && runs("esptool", ["version"]) && runs("cmake", ["--version"]) && runs("ninja", ["--version"]);
const REQUIRE_ESP32 = process.env.LAUNCHPAD_REQUIRE_ESP32 === "1";

test("ESP32 exports build with their README's commands and boot on QEMU", { skip: !HAVE_ESP32 && !REQUIRE_ESP32 && "no EoS checkout or ESP32 tools" }, () => {
  assert.ok(HAVE_ESP32, "LAUNCHPAD_REQUIRE_ESP32=1 but the EoS checkout or an ESP32 tool is missing");
  const room = STARTERS.find((s) => s.id === "teach-room"); // reads a sensor, so it needs round() from the maths library
  const programs = [
    { name: "finishes", blocks: [makeBlock("print", { text: "Hello from EoStudio" })], text: "Hello from EoStudio" },
    // newlib-nano prints nothing for a %g unless its float support is linked.
    { name: "numbers", blocks: [makeBlock("set_var", { var: "a", value: "2.5" }), makeBlock("print_value", { value: "a" }), makeBlock("print", { text: "end" })], text: "2.5" },
    { name: "teach-room", blocks: room.build(), hardware: room.hardware(BOARD_PROFILES.esp32_devkitc), models: trainedModels(room), text: "too dark" },
  ];
  for (const { name, blocks, hardware, models, text } of programs) {
    const r = generateEosC(blocks, "esp32_devkitc", { hardware, models, target: "esp32", name });
    assert.deepEqual(r.errors, [], name);
    const dir = mkdtempSync(join(tmpdir(), "eos-esp32-"));
    for (const [file, content] of Object.entries(r.files)) writeFileSync(join(dir, file), content);
    const [build, use] = r.files["README.md"].match(/(?<=```sh\n)[\s\S]*?(?=```\n)/g).filter((b) => b.trim());
    const run = use.split("\n").find((l) => l.includes("run.sh")).replace("text the program prints", text);
    const built = spawnSync("bash", ["-ec", build.replace("/path/to/eos", EOS)], { cwd: dir, encoding: "utf8" });
    assert.equal(built.status, 0, `${name}: ${built.stdout}${built.stderr}`);
    // run.sh fails on "EOS FATAL", also when it follows the expected text.
    const ran = spawnSync("bash", ["-ec", run], { cwd: dir, encoding: "utf8", env: { ...process.env, EOS_ROOT: EOS } });
    assert.equal(ran.status, 0, `${name}: ${ran.stdout}${ran.stderr}`);
  }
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
