# EoStudio Web Launchpad

A browser workbench for physical-AI devices, and the front door to EoStudio:
choose any MicroPython board, wire up sensors, motors and lights, program it
with blocks (drag and drop) or Python, teach it to recognise situations from
its sensors, run it on a 3D virtual board or the real one, and export the
project as an `.EoStudio` file that desktop EoStudio opens. Missions, XP and
badges guide beginners.

No account, nothing to install, no network requests. It is a static page: plain
HTML, CSS and ES modules with no build step. The one third-party file is
three.js, vendored in `vendor/` (MIT, version and sha256 in `vendor/README.txt`).

The website hosts a copy at <https://www.embeddedos.org/eostudio/lab/>
(EoStudio #148, EB:B10). This folder is the source of truth; the website
refreshes its copy with `scripts/sync-eostudio-lab.mjs`.

## The flow

| Step | What the user does | How it works |
| --- | --- | --- |
| 1. Choose a board | Pico, Pico W, Pico 2, Pico 2 W | `BOARDS` in `js/core.js` |
| 2. Pick a mission | 13 missions, or a free build, or open a file | `js/starters.js` |
| 3. Set up the board | Hold BOOTSEL, drag the MicroPython `.uf2` onto the drive | Dialog links to micropython.org; the page never ships or fetches firmware |
| 4. Connect | Choose the board in the browser's port picker | Web Serial, filtered to Raspberry Pi USB devices (VID 2E8A) |
| 5. Run / Stop | With no board connected, Run plays the program on the 3D virtual board; with one, it sends it to the board | `js/sim.js` + `js/board3d.js`; MicroPython raw REPL (`js/core.js`: `ENTER_RAW`, `rawExec`, `STOP`) |
| 6. Save to board | Writes `main.py`, so it runs at every power-up | `saveMainScript` then a soft reset |
| 7. Export | Downloads `<name>.EoStudio` or `main.py` | `toEoStudio`: the same keys as `EoStudioProject.to_dict()` |

Missions have objectives that tick off as the player meets them (run, change
the program, press the virtual button, turn the knob, save or export); every
mission can be finished on the virtual board, without hardware. Each objective is worth 25 XP, a finished
mission adds 50 XP and a badge, and XP sets the rank (Cadet → Maker → Builder →
Engineer → Architect). Progress and the open project are kept in this browser's
`localStorage` only; XP is recomputed from completed objectives on load, so it
cannot be edited up.

Connecting needs Web Serial: desktop Chrome or Edge, over HTTPS or
`localhost`. Other browsers get a banner and can still build, export and open
projects.

## Files

| File | Purpose |
| --- | --- |
| `index.html` | Page shell: launch screen, editor, setup and celebration dialogs |
| `launchpad.css` | Styles, using the EmbeddedOS website's Black Edition colours |
| `js/core.js` | Pure logic: blocks, MicroPython generator, `.EoStudio` import/export, raw REPL framing, console filter |
| `js/progress.js` | Pure logic: objectives, XP, ranks, badges |
| `js/starters.js` | The missions |
| `js/sim.js` | Pure logic: runs a block program with the generator's meaning (virtual board) |
| `js/hw.js` | Pure logic: board profiles, parts library, pin checks, automatic pin choice |
| `js/ai.js` | Pure logic: train, classify, and the MicroPython form of a model |
| `profiles/` | How to describe a board, and an example profile |
| `js/emulator.js` | RP2040 chip emulation with emulated parts and I2C devices |
| `js/cgen.js`, `js/zip.js` | C/EoS export and the ZIP writer |
| `js/cad.js`, `js/kicad.js`, `js/cadview.js` | BOM, wiring, netlist; KiCad reader and viewer |
| `js/store.js`, `js/pyhl.js`, `js/share.js`, `js/plot.js` | Saved projects and undo history; Python highlighting; share links; the live plot |
| `js/drivers/` | Embedded SSD1306 driver (MicroPython) and 8x8 font (C) |
| `vendor/rp2040js/`, `vendor/micropython/` | rp2040js 1.4.2 and MicroPython v1.24.1 firmware (MIT) |
| `js/board3d.js` | The 3D board: procedural PCB, parts per pin, wires, press-able switch, knob |
| `vendor/three.module.min.js` | three.js 0.160.0, MIT |
| `js/serial.js` | Web Serial connection |
| `js/app.js` | Page controller |
| `test/` | `node --test` unit tests and the parity fixture |

## Designing hardware

**Boards.** Board profiles (`js/hw.js`, `profiles/README.md`) describe a board
as data: every pin and what it can do (`in`, `out`, `pwm`, `adc`), firmware
setup, USB ids and drawing layout. Built in: Raspberry Pi Pico, Pico W, Pico 2,
Pico 2 W and ESP32 DevKitC. Any other MicroPython board can be added from a
profile file on the launch screen.

**Parts** (Hardware tab). LED, relay, buzzer, servo, DC motor, button, PIR
motion sensor, potentiometer, light sensor, TMP36 temperature sensor,
ultrasonic distance sensor, and generic digital input, digital output, PWM
output and analog sensor parts for anything else. Adding a part picks free
pins that can do what it needs (keeping ADC pins for sensors and avoiding
boot-strapping pins); every pin can be changed. `checkHardware` reports a pin
the board lacks, a pin that cannot do the job, or a pin used twice.
A servo also has its pulse at 0° and at 180° (default 500 and 2500 µs; an
SG90, for example, is rated 1000–2000 µs). The generated Python and C use
them, the emulator turns the horn by them, and bom.csv lists a changed range.
Only values that differ from the default are saved, and the MicroPython
helper takes a range only when a servo has one, so a project that never sets
one saves the same file and program as before.

**Program.** Blocks for control (repeat, if with comparisons, wait), parts
(read a sensor into a variable, set an output), values (variables) and AI, plus
the original pin blocks. Generated MicroPython uses only the `machine` and
`time` modules, so it runs on any MicroPython port.

**Physical AI** (AI tab). A model names input variables and labels. Record
examples from the sensors (simulated or, with a board, the program's values);
training standardises the inputs and keeps a centroid per label
(`js/ai.js`). The trained model is written into the generated MicroPython as
data plus a 13-line `_classify` function, so it runs on the board with no
libraries; the simulator runs the same maths.

**Simulation.** The virtual board runs block programs with the generator's
meaning (`js/sim.js`): outputs drive the 3D parts (servo horns turn, motor
wheels spin, LEDs glow, buzzers sound), and inputs come from the 3D buttons and
the sliders and switches under the board.

**Devices with drivers.** An SSD1306 OLED and an MPU-6050 IMU on I2C (one
bus object per SDA/SCL pair: a hardware controller when the pair is one of the
board's I2C buses, `SoftI2C` otherwise) and a WS2812 NeoPixel strip. The OLED
driver (micropython-lib, MIT) is embedded in the generated program, so nothing
has to be copied to the board; the IMU is read through its registers; NeoPixel
uses MicroPython's built-in `neopixel` module. Display text takes `{variable}`
placeholders.

**Chip-level emulation** (`js/emulator.js`, Run on: Emulated RP2040). rp2040js
emulates the RP2040 and runs the official MicroPython v1.24.1 firmware in the
page; the launchpad talks to it over the same raw REPL as a real board, so
generated programs and hand-written Python both run on real MicroPython. Parts
are emulated where the chip sees them: pin levels, duty and frequency measured
in emulated time (LEDs, PWM, servo pulses, buzzer tones, motor speed), GPIO and
ADC inputs, the ultrasonic echo timed in emulated nanoseconds, an SSD1306
framebuffer and MPU-6050 registers on the I2C controllers, and WS2812 bits
decoded from pulse widths. RP2040 boards only; the emulated flash has no file
system, so Save to board is for a real board. It needs the RP2040 boot ROM
file, which is not in the repository (see `vendor/README.txt`); without it the
option is simply not offered.

**C/EoS export** (`js/cgen.js`, Export: EoS C project). The same blocks and
design become an EoS C application (`main.c`, `CMakeLists.txt`, `eos.yaml`,
`build.yaml`) using the EoS HAL (`eos_gpio_*`, `eos_delay_ms`, `eos_adc_*`,
`eos_pwm_*`, `eos_i2c_*`). Targets: the EoS ESP32 port (the project sets
`EOS_BOARD_PWM_GPIOS` and the I2C pins from the design; 4 PWM channels) and a
host build for testing logic on a PC. EoS has no RP2040/RP2350 HAL yet, so Pico
boards export for the host only. The ultrasonic ranger (no microsecond timer
in EoS) and NeoPixel strips (no bit-timing driver) are reported, not faked.
The ESP32 project wraps EoS's own ESP32 image build (`sim/qemu_esp32`), and its
README gives the commands to build, flash and run it in QEMU; `ebuild` does not
build it yet. A program that finishes idles on the ESP32 instead of returning
from `main`, which the port reports as a fatal error.
`test/cgen.test.mjs` compiles every mission against the real EoS headers, and
CI builds two exported programs with the README's commands and boots them.

**Hardware CAD** (`js/cad.js`, `js/kicad.js`, `js/cadview.js`). Export a
design's BOM (CSV, with power and wiring notes), wiring diagram (SVG) and a
KiCad netlist (version E) to start a schematic or PCB. Open KiCad boards
(`.kicad_pcb`, KiCad 6-10) in a layered 2D viewer with pan and zoom; boards the
website publishes are listed with their licence, and All Rights Reserved boards
are view-only (no export or remix), as EB:B10 asks.

## Editing

- **Your projects**: every project is kept in this browser (newest first, open,
  duplicate, delete); export to keep it elsewhere. Damaged entries are skipped.
- **Undo / redo** for every change (buttons, Ctrl/Cmd+Z, Ctrl/Cmd+Shift+Z or
  Ctrl+Y), one step per pause when typing Python.
- **Shortcuts**: Ctrl/Cmd+Enter runs, Esc stops, ? lists them.
- **Python editor** with line numbers and syntax highlighting (also in the
  generated-code view); highlighting renders text only, never markup.
- **Block search** in the palette.
- **Plot** tab: numbers the program prints are drawn live, from the
  virtual board, the emulated chip or a USB board, like a serial plotter.
  A line of only numbers is one reading: `42`, `12, 30` or `light: 42
  temp: 21.5` (up to six lines, the last 300 readings); any other output
  is ignored. The latest values are also listed as text.
- **Share link** (Export menu): the whole project, compressed, in the link's
  `#project=` fragment. Browsers never send the fragment to the server, so
  nothing is uploaded. Opening a link runs the same checks as opening a file,
  refuses anything that would expand past 1 MB, and opens a copy that is
  saved only once it is changed. If a project is open, it asks first and
  says whether that project is saved. A project too large for a link (over
  32 KB of link text) gets a message to export the `.EoStudio` file instead.
- three.js loads after the page, so the launcher is usable at once.
- Accessibility: no axe-core violations (WCAG 2.1 A/AA and best practices) on
  any screen at desktop or phone width; no horizontal scrolling on phones.

## The 3D board

`js/board3d.js` draws the board from its profile (pad rows and labels from the
pinout; a bare-MCU "pico" style or a radio-module "module" style) using
three.js primitives: matte black solder mask over copper (canvas texture with a bump
map), gold castellated pads named after the published Pico pinout, white
silkscreen, a QFN MCU, SOIC flash, crystal, regulator, 0402 passives, micro USB,
BOOTSEL switch and LED, lit by a generated studio environment with soft
shadows. No vendor design file is used. Beside the board it adds the parts the
program uses (5 mm LED, tactile switch, potentiometer), each wired to its pad.
It renders only while visible, honours `prefers-reduced-motion`, and returns
`null` without WebGL so the page keeps its 2D fallback.

## Desktop parity

`test/fixtures/blink.EoStudio` is what the exporter writes for mission 01.
`test/core.test.mjs` checks the exporter still produces it exactly, and
`tests/integration/test_web_launchpad.py` loads it with
`eostudio.formats.project.EoStudioProject`, saves it again and checks nothing
is lost. The program lives under `metadata.launchpad` (`format: 1`).

## Security

- The page runs under a CSP of `default-src 'self'` with no `unsafe-inline`:
  no inline script, inline style or event-handler attributes.
- Imported files and stored state are untrusted: `fromEoStudio` and
  `sanitizeBlocks` check every field and limit size (1 MB file, 500 blocks,
  nesting depth 8, 64 KB of code). Text reaches the page only through
  `textContent`.
- User text in a `print` block becomes a Python string literal through
  `pyString`, which escapes every quote, backslash and non-ASCII character, so
  it cannot end the literal.

## Run and test locally

```bash
python3 -m http.server 8000 --directory web/launchpad   # then open http://localhost:8000/
node --test web/launchpad/test/*.test.mjs
python -m pytest tests/integration/test_web_launchpad.py
```
