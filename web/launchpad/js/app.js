// EoStudio Web Launchpad: page controller.
//
// Flow: launch screen (board + starter) -> editor (blocks or Python) ->
// set up board (MicroPython UF2) -> Connect (Web Serial) -> Run / Stop /
// Save to board -> export .EoStudio. No account and no network requests: the
// only things that leave the page are bytes sent to the board the user picked
// and files the user chooses to download.

import {
  BLOCK_TYPES,
  programVars,
  BOARDS,
  ENTER_RAW,
  STOP,
  CTRL,
  LIMITS,
  ReplFilter,
  cleanName,
  countBlocks,
  makeBlock,
  newProject,
  parseProjectFile,
  projectCode,
  rawExec,
  safeFileName,
  sanitizeBlocks,
  saveMainScript,
  toEoStudio,
} from "./core.js";
import { STARTERS } from "./starters.js";
import { BoardConnection, sleep } from "./serial.js";
import { Simulator, pinPlan } from "./sim.js";
import { History, StoreFullError, deleteProject, duplicateProject, listProjects, saveProject } from "./store.js";
import { renderHighlighted } from "./pyhl.js";

// three.js (about 670 KB) loads in the background so the page is usable at
// once; the 3D views appear when it arrives.
let createBoard3D = null;
const board3dReady = import("./board3d.js")
  .then((m) => {
    createBoard3D = m.createBoard3D;
  })
  .catch(() => {
    createBoard3D = () => null;
  });
import { Plotter, drawPlot, formatValue } from "./plot.js";
import { ShareError, decodeShare, encodeShare, payloadFromHash, shareSupported, shareUrl } from "./share.js";
import { PART_TYPES, autoPins, i2cBus, isPartName, nextPartId, partSettings, validateProfile } from "./hw.js";
import { EmulatedBoard, Mpu6050Device, Ssd1306Device } from "./emulator.js";
import { cTargetsFor, generateEosC, C_TARGETS } from "./cgen.js";
import { makeZip } from "./zip.js";
import { bomCsv, kicadNetlist, wiringSvg } from "./cad.js";
import { licenceAllowsRemix, readKicadPcb, readKicadSch } from "./kicad.js";
import { createCadView, LAYER_COLORS } from "./cadview.js";
import { classify, exampleCounts, sanitizeModels, train, AI_LIMITS } from "./ai.js";
import { cleanProgress, emptyProgress, evaluate, missionStatus, rankFor, record, XP_MISSION_BONUS, XP_PER_OBJECTIVE } from "./progress.js";

const PROGRESS_KEY = "eostudio-launchpad:progress:v1";
const PROFILES_KEY = "eostudio-launchpad:profiles:v1";
const CONSOLE_LIMIT = 20000;

const $ = (id) => document.getElementById(id);
const el = (tag, attrs = {}, ...children) => {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") node.className = v;
    else if (k === "text") node.textContent = v;
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v);
  }
  for (const c of children) if (c) node.append(c);
  return node;
};

const state = {
  board: "pico",
  project: null,
  target: "root", // id of the container new blocks go into
  conn: null,
  filter: new ReplFilter(),
  plot: new Plotter(),
  busy: false,
  progress: emptyProgress(),
  events: new Set(), // what happened while the current project was open
  board3d: undefined, // the editor's 3D board; null when WebGL is missing
  partsKey: "",
  sim: null, // the running Simulator, if any
  simWakers: new Set(), // pending virtual-board sleeps, woken by Stop
  restartSim: false,
  pressed: {}, // virtual buttons held down, by part id ("pin:GP15" for pin blocks)
  analog: {}, // virtual knob values for pin blocks, by pin (0..65535)
  env: {}, // simulated input part values, by part id
  customProfiles: [], // board profiles the user imported
  hero: null,
  runTarget: "sim", // "sim" (block simulator), "emu" (emulated RP2040), "usb" (Web Serial board)
  emu: null, // EmulatedBoard while running
  emuReady: false,
  emuAvailable: false, // the emulator's files are present (see vendor/README.txt)
  oled: {}, // simulator: OLED text lines by part id
  strips: {}, // simulator: NeoPixel colours by part id
  cad: null, // CAD viewer controller
  projectId: null, // id of the open project in "Your projects"
  history: new History(),
  committed: "", // the open project as last saved (for undo)
};

// Local storage that never throws (private windows, blocked storage).
const storage = (() => {
  try {
    return window.localStorage;
  } catch {
    return { getItem: () => null, setItem: () => {} };
  }
})();

// ---------------------------------------------------------------------------
// Run targets: block simulator, emulated chip, USB board
// ---------------------------------------------------------------------------

function activeConn() {
  return state.runTarget === "emu" ? state.emu : state.runTarget === "usb" ? state.conn : null;
}

function renderTargets() {
  const prof = profileOf();
  const sel = $("run-target");
  const options = [["sim", "Virtual board (blocks)"]];
  if (state.emuAvailable && EmulatedBoard.supported(prof)) options.push(["emu", "Emulated RP2040 chip (real MicroPython)"]);
  options.push(["usb", BoardConnection.supported() ? "USB board" : "USB board (needs Chrome or Edge)"]);
  if (!options.some(([v]) => v === state.runTarget)) state.runTarget = "sim";
  sel.replaceChildren(...options.map(([v, t]) => {
    const o = el("option", { value: v, text: t });
    if (v === state.runTarget) o.selected = true;
    if (v === "usb" && !BoardConnection.supported()) o.disabled = true;
    return o;
  }));
}

async function setRunTarget(target) {
  stopSim();
  if (state.emu && target !== "emu") await state.emu.disconnect();
  state.runTarget = target;
  renderConnection();
  if (target === "emu") appendNote("\nRun now boots the official MicroPython firmware on an emulated RP2040 chip. Python mode runs there too.\n");
}

// --- Emulated chip ------------------------------------------------------------------

function gpioOf(pin) {
  const prof = profileOf();
  if (pin === prof.led) return prof.emulator?.ledGpio ?? null;
  const id = prof.pins[pin]?.id;
  return Number.isInteger(id) ? id : null;
}

async function ensureEmu() {
  if (state.emu && state.emu.connected) return state.emu;
  appendNote("\nStarting the emulated RP2040...\n");
  state.emuReady = false;
  const emu = new EmulatedBoard({
    onText: (t) => {
      if (t.includes(">>>")) state.emuReady = true;
      appendConsole(state.filter.push(t));
    },
    onState: (st) => {
      if (st === "disconnected") state.emu = null;
      renderConnection();
    },
    onPins: applyEmuPins,
  });
  state.emu = emu;
  state.filter = new ReplFilter();
  await emu.connect();
  for (let i = 0; i < 100 && !state.emuReady; i += 1) await sleep(50);
  return emu;
}

// Puts the design's devices on the emulated chip: I2C devices on hardware
// buses, the ultrasonic echo, NeoPixel decoders, and the input levels.
function configureEmu(emu) {
  const prof = profileOf();
  emu.clearDevices();
  for (const part of state.project.hardware || []) {
    if (part.type === "oled" || part.type === "imu") {
      const bus = i2cBus(prof, part.pins.sda, part.pins.scl);
      if (bus === null) {
        appendNote(`\n${part.id}: ${part.pins.sda}/${part.pins.scl} is not a hardware I2C pin pair; the emulator emulates devices on hardware I2C buses only.\n`);
        continue;
      }
      if (part.type === "oled") emu.addI2cDevice(bus, 0x3c, new Ssd1306Device((fb) => state.board3d?.setDisplay(part.id, { bitmap: fb })));
      else emu.addI2cDevice(bus, 0x68, new Mpu6050Device(() => state.env[part.id]));
    }
    if (part.type === "distance") emu.setRanger(gpioOf(part.pins.trigger), gpioOf(part.pins.echo), () => state.env[part.id] ?? envDefault(part));
    if (part.type === "neopixel") emu.addNeoPixel(gpioOf(part.pins.pin), PART_TYPES.neopixel.count, (c) => state.board3d?.setPixels(part.id, c));
  }
  syncEmuInputs();
}

function syncEmuInputs() {
  const emu = state.emu;
  if (!emu?.connected) return;
  const prof = profileOf();
  const adc = (pin, frac) => {
    const ch = prof.pins[pin]?.adc;
    if (Number.isInteger(ch)) emu.setAdc(ch, frac * 4095);
  };
  for (const part of state.project.hardware || []) {
    const g = gpioOf(part.pins.pin);
    const v = state.env[part.id] ?? envDefault(part);
    if (part.type === "button") emu.setPin(g, !state.pressed[part.id]);
    if (part.type === "pir" || part.type === "digital_in") emu.setPin(g, Boolean(v));
    if (["potentiometer", "light", "analog_in"].includes(part.type)) adc(part.pins.pin, v / 100);
    if (part.type === "temperature") adc(part.pins.pin, (v / 100 + 0.5) / 3.3);
  }
  for (const [pin, mode] of pinPlan(state.project.blocks)) {
    if (mode === "in") emu.setPin(gpioOf(pin), !state.pressed[`pin:${pin}`]);
    if (mode === "adc") adc(pin, (state.analog[pin] ?? 32768) / 65535);
  }
}

// Turns measured pin activity into what the 3D parts show.
function applyEmuPins(pins) {
  const b3 = state.board3d;
  if (!b3 || !state.project) return;
  const prof = profileOf();
  const at = (pin) => pins.get(gpioOf(pin)) ?? { level: 0, duty: 0, freq: 0 };
  for (const [pin, mode] of pinPlan(state.project.blocks)) {
    if (mode !== "out" && mode !== "pwm") continue;
    if (pin === prof.led) b3.setOnboard(at(pin).duty);
    else b3.setPart(`pin:${pin}`, at(pin).duty * 100);
  }
  for (const part of state.project.hardware || []) {
    const m = (role = "pin") => at(part.pins[role]);
    switch (part.type) {
      case "led":
      case "pwm_out":
        b3.setPart(part.id, m().duty * 100);
        break;
      case "relay":
      case "digital_out":
        b3.setPart(part.id, m().level);
        break;
      case "buzzer":
        b3.setPart(part.id, m().freq > 20 && m().duty > 0.05 ? m().freq : 0);
        break;
      case "servo": {
        const s = m("signal");
        const { min_us: lo, max_us: hi } = partSettings(part);
        if (s.freq > 20) b3.setPart(part.id, (((s.duty / s.freq) * 1e6 - lo) / (hi - lo)) * 180);
        break;
      }
      case "motor":
        b3.setPart(part.id, m("speed").duty * 100 * (m("direction").level ? -1 : 1));
        break;
      default:
        break;
    }
  }
}

// ---------------------------------------------------------------------------
// Boards
// ---------------------------------------------------------------------------

function allProfiles() {
  return [...Object.values(BOARDS), ...state.customProfiles];
}

function findProfile(id) {
  return allProfiles().find((p) => p.id === id) ?? BOARDS.pico;
}

function profileOf(project = state.project) {
  return project?.profile ?? findProfile(project?.board ?? state.board);
}

function loadProfiles() {
  try {
    const raw = JSON.parse(localStorage.getItem(PROFILES_KEY) || "[]");
    state.customProfiles = Array.isArray(raw) ? raw.slice(0, 12).flatMap((p) => {
      try {
        return [validateProfile(p)];
      } catch {
        return [];
      }
    }) : [];
  } catch {
    state.customProfiles = [];
  }
}

function storeProfiles() {
  try {
    localStorage.setItem(PROFILES_KEY, JSON.stringify(state.customProfiles));
  } catch {
    // Imported boards then last only for this visit.
  }
}

async function importProfile(input) {
  const file = input.files && input.files[0];
  input.value = "";
  if (!file) return;
  try {
    if (file.size > 64 * 1024) throw new Error("the file is larger than 64 KB");
    const prof = validateProfile(JSON.parse(await file.text()));
    state.customProfiles = [...state.customProfiles.filter((p) => p.id !== prof.id), prof];
    storeProfiles();
    state.board = prof.id;
    renderLaunch();
    toast(`Added ${prof.name}`);
  } catch (err) {
    alert(`Could not add that board: ${err.message}`);
  }
}

// ---------------------------------------------------------------------------
// Virtual board (3D + simulator)
// ---------------------------------------------------------------------------

function ensureBoard3D() {
  if (state.board3d !== undefined) return state.board3d;
  if (!createBoard3D) {
    // Not loaded yet: build it when three.js arrives.
    board3dReady.then(() => {
      if (state.board3d === undefined && state.project && !$("screen-editor").hidden) {
        ensureBoard3D();
        state.partsKey = "";
        renderParts();
      }
    });
    return null;
  }
  state.board3d = createBoard3D($("sim-stage"), { interactive: true, autoRotate: false });
  $("sim-fallback").hidden = Boolean(state.board3d);
  $("sim-stage").hidden = !state.board3d;
  if (state.board3d) {
    state.board3d.onButton((id, down) => {
      state.pressed[id] = down;
      syncEmuInputs();
      if (down && (state.sim || state.emu)) note("pressed");
    });
  }
  return state.board3d;
}

const PIN_PART = { out: "led", pwm: "led", in: "button", adc: "potentiometer" };

// What the 3D workbench shows: the parts of the hardware design, plus a stand-in
// part for every pin a pin block uses.
function sceneItems() {
  const prof = profileOf();
  const items = [];
  const plan = state.project.mode === "blocks" ? pinPlan(state.project.blocks) : new Map();
  for (const [pin, mode] of plan) {
    if (pin === prof.led || !prof.pins[pin]) continue;
    items.push({ id: `pin:${pin}`, type: PIN_PART[mode], pins: [pin], label: pin, range: mode === "adc" ? [0, 65535] : [0, 1] });
  }
  for (const part of state.project.hardware || []) {
    const spec = PART_TYPES[part.type];
    items.push({ id: part.id, type: part.type, pins: Object.values(part.pins), label: `${part.id} · ${Object.values(part.pins).join("/")}`, range: spec.sim });
  }
  return items;
}

// The same maths as the generated MicroPython, from the tilt the sliders set.
function imuReading(env, axis) {
  const { pitch = 0, roll = 0 } = env || {};
  const r = Math.PI / 180;
  const ax = -Math.sin(pitch * r);
  const ay = Math.sin(roll * r) * Math.cos(pitch * r);
  const az = Math.cos(roll * r) * Math.cos(pitch * r);
  const deg = (x) => Math.round((x * 180) / Math.PI * 10) / 10;
  if (axis === "pitch") return deg(Math.atan2(-ax, Math.hypot(ay, az)));
  if (axis === "roll") return deg(Math.atan2(ay, az));
  const v = { ax, ay, az }[axis];
  return v === undefined ? 0 : Math.round(v * 1000) / 1000;
}

function envDefault(part) {
  if (part.type === "imu") return { pitch: 0, roll: 0 };
  if (!PART_TYPES[part.type].sim) return 0;
  const [lo, hi] = PART_TYPES[part.type].sim;
  return hi <= 1 ? 0 : Math.round((lo + hi) / 2);
}

function renderParts() {
  const prof = profileOf();
  const items = sceneItems();
  const key = JSON.stringify([prof.id, items]);
  if (key === state.partsKey) return;
  state.partsKey = key;
  state.board3d?.setScene(prof, items);
  state.board3d?.start();
  const box = $("analog-controls");
  box.replaceChildren();
  const row = (id, label, input, out) => box.append(el("label", { class: "knob-row", for: id }, el("span", { text: label }), input, out));
  for (const item of items) {
    if (item.id.startsWith("pin:") && item.type === "potentiometer") {
      const pin = item.pins[0];
      if (!(pin in state.analog)) state.analog[pin] = 32768;
      const id = `knob-${pin}`;
      const input = el("input", { id, type: "range", min: "0", max: "65535", step: "1", class: "knob" });
      input.value = String(state.analog[pin]);
      const out = el("output", { for: id, class: "mono", text: String(state.analog[pin]) });
      input.addEventListener("input", () => {
        state.analog[pin] = Number(input.value);
        out.textContent = input.value;
        state.board3d?.setInput(item.id, state.analog[pin]);
        syncEmuInputs();
        if (state.sim || state.emu) note("analog");
      });
      state.board3d?.setInput(item.id, state.analog[pin]);
      row(id, `Sensor on ${pin}`, input, out);
    }
  }
  for (const part of state.project.hardware || []) {
    if (part.type !== "imu") continue;
    if (!(part.id in state.env)) state.env[part.id] = envDefault(part);
    for (const axis of ["pitch", "roll"]) {
      const id = `env-${part.id}-${axis}`;
      const input = el("input", { id, type: "range", min: "-90", max: "90", step: "1", class: "knob" });
      input.value = String(state.env[part.id][axis]);
      const out = el("output", { for: id, class: "mono", text: `${state.env[part.id][axis]}°` });
      input.addEventListener("input", () => {
        state.env[part.id] = { ...state.env[part.id], [axis]: Number(input.value) };
        out.textContent = `${input.value}°`;
        state.board3d?.setInput(part.id, state.env[part.id]);
        if (state.sim || state.emu) note("analog");
      });
      state.board3d?.setInput(part.id, state.env[part.id]);
      row(id, `${part.id} tilt ${axis}`, input, out);
    }
  }
  for (const part of state.project.hardware || []) {
    const spec = PART_TYPES[part.type];
    if (spec.io !== "in") continue;
    if (!(part.id in state.env)) state.env[part.id] = envDefault(part);
    const id = `env-${part.id}`;
    const [lo, hi] = spec.sim;
    if (hi <= 1) {
      // Two-state inputs: a switch here (buttons can also be clicked in 3D).
      const input = el("input", { id, type: "checkbox", class: "toggle" });
      input.checked = part.type === "button" ? Boolean(state.pressed[part.id]) : Boolean(state.env[part.id]);
      input.addEventListener("change", () => {
        if (part.type === "button") state.pressed[part.id] = input.checked;
        else state.env[part.id] = input.checked ? 1 : 0;
        state.board3d?.setInput(part.id, part.type === "button" ? input.checked : state.env[part.id]);
        syncEmuInputs();
        if (state.sim || state.emu) note(part.type === "button" ? "pressed" : "analog");
      });
      row(id, `${part.id} (${spec.label})`, input, el("output", { class: "mono", text: spec.unit }));
      continue;
    }
    const input = el("input", { id, type: "range", min: String(lo), max: String(hi), step: "1", class: "knob" });
    input.value = String(state.env[part.id]);
    const out = el("output", { for: id, class: "mono", text: `${state.env[part.id]} ${spec.unit}` });
    input.addEventListener("input", () => {
      state.env[part.id] = Number(input.value);
      out.textContent = `${input.value} ${spec.unit}`;
      state.board3d?.setInput(part.id, state.env[part.id]);
      syncEmuInputs();
      if (state.sim || state.emu) note("analog");
    });
    state.board3d?.setInput(part.id, state.env[part.id]);
    row(id, `${part.id} (${spec.label})`, input, out);
  }
}

function simSleep(ms) {
  return new Promise((resolve) => {
    const wake = () => {
      clearTimeout(timer);
      state.simWakers.delete(wake);
      resolve();
    };
    const timer = setTimeout(wake, ms);
    state.simWakers.add(wake);
  });
}

function setSimState(text, running) {
  $("sim-state").textContent = text;
  $("sim-state").classList.toggle("running", running);
  $("run").classList.toggle("running", running);
}

function stopSim() {
  if (!state.sim) return;
  state.sim.stop();
  for (const wake of [...state.simWakers]) wake();
}

async function runSim() {
  if (state.project.mode === "code") {
    appendNote("\nThe virtual board runs block programs. Connect a board to run your Python.\n");
    return;
  }
  const { errors } = projectCode(state.project);
  if (errors.length) {
    showErrors(errors);
    appendNote("\nFix the problems under the program first.\n");
    return;
  }
  if (state.sim) {
    // Restart with the current program once the old run has unwound.
    state.restartSim = true;
    stopSim();
    return;
  }
  selectTab("board");
  const board3d = ensureBoard3D();
  board3d?.resetLevels();
  const prof = profileOf();
  const sim = new Simulator({
    sleep: simSleep,
    output: (pin, level) => (pin === prof.led ? board3d?.setOnboard(level) : board3d?.setPart(`pin:${pin}`, level * 100)),
    print: (text) => appendConsole(text),
    pressed: (pin) => Boolean(state.pressed[`pin:${pin}`]),
    analog: (pin) => state.analog[pin] ?? 32768,
    readPart: (part) => (part.type === "button" ? (state.pressed[part.id] ? 1 : 0) : (state.env[part.id] ?? envDefault(part))),
    writePart: (part, value) => board3d?.setPart(part.id, value),
    display: (part, row, text) => {
      const lines = (state.oled[part.id] ||= Array(8).fill(""));
      if (row === null) lines.fill("");
      else lines[row] = text;
      board3d?.setDisplay(part.id, { lines });
    },
    pixels: (part, index, rgb) => {
      const c = (state.strips[part.id] ||= Array.from({ length: PART_TYPES.neopixel.count }, () => [0, 0, 0]));
      if (index === null) c.forEach((_, i) => (c[i] = rgb));
      else c[index] = rgb;
      board3d?.setPixels(part.id, c);
    },
    readImu: (part, axis) => imuReading(state.env[part.id], axis),
  });
  state.oled = {};
  state.strips = {};
  state.sim = sim;
  setSimState("Running on the virtual board", true);
  renderConnection();
  note("ran");
  let outcome = "finished";
  try {
    outcome = await sim.run(state.project.blocks, state.project.board, {
      hardware: state.project.hardware || [],
      models: state.project.models || [],
      profile: state.project.profile || null,
    });
  } catch (err) {
    appendNote(`\n${err.message}\n`);
    outcome = "error";
  } finally {
    state.sim = null;
    renderAi();
    setSimState(outcome === "finished" ? "Finished" : outcome === "stopped" ? "Stopped" : "Idle", false);
    renderConnection();
  }
  if (state.restartSim) {
    state.restartSim = false;
    runSim();
  }
}

const VIEW_TABS = ["board", "python", "plot"];

// Only the selected tab of each tab list is in the Tab order.
function syncTabStops() {
  for (const t of document.querySelectorAll('[role="tab"]')) t.tabIndex = t.getAttribute("aria-selected") === "true" ? 0 : -1;
}

function selectTab(which) {
  for (const k of VIEW_TABS) {
    $(`tab-${k}`).setAttribute("aria-selected", String(k === which));
    $(`pane-${k}`).hidden = k !== which;
  }
  syncTabStops();
  if (which === "board") ensureBoard3D();
  if (which === "plot") schedulePlot();
}

// --- Plot ----------------------------------------------------------------------------

// Same order as the .swatch.sN classes in launchpad.css.
const PLOT_COLORS = ["--amber", "--teal", "--green", "--purple", "--danger", "--amber-light"];
let plotFrame = 0;
let plotDrawn = -1;

// Redraws at most once a frame, and only while the Plot tab is showing.
function schedulePlot() {
  if (plotFrame || $("pane-plot").hidden) return;
  plotFrame = requestAnimationFrame(renderPlot);
}

function renderPlot() {
  plotFrame = 0;
  const canvas = $("plot-canvas");
  const box = canvas.parentElement.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  const w = Math.max(1, Math.floor(box.width));
  const h = Math.max(1, Math.floor(box.height));
  const sized = canvas.width === Math.round(w * dpr) && canvas.height === Math.round(h * dpr);
  if (sized && plotDrawn === state.plot.version) return;
  if (!sized) {
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
  }
  plotDrawn = state.plot.version;
  const css = getComputedStyle(document.documentElement);
  const colors = PLOT_COLORS.map((v) => css.getPropertyValue(v).trim());
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  drawPlot(ctx, state.plot, w, h, { grid: css.getPropertyValue("--border-strong").trim(), text: css.getPropertyValue("--muted").trim(), colors });
  const latest = state.plot.latest();
  $("plot-empty").hidden = latest.length > 0;
  $("plot-dropped").hidden = !state.plot.dropped;
  // Swatches use classes, not inline styles: the CSP allows no style attributes.
  $("plot-legend").replaceChildren(
    ...latest.map((s, k) => el("li", {}, el("span", { class: `swatch s${k % colors.length}` }), el("span", { text: `${s.name} ` }), el("strong", { text: formatValue(s.value) }))),
  );
  canvas.setAttribute(
    "aria-label",
    latest.length ? `Plot of ${state.plot.count} readings. Latest: ${latest.map((s) => `${s.name} ${formatValue(s.value)}`).join(", ")}.` : "Plot: no numbers printed yet",
  );
}

function clearPlot() {
  state.plot.clear();
  schedulePlot();
}

async function startHero() {
  await board3dReady;
  const hero = createBoard3D($("hero-3d"), { interactive: true, autoRotate: true, compact: true });
  if (!hero) return;
  state.hero = hero;
  hero.setScene(findProfile(state.board), []);
  hero.start();
  $("hero-art").classList.add("has-3d");
  let on = 0;
  setInterval(() => {
    if ($("screen-launch").hidden) return;
    on = on ? 0 : 1;
    hero.setOnboard(on);
  }, 500);
}

// ---------------------------------------------------------------------------
// Missions, XP and badges
// ---------------------------------------------------------------------------

function loadProgress() {
  try {
    state.progress = cleanProgress(JSON.parse(localStorage.getItem(PROGRESS_KEY) || "null"), STARTERS);
  } catch {
    state.progress = emptyProgress();
  }
}

function storeProgress() {
  try {
    localStorage.setItem(PROGRESS_KEY, JSON.stringify({ missions: state.progress.missions }));
  } catch {
    // Progress then lasts only for this visit.
  }
}

function currentMission() {
  return state.project ? STARTERS.find((m) => m.id === state.project.starter) : undefined;
}

function renderPlayer() {
  const rank = rankFor(state.progress.xp);
  $("player-rank").textContent = rank.name;
  $("player-xp").textContent = String(state.progress.xp);
  $("xpbar-fill").style.width = `${Math.round(rank.progress * 100)}%`;
  $("player").title = rank.next
    ? `${rank.next.xp - state.progress.xp} XP to ${rank.next.name}. Progress is kept in this browser.`
    : "Top rank reached. Progress is kept in this browser.";
}

let toastTimer = 0;
function toast(text) {
  const t = $("toast");
  t.textContent = text;
  t.hidden = false;
  t.classList.remove("show");
  void t.offsetWidth; // restart the animation
  t.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    t.hidden = true;
  }, 2600);
}

function nextMission(after) {
  const i = STARTERS.findIndex((m) => m.id === after);
  const order = [...STARTERS.slice(i + 1), ...STARTERS.slice(0, i + 1)];
  return order.find((m) => !missionStatus(state.progress, m).complete) ?? null;
}

function celebrate(mission) {
  $("celebrate-title").textContent = `${mission.title}: badge “${mission.badge}” earned`;
  const rank = rankFor(state.progress.xp);
  $("celebrate-text").textContent = `+${XP_MISSION_BONUS} XP mission bonus. You are a ${rank.name} with ${state.progress.xp} XP.`;
  const next = nextMission(mission.id);
  const btn = $("celebrate-next");
  btn.hidden = !next;
  btn.onclick = () => {
    if (next) startMission(next);
  };
  $("celebrate").showModal();
}

// Re-checks the open mission and records anything newly met.
function checkMission() {
  const mission = currentMission();
  if (!mission) return;
  const met = evaluate(mission, state.project, state.events);
  const result = record(state.progress, STARTERS, mission.id, met);
  if (result.newly.length === 0) return;
  state.progress = result.progress;
  storeProgress();
  renderPlayer();
  renderMission();
  const names = result.newly.map((id) => mission.objectives.find((o) => o.id === id).text);
  toast(`+${result.newly.length * XP_PER_OBJECTIVE} XP · ${names[names.length - 1]}`);
  if (result.completed) setTimeout(() => celebrate(mission), 500);
}

function note(event) {
  if (!state.project) return;
  state.events.add(event);
  checkMission();
}

function renderMission() {
  const mission = currentMission();
  const panel = $("mission-panel");
  panel.hidden = !mission;
  if (!mission) return;
  const status = missionStatus(state.progress, mission);
  const done = new Set(state.progress.missions[mission.id]?.done ?? []);
  const n = STARTERS.indexOf(mission) + 1;
  $("mission-tag").textContent = `Mission ${String(n).padStart(2, "0")}`;
  $("mission-tag").dataset.color = mission.color;
  $("mission-score").textContent = `${status.done}/${status.total}`;
  $("mission-title").textContent = mission.title;
  $("mission-meter").style.width = `${Math.round((status.done / status.total) * 100)}%`;
  $("objectives").replaceChildren(
    ...mission.objectives.map((o) =>
      el(
        "li",
        { class: done.has(o.id) ? "done" : "" },
        el("span", { class: "tick", "aria-hidden": "true", text: done.has(o.id) ? "✓" : "" }),
        el("span", { text: o.text }),
        el("span", { class: "xp mono", text: `+${XP_PER_OBJECTIVE}` }),
      ),
    ),
  );
  panel.classList.toggle("complete", status.complete);
}

function startMission(mission) {
  let prof = findProfile(state.board);
  let hardware = [];
  if (mission.hardware) {
    // Part missions run on any board: pins are chosen for the board picked.
    hardware = mission.hardware(prof);
    if (!hardware) {
      prof = BOARDS.pico;
      hardware = mission.hardware(prof);
      toast(`${findProfile(state.board).name} lacks the pins this mission needs; using the Raspberry Pi Pico`);
    }
  } else if (!prof.id.startsWith("pico")) {
    // Pin missions name Pico pins.
    prof = BOARDS.pico;
    toast("This mission uses Pico pin names, so it opens on the Raspberry Pi Pico");
  }
  openProject(
    newProject({
      name: mission.title,
      board: prof.id,
      profile: prof.custom ? prof : null,
      blocks: mission.build(),
      starter: mission.id,
      hardware,
      models: mission.models ? mission.models() : [],
    }),
  );
}

// ---------------------------------------------------------------------------
// Storage (per-browser convenience only; export is the real save)
// ---------------------------------------------------------------------------

// A project is saved once it has been changed (or was opened from the list),
// so trying missions does not fill "Your projects". A full store refuses new
// projects with a message instead of dropping old ones.
function storeProject() {
  try {
    state.projectId = saveProject(storage, state.project, state.projectId);
  } catch (err) {
    if (err instanceof StoreFullError && !state.storeFullWarned) {
      state.storeFullWarned = true;
      toast(err.message);
    }
  }
}

function snapshot() {
  return JSON.stringify(toEoStudio(state.project));
}

// --- Undo / redo ----------------------------------------------------------------------

let typingTimer = 0; // pending "end of a typing step" in the Python editor

function renderHistory() {
  $("undo").disabled = !state.history.canUndo();
  $("redo").disabled = !state.history.canRedo();
}

function restore(project) {
  if (!project) return;
  // A pending typing step belongs to the state being left.
  clearTimeout(typingTimer);
  typingTimer = 0;
  stopSim();
  state.project = project;
  state.committed = snapshot();
  state.partsKey = "";
  storeProject();
  renderEditor();
  renderHistory();
}

function undo() {
  restore(state.history.undo(state.project));
}

function redo() {
  restore(state.history.redo(state.project));
}

// ---------------------------------------------------------------------------
// Launch screen
// ---------------------------------------------------------------------------

function renderLaunch() {
  const boards = $("board-list");
  boards.replaceChildren();
  for (const b of allProfiles()) {
    const checked = b.id === state.board;
    boards.append(
      el(
        "button",
        {
          class: `board${checked ? " selected" : ""}`,
          type: "button",
          role: "radio",
          "aria-checked": String(checked),
          onclick: () => {
            state.board = b.id;
            state.hero?.setScene(b, []);
            renderLaunch();
          },
        },
        el("strong", { text: b.name }),
        el("span", { class: "muted", text: `${b.chip} · ${Object.values(b.pins).filter((p) => p.caps.length).length} usable pins${b.custom ? " · imported" : ""}` }),
      ),
    );
  }

  const starters = $("starter-list");
  starters.replaceChildren();
  let completed = 0;
  STARTERS.forEach((s, i) => {
    const st = missionStatus(state.progress, s);
    if (st.complete) completed += 1;
    const xp = s.objectives.length * XP_PER_OBJECTIVE + XP_MISSION_BONUS;
    const label = st.complete ? "Complete" : st.started ? `${st.done}/${st.total} done` : "New";
    starters.append(
      el(
        "button",
        {
          class: `mission${st.complete ? " complete" : ""}`,
          type: "button",
          "data-color": s.color,
          onclick: () => startMission(s),
        },
        el(
          "span",
          { class: "mission-top" },
          el("span", { class: "mission-num mono", text: `MISSION ${String(i + 1).padStart(2, "0")}` }),
          el("span", { class: `pill${st.complete ? " ok" : st.started ? " go" : ""}`, text: label }),
        ),
        el("strong", { text: s.title }),
        el("span", { text: s.summary }),
        el("span", { class: "muted small", text: `Needs: ${s.needs}` }),
        el(
          "span",
          { class: "mission-foot" },
          el("span", { class: "meter", "aria-hidden": "true" }, (() => {
            const f = el("span", { class: "meter-fill" });
            f.style.width = `${Math.round((st.done / st.total) * 100)}%`;
            return f;
          })()),
          el("span", { class: "mono reward", text: `${xp} XP · ${s.badge}` }),
        ),
      ),
    );
  });
  $("mission-count").textContent = `${completed}/${STARTERS.length} complete`;

  $("badge-list").replaceChildren(
    ...STARTERS.map((s) => {
      const earned = missionStatus(state.progress, s).complete;
      return el(
        "div",
        { class: `badge${earned ? " earned" : ""}`, "data-color": s.color, title: earned ? `Earned in ${s.title}` : `Complete ${s.title} to earn` },
        el("span", { class: "badge-medal", "aria-hidden": "true", text: earned ? "★" : "?" }),
        el("span", { class: "badge-name", text: earned ? s.badge : "Locked" }),
        el("span", { class: "muted small", text: s.title }),
      );
    }),
  );
  renderPlayer();

  const saved = listProjects(storage);
  $("resume").hidden = !saved.length;
  if (saved.length) {
    $("resume-name").textContent = saved[0].project.name;
    $("resume-open").onclick = () => openProject(saved[0].project, saved[0].id);
  }
  $("projects-section").hidden = !saved.length;
  const when = (iso) => {
    const d = new Date(iso);
    return Number.isNaN(d.getTime()) ? "" : d.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
  };
  $("project-list").replaceChildren(
    ...saved.slice(0, 24).map(({ id, project }) => {
      const prof = project.profile ?? BOARDS[project.board];
      return el(
        "div",
        { class: "project-card" },
        el(
          "button",
          { class: "project-open", type: "button", onclick: () => openProject(project, id) },
          el("strong", { text: project.name }),
          el("span", { class: "muted small", text: `${prof?.name ?? project.board} · ${(project.hardware || []).length} parts · ${when(project.modified)}` }),
        ),
        el(
          "span",
          { class: "project-actions" },
          el("button", {
            class: "icon",
            type: "button",
            title: "Duplicate",
            "aria-label": `Duplicate ${project.name}`,
            text: "⧉",
            onclick: () => {
              try {
                duplicateProject(storage, id);
              } catch (err) {
                toast(err.message);
              }
              renderLaunch();
            },
          }),
          el("button", {
            class: "icon",
            type: "button",
            title: "Delete",
            "aria-label": `Delete ${project.name}`,
            text: "✕",
            onclick: () => {
              if (!confirm(`Delete "${project.name}" from this browser? Export it first if you want to keep it.`)) return;
              deleteProject(storage, id);
              renderLaunch();
            },
          }),
        ),
      );
    }),
  );
}

function showScreen(name) {
  $("screen-launch").hidden = name !== "launch";
  $("screen-editor").hidden = name !== "editor";
  $("screen-cad").hidden = name !== "cad";
}

function openProject(project, id = null) {
  stopSim();
  state.projectId = id;
  state.history.clear();
  state.storeFullWarned = false;
  clearTimeout(typingTimer);
  typingTimer = 0;
  state.restartSim = false;
  state.project = project;
  state.board = project.board;
  state.target = "root";
  state.events = new Set();
  state.pressed = {};
  state.env = {};
  state.partsKey = "";
  selectSide("blocks");
  if (state.emu) state.emu.disconnect();
  renderTargets();
  $("console").textContent = "";
  clearPlot();
  if (state.conn && state.conn.connected) state.events.add("connected");
  if (id) storeProject();
  state.committed = snapshot();
  renderHistory();
  showScreen("editor");
  window.scrollTo(0, 0);
  selectTab("board");
  state.board3d?.resetLevels();
  setSimState("Idle", false);
  renderEditor();
  checkMission();
}

// ---------------------------------------------------------------------------
// Editor
// ---------------------------------------------------------------------------

function changed() {
  state.project.modified = new Date().toISOString();
  state.history.record(state.committed);
  state.committed = snapshot();
  renderHistory();
  storeProject();
  renderEditor();
  checkMission();
  // Live editing: a running virtual board picks up the new program at once.
  if (state.sim) runSim();
}

// --- Drag and drop -----------------------------------------------------------
// Palette blocks drag in as new blocks; program blocks drag to move. Clicking
// and the arrow buttons do the same without a pointer.

const DRAG_NEW = "application/x-eostudio-new-block";
const DRAG_MOVE = "application/x-eostudio-move-block";
let dropLine = null;

function clearDrop() {
  dropLine?.remove();
  dropLine = null;
  for (const n of document.querySelectorAll(".block-list.drop-over")) n.classList.remove("drop-over");
}

// Index in `box`'s list where a drop at clientY lands.
function dropIndex(box, clientY) {
  const kids = [...box.children].filter((c) => c.classList.contains("block"));
  const i = kids.findIndex((c) => {
    const r = c.getBoundingClientRect();
    return clientY < r.top + r.height / 2;
  });
  return { index: i === -1 ? kids.length : i, before: i === -1 ? box.querySelector(":scope > .add-here") : kids[i] };
}

function wireDropTarget(box, targetId) {
  box.dataset.target = targetId;
  box.addEventListener("dragover", (e) => {
    const types = [...e.dataTransfer.types];
    if (!types.includes(DRAG_NEW) && !types.includes(DRAG_MOVE)) return;
    e.preventDefault();
    e.stopPropagation();
    e.dataTransfer.dropEffect = types.includes(DRAG_MOVE) ? "move" : "copy";
    const { before } = dropIndex(box, e.clientY);
    if (!dropLine) dropLine = el("div", { class: "drop-line", "aria-hidden": "true" });
    for (const n of document.querySelectorAll(".block-list.drop-over")) if (n !== box) n.classList.remove("drop-over");
    box.classList.add("drop-over");
    if (dropLine.nextSibling !== before || dropLine.parentNode !== box) box.insertBefore(dropLine, before);
  });
  box.addEventListener("dragleave", (e) => {
    if (!box.contains(e.relatedTarget)) {
      box.classList.remove("drop-over");
      if (dropLine?.parentNode === box) dropLine.remove();
    }
  });
  box.addEventListener("drop", (e) => {
    e.preventDefault();
    e.stopPropagation();
    const { index } = dropIndex(box, e.clientY);
    clearDrop();
    const list = findList(targetId);
    if (!list) return;
    const type = e.dataTransfer.getData(DRAG_NEW);
    if (type && BLOCK_TYPES[type]) {
      if (countBlocks(state.project.blocks) >= LIMITS.maxBlocks) {
        showErrors([`A program can hold up to ${LIMITS.maxBlocks} blocks.`]);
        return;
      }
      const block = makeBlock(type);
      list.splice(index, 0, block);
      if (block.body) state.target = block.id;
      changed();
      return;
    }
    const id = e.dataTransfer.getData(DRAG_MOVE);
    const from = id && findParentList(id);
    if (!from) return;
    const block = from.find((b) => b.id === id);
    // A block cannot go inside itself.
    if (targetId !== "root" && containsId(block, targetId)) return;
    const at = from.indexOf(block);
    from.splice(at, 1);
    list.splice(from === list && at < index ? index - 1 : index, 0, block);
    changed();
  });
}

function findList(id, list = state.project.blocks) {
  if (id === "root") return state.project.blocks;
  for (const b of list) {
    if (b.id === id) return b.body;
    if (b.body) {
      const found = findList(id, b.body);
      if (found) return found;
    }
  }
  return null;
}

function findParentList(id, list = state.project.blocks) {
  for (const b of list) {
    if (b.id === id) return list;
    if (b.body) {
      const found = findParentList(id, b.body);
      if (found) return found;
    }
  }
  return null;
}

function containsId(block, id) {
  return block.id === id || (block.body || []).some((c) => containsId(c, id));
}

function renderPalette() {
  const root = $("palette-groups");
  root.replaceChildren();
  const groups = {};
  for (const [type, spec] of Object.entries(BLOCK_TYPES)) (groups[spec.group] ||= []).push([type, spec]);
  for (const [group, items] of Object.entries(groups)) {
    const box = el("div", { class: "palette-group" }, el("h2", { class: "group-heading", text: group }));
    for (const [type, spec] of items) {
      box.append(
        el("button", {
          class: `pal-block g-${group.toLowerCase()}`,
          type: "button",
          draggable: "true",
          "data-group": group.toLowerCase(),
          text: spec.label,
          onclick: () => addBlock(type),
          ondragstart: (e) => {
            e.dataTransfer.setData(DRAG_NEW, type);
            e.dataTransfer.effectAllowed = "copy";
          },
          ondragend: clearDrop,
        }),
      );
    }
    root.append(box);
  }
}

function addBlock(type) {
  if (countBlocks(state.project.blocks) >= LIMITS.maxBlocks) {
    showErrors([`A program can hold up to ${LIMITS.maxBlocks} blocks.`]);
    return;
  }
  const list = findList(state.target) || state.project.blocks;
  const block = makeBlock(type);
  list.push(block);
  if (block.body) state.target = block.id;
  changed();
}

function paramControl(block, key, spec) {
  const id = `${block.id}-${key}`;
  const commit = (value, input) => {
    try {
      const [clean] = sanitizeBlocks([{ type: block.type, params: { ...block.params, [key]: value } }]);
      block.params[key] = clean.params[key];
      input.removeAttribute("aria-invalid");
      changed();
    } catch (err) {
      input.setAttribute("aria-invalid", "true");
      showErrors([err.message]);
    }
  };
  let input;
  const select = (options) => {
    input = el("select", { id, class: "param" });
    for (const [value, label] of options) {
      const opt = el("option", { value, text: label });
      if (value === block.params[key]) opt.selected = true;
      input.append(opt);
    }
    // Keep a value the list no longer offers visible, so it can be fixed.
    if (!options.some(([v]) => v === block.params[key])) {
      const opt = el("option", { value: block.params[key], text: block.params[key] ? `${block.params[key]} (missing)` : "choose…" });
      opt.selected = true;
      input.prepend(opt);
    }
    input.addEventListener("change", () => commit(input.value, input));
  };
  const prof = profileOf();
  if (spec.kind === "choice") {
    select(spec.choices.map((c) => [c, c]));
  } else if (spec.kind === "pin") {
    select(Object.keys(prof.pins).filter((p) => prof.pins[p].caps.length).map((p) => [p, p === prof.led ? "on-board LED" : p]));
  } else if (spec.kind === "part") {
    const parts = (state.project.hardware || []).filter((p) => PART_TYPES[p.type].io === spec.io);
    select(parts.map((p) => [p.id, `${p.id} (${PART_TYPES[p.type].label})`]));
  } else if (spec.kind === "model") {
    select((state.project.models || []).map((m) => [m.name, m.name]));
  } else if (spec.kind === "var" || spec.kind === "value" || spec.kind === "label") {
    // Free text with suggestions: variables in use, or the models' labels.
    const listId = `${id}-list`;
    const known = spec.kind === "label" ? [...new Set((state.project.models || []).flatMap((m) => m.labels))] : [...programVars(state.project.blocks, state.project.models || [])];
    input = el("input", { id, class: `param ${spec.kind === "label" ? "text" : "var"}`, type: "text", list: listId, spellcheck: "false", autocomplete: "off", maxlength: "24" });
    input.value = String(block.params[key]);
    input.addEventListener("change", () => commit(input.value, input));
    const list = el("datalist", { id: listId });
    for (const k of known) list.append(el("option", { value: k }));
    return [el("label", { class: "visually-hidden", for: id, text: `${BLOCK_TYPES[block.type].label} ${key}` }), input, list];
  } else if (spec.kind === "text") {
    input = el("input", { id, class: "param text", type: "text", maxlength: String(spec.maxLength) });
    input.value = block.params[key];
    input.addEventListener("change", () => commit(input.value, input));
  } else {
    input = el("input", {
      id,
      class: "param num",
      type: "number",
      min: String(spec.min),
      max: String(spec.max),
      step: spec.kind === "int" ? "1" : "0.01",
      inputmode: spec.kind === "int" ? "numeric" : "decimal",
    });
    input.value = String(block.params[key]);
    input.addEventListener("change", () => commit(input.value, input));
  }
  const suffix = { seconds: "s", percent: "%", times: "times", into: "", value: "" }[key];
  return [el("label", { class: "visually-hidden", for: id, text: `${BLOCK_TYPES[block.type].label} ${key}` }), input, suffix ? el("span", { class: "muted", text: suffix }) : null];
}

function renderBlock(block) {
  const spec = BLOCK_TYPES[block.type];
  const head = el("div", { class: "block-head" }, el("span", { class: "block-label", text: spec.label }));
  for (const [key, p] of Object.entries(spec.params)) head.append(...paramControl(block, key, p).filter(Boolean));
  const move = (delta) => {
    const list = findParentList(block.id);
    const i = list.indexOf(block);
    const j = i + delta;
    if (j < 0 || j >= list.length) return;
    [list[i], list[j]] = [list[j], list[i]];
    changed();
  };
  head.append(
    el("span", { class: "spacer" }),
    el("button", { class: "icon", type: "button", title: "Move up", "aria-label": `Move ${spec.label} up`, text: "↑", onclick: () => move(-1) }),
    el("button", { class: "icon", type: "button", title: "Move down", "aria-label": `Move ${spec.label} down`, text: "↓", onclick: () => move(1) }),
    el("button", {
      class: "icon",
      type: "button",
      title: "Delete",
      "aria-label": `Delete ${spec.label}`,
      text: "✕",
      onclick: () => {
        const list = findParentList(block.id);
        list.splice(list.indexOf(block), 1);
        if (containsId(block, state.target)) state.target = "root";
        changed();
      },
    }),
  );
  head.prepend(el("span", { class: "grip", "aria-hidden": "true", title: "Drag to move", text: "⠿" }));
  const node = el("div", { class: `block g-${spec.group.toLowerCase()}`, draggable: "true" }, head);
  node.addEventListener("dragstart", (e) => {
    // Let text fields and menus keep their own dragging and selection.
    if (e.target !== node) return;
    e.stopPropagation();
    e.dataTransfer.setData(DRAG_MOVE, block.id);
    e.dataTransfer.effectAllowed = "move";
    requestAnimationFrame(() => node.classList.add("drag-ghost"));
  });
  node.addEventListener("dragend", () => {
    node.classList.remove("drag-ghost");
    clearDrop();
  });
  if (spec.body) node.append(renderList(block.body, block.id));
  return node;
}

function renderList(list, targetId) {
  const box = el("div", { class: `block-list${targetId === "root" ? " root" : ""}${state.target === targetId ? " target" : ""}` });
  wireDropTarget(box, targetId);
  for (const b of list) box.append(renderBlock(b));
  box.append(
    el("button", {
      class: "add-here",
      type: "button",
      "aria-pressed": String(state.target === targetId),
      text: state.target === targetId ? "New blocks go here" : "Add blocks here",
      onclick: () => {
        state.target = targetId;
        renderEditor();
      },
    }),
  );
  return box;
}

function showErrors(errors) {
  const ul = $("errors");
  ul.replaceChildren(...errors.map((e) => el("li", { text: e })));
}

function renderEditor() {
  const p = state.project;
  const board = profileOf(p);
  if (document.activeElement !== $("project-name")) $("project-name").value = p.name;
  $("board-name").textContent = board.name;
  const codeMode = p.mode === "code";
  $("blocks-view").hidden = codeMode;
  $("code-view").hidden = !codeMode;
  $("spane-blocks").classList.toggle("disabled", codeMode);
  renderHardware();
  renderAi();
  $("mode-blocks").setAttribute("aria-pressed", String(!codeMode));
  $("mode-code").setAttribute("aria-pressed", String(codeMode));
  if (!codeMode) {
    const root = $("program");
    root.replaceChildren(renderList(p.blocks, "root"));
    $("target-hint").textContent = p.blocks.length === 0 ? "Drag a block here from the left to start." : "";
  } else if ($("code-edit").value !== p.code) {
    $("code-edit").value = p.code;
  }
  if (codeMode) renderCodeEditor();
  const { code, errors } = projectCode(p);
  renderHighlighted($("code-preview"), code);
  showErrors(errors);
  renderConnection();
  renderMission();
  renderParts();
}

function renderConnection() {
  const usb = Boolean(state.conn && state.conn.connected);
  const emu = Boolean(state.emu && state.emu.connected);
  const supported = BoardConnection.supported();
  $("connect").hidden = state.runTarget !== "usb";
  $("connect").textContent = usb ? "Disconnect" : "Connect";
  $("connect").disabled = !supported;
  $("run").disabled = state.busy || (state.runTarget === "usb" && !usb);
  // A real board needs a connection; the emulated one keeps main.py itself.
  $("save-board").disabled = state.busy || state.runTarget === "sim" || (state.runTarget === "usb" && !usb);
  $("stop").disabled = !state.sim && !(state.runTarget === "usb" ? usb : emu);
  const name = (state.project ? profileOf() : findProfile(state.board)).name;
  $("status").textContent = usb ? `Connected to ${name}` : emu ? "Emulated RP2040 running" : "Not connected";
  $("status").classList.toggle("on", usb || emu);
}

// ---------------------------------------------------------------------------
// Board
// ---------------------------------------------------------------------------

// Output from the program (simulator, emulator or board): also plotted.
function appendConsole(text) {
  if (!text) return;
  state.plot.push(text);
  schedulePlot();
  writeConsole(text);
}

// The page's own messages: never plotted, and a half-received number from
// the board before one is not completed by it.
function appendNote(text) {
  state.plot.dropPartial();
  writeConsole(text);
}

function writeConsole(text) {
  if (!text) return;
  const con = $("console");
  const next = (con.textContent + text).slice(-CONSOLE_LIMIT);
  con.textContent = next;
  con.scrollTop = con.scrollHeight;
}

async function toggleConnection() {
  try {
    if (state.conn && state.conn.connected) {
      await state.conn.disconnect();
      return;
    }
    state.conn = new BoardConnection({
      onText: (t) => appendConsole(state.filter.push(t)),
      onState: (s, message) => {
        if (message) appendNote(`\n${message}\n`);
        renderConnection();
      },
    });
    await state.conn.connect(profileOf().usb || []);
    note("connected");
  } catch (err) {
    // NotFoundError means the user closed the picker without choosing.
    if (err && err.name !== "NotFoundError") appendNote(`\nCould not connect: ${err.message}\n`);
    renderConnection();
  }
}

async function withBoard(action) {
  const conn = activeConn();
  if (!conn || !conn.connected) {
    appendNote("\nConnect a board first.\n");
    return;
  }
  state.busy = true;
  renderConnection();
  try {
    await action(conn);
  } catch (err) {
    appendNote(`\n${err.message}\n`);
  } finally {
    state.busy = false;
    renderConnection();
  }
}

function runnableCode() {
  const { code, errors } = projectCode(state.project);
  if (errors.length) {
    showErrors(errors);
    appendNote("\nFix the problems under the program first.\n");
    return null;
  }
  return code;
}

async function runOnBoard() {
  if (state.runTarget === "sim") {
    runSim();
    return;
  }
  if (state.runTarget === "emu") {
    try {
      const emu = await ensureEmu();
      configureEmu(emu);
      selectTab("board");
    } catch (err) {
      appendNote(`\nThe emulator could not start: ${err.message}\n`);
      return;
    }
  }
  const code = runnableCode();
  if (code === null) return;
  await withBoard(async (conn) => {
    state.filter = new ReplFilter();
    await conn.write(ENTER_RAW);
    await sleep(200);
    state.filter.expectOk();
    await conn.write(rawExec(code));
    if (state.runTarget === "emu") setSimState("Running on the emulated RP2040 (MicroPython)", true);
    note("ran");
  });
}

async function stopBoard() {
  // Stop stays available while a program runs, so it bypasses withBoard's
  // busy flag (Run returns as soon as the program is sent).
  if (state.sim) {
    state.restartSim = false;
    stopSim();
    return;
  }
  const conn = activeConn();
  if (!conn || !conn.connected) return;
  if (state.runTarget === "emu") setSimState("Stopped", false);
  try {
    await conn.write(STOP);
  } catch (err) {
    appendNote(`\n${err.message}\n`);
  }
}

// The emulated RP2040's flash cannot be written, so its main.py lives in the
// page: saving power-cycles the chip (a fresh MicroPython boot) and runs the
// program at start-up, as a real board does after a reset.
async function saveToEmulator(code) {
  state.busy = true;
  renderConnection();
  try {
    if (state.emu) await state.emu.disconnect();
    appendNote("\nSaved as the emulated board's main.py. Power-cycling the chip...\n");
    const emu = await ensureEmu();
    configureEmu(emu);
    selectTab("board");
    state.filter = new ReplFilter();
    await emu.write(ENTER_RAW);
    await sleep(200);
    state.filter.expectOk();
    await emu.write(rawExec(code));
    setSimState("Running main.py on the emulated RP2040", true);
    note("saved");
  } catch (err) {
    appendNote(`\n${err.message}\n`);
  } finally {
    state.busy = false;
    renderConnection();
  }
}

async function saveToBoard() {
  const code = runnableCode();
  if (code === null) return;
  if (state.runTarget === "emu") {
    await saveToEmulator(code);
    return;
  }
  await withBoard(async (conn) => {
    state.filter = new ReplFilter();
    await conn.write(ENTER_RAW);
    await sleep(200);
    state.filter.expectOk();
    await conn.write(rawExec(saveMainScript(code)));
    await sleep(800);
    // Leave the raw REPL and soft-reset, which runs the new main.py.
    await conn.write(`${CTRL.B}${CTRL.D}`);
    note("saved");
  });
}

// ---------------------------------------------------------------------------
// Files
// ---------------------------------------------------------------------------

function download(name, text, type) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = el("a", { href: url, download: name });
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function openFile(input) {
  const file = input.files && input.files[0];
  input.value = "";
  if (!file) return;
  try {
    if (file.size > LIMITS.maxImportBytes) throw new Error("the file is larger than 1 MB");
    openProject(parseProjectFile(await file.text()));
  } catch (err) {
    const msg = `Could not open ${file.name}: ${err.message}`;
    if ($("screen-editor").hidden) alert(msg);
    else showErrors([msg]);
  }
}

// ---------------------------------------------------------------------------
// Wiring
// ---------------------------------------------------------------------------

function openSetup() {
  const prof = state.project ? profileOf() : findProfile(state.board);
  $("setup-board-name").textContent = prof.name;
  $("setup-steps").replaceChildren(...(prof.firmware.steps.length ? prof.firmware.steps : ["Install MicroPython on the board, then click Connect."]).map((t) => el("li", { text: t })));
  const link = $("setup-firmware");
  link.hidden = !prof.firmware.url;
  // A profile from a file or a shared project sets its own link and steps:
  // say so, and show the host plainly, before anyone downloads firmware.
  const note = $("setup-note");
  note.hidden = !prof.custom;
  if (prof.custom) {
    const host = prof.firmware.url ? new URL(prof.firmware.url).host : "";
    note.textContent = `These steps${host ? ` and the link (to ${host})` : ""} come from an imported board profile, not from EmbeddedOS. Check them before you download or flash anything.`;
  }
  if (prof.firmware.url) {
    link.href = prof.firmware.url;
    link.textContent = `MicroPython for the ${prof.name}: ${prof.firmware.url.replace("https://", "")}`;
  }
  $("setup-dialog").showModal();
}

// ---------------------------------------------------------------------------
// Side panel: Blocks / Hardware / AI
// ---------------------------------------------------------------------------

function selectSide(which) {
  for (const k of ["blocks", "hw", "ai"]) {
    $(`stab-${k}`).setAttribute("aria-selected", String(k === which));
    $(`spane-${k}`).hidden = k !== which;
  }
  syncTabStops();
}

function renameRefs(list, kind, from, to) {
  for (const b of list) {
    for (const [k, spec] of Object.entries(BLOCK_TYPES[b.type].params)) if (spec.kind === kind && b.params[k] === from) b.params[k] = to;
    if (b.body) renameRefs(b.body, kind, from, to);
  }
}

function renderHardware() {
  const prof = profileOf();
  const hw = state.project.hardware || (state.project.hardware = []);
  const used = new Map();
  for (const p of hw) for (const [role, pin] of Object.entries(p.pins)) used.set(pin, `${p.id}.${role}`);
  for (const pin of pinPlan(state.project.blocks).keys()) used.set(pin, "a pin block");
  const usable = Object.values(prof.pins).filter((p) => p.caps.length).length;
  $("hw-board").replaceChildren(
    el("strong", { text: prof.name }),
    el("span", { class: "muted small", text: `${prof.chip} · ${usable} usable pins · ${hw.length} part${hw.length === 1 ? "" : "s"}` }),
  );
  $("hw-parts").replaceChildren(
    ...hw.map((part) => {
      const spec = PART_TYPES[part.type];
      const name = el("input", { class: "param var", type: "text", maxlength: "24", "aria-label": `Name of ${spec.label}`, spellcheck: "false" });
      name.value = part.id;
      name.addEventListener("change", () => {
        const next = name.value.trim();
        if (next === part.id) return;
        if (!isPartName(next) || hw.some((p) => p.id === next)) {
          name.setAttribute("aria-invalid", "true");
          showErrors([`Part names are unique lowercase names like led2, without a double underscore`]);
          return;
        }
        renameRefs(state.project.blocks, "part", part.id, next);
        if (state.env[part.id] !== undefined) state.env[next] = state.env[part.id];
        part.id = next;
        changed();
      });
      const pinRows = spec.pins.map(({ role, cap }) => {
        const sel = el("select", { class: "param", "aria-label": `${part.id} ${role} pin` });
        for (const pin of Object.keys(prof.pins).filter((p) => prof.pins[p].caps.includes(cap))) {
          const owner = used.get(pin);
          const mine = part.pins[role] === pin;
          const opt = el("option", { value: pin, text: owner && !mine ? `${pin} (used by ${owner})` : pin });
          if (mine) opt.selected = true;
          sel.append(opt);
        }
        if (!prof.pins[part.pins[role]]?.caps.includes(cap)) {
          const opt = el("option", { value: part.pins[role], text: `${part.pins[role]} (not usable)` });
          opt.selected = true;
          sel.prepend(opt);
        }
        sel.addEventListener("change", () => {
          part.pins[role] = sel.value;
          changed();
        });
        return el("label", { class: "hw-pin" }, el("span", { class: "muted small", text: role }), sel);
      });
      const values = partSettings(part);
      const settingRows = (spec.settings || []).map((s) => {
        const input = el("input", { class: "param", type: "number", min: String(s.min), max: String(s.max), step: "1", inputmode: "numeric", "aria-label": `${part.id} ${s.label} in ${s.unit}` });
        input.value = String(values[s.key]);
        input.addEventListener("change", () => {
          const v = Number(input.value);
          // A value out of range is reported and the field goes back to the
          // value in use, which is valid, so it is not marked invalid.
          if (!Number.isInteger(v) || v < s.min || v > s.max) {
            showErrors([`${part.id}: ${s.label} must be a whole number from ${s.min} to ${s.max} ${s.unit}`]);
            input.value = String(partSettings(part)[s.key]);
            return;
          }
          // Defaults are not stored, so the file stays as it was without settings.
          const next = { ...part.settings, [s.key]: v };
          if (v === s.default) delete next[s.key];
          if (Object.keys(next).length) part.settings = next;
          else delete part.settings;
          changed();
        });
        return el("label", { class: "hw-pin hw-setting" }, el("span", { class: "muted small", text: `${s.label} (${s.unit})` }), input);
      });
      return el(
        "div",
        { class: "hw-part", "data-group": spec.group.toLowerCase() },
        el(
          "div",
          { class: "hw-part-head" },
          name,
          el("button", {
            class: "icon",
            type: "button",
            title: "Remove part",
            "aria-label": `Remove ${part.id}`,
            text: "✕",
            onclick: () => {
              state.project.hardware = hw.filter((p) => p !== part);
              changed();
            },
          }),
        ),
        el("span", { class: "muted small", text: `${spec.label} · ${spec.io === "in" ? "reads" : "sets"} ${spec.unit}` }),
        ...pinRows,
        ...settingRows,
      );
    }),
  );
  if (!hw.length) $("hw-parts").append(el("p", { class: "fine", text: "No parts yet. Add the ones your project uses; they appear in 3D, wired to their pins." }));
  const groups = {};
  for (const [type, spec] of Object.entries(PART_TYPES)) (groups[spec.group] ||= []).push([type, spec]);
  $("hw-library").replaceChildren(
    ...Object.entries(groups).map(([group, items]) =>
      el(
        "div",
        { class: "palette-group" },
        el("h2", { class: "group-heading", text: group }),
        ...items.map(([type, spec]) =>
          el("button", {
            class: "pal-block hw-add",
            type: "button",
            "data-group": group.toLowerCase(),
            text: `+ ${spec.label}`,
            onclick: () => {
              const pins = autoPins(type, prof, hw, [...pinPlan(state.project.blocks).keys()]);
              if (!pins) {
                showErrors([`The ${prof.name} has no free pin that can ${PART_TYPES[type].pins.map((p) => p.cap).join(" and ")} for a ${spec.label}.`]);
                return;
              }
              hw.push({ id: nextPartId(type, hw), type, pins });
              toast(`Added ${spec.label}`);
              changed();
            },
          }),
        ),
      ),
    ),
  );
}

// --- AI models -------------------------------------------------------------------

// The current value of a model input: from the running program, or else from
// the simulated sensor a "read" block stores into that variable.
function inputValue(name) {
  if (state.sim && state.sim.numberOf(name) !== null) return state.sim.numberOf(name);
  const find = (list) => {
    for (const b of list) {
      if (b.type === "read" && b.params.into === name) return b.params.part;
      if (b.body) {
        const r = find(b.body);
        if (r) return r;
      }
    }
    return null;
  };
  const partId = find(state.project.blocks);
  const part = (state.project.hardware || []).find((p) => p.id === partId);
  if (!part) return null;
  return part.type === "button" ? (state.pressed[part.id] ? 1 : 0) : (state.env[part.id] ?? envDefault(part));
}

function renderAi() {
  if (!state.project) return;
  const models = state.project.models || (state.project.models = []);
  $("ai-models").replaceChildren(
    ...models.map((model) => {
      const counts = exampleCounts(model);
      let trained = null;
      try {
        trained = train(model);
      } catch {
        trained = null;
      }
      const values = model.inputs.map(inputValue);
      const ready = values.every((v) => v !== null && Number.isFinite(v));
      const guess = trained && ready ? classify(trained, values) : null;
      return el(
        "div",
        { class: "ai-model" },
        el(
          "div",
          { class: "hw-part-head" },
          el("strong", { text: model.name }),
          el("button", {
            class: "icon",
            type: "button",
            title: "Delete model",
            "aria-label": `Delete ${model.name}`,
            text: "✕",
            onclick: () => {
              if (!confirm(`Delete the model ${model.name} and its examples?`)) return;
              state.project.models = models.filter((m) => m !== model);
              changed();
            },
          }),
        ),
        el("span", { class: "muted small", text: `inputs: ${model.inputs.join(", ")} · now: ${ready ? values.map((v) => Math.round(v * 10) / 10).join(", ") : "run the program or add read blocks"}` }),
        el("div", { class: `ai-guess${guess ? "" : " off"}`, text: guess ? `It thinks: ${guess}` : trained ? "Waiting for readings" : "Teach every label at least once" }),
        ...model.labels.map((label) =>
          el(
            "div",
            { class: "ai-label" },
            el("span", { text: label }),
            el("span", { class: "mono muted small", text: `${counts[label]} example${counts[label] === 1 ? "" : "s"}` }),
            el("button", {
              class: "btn small",
              type: "button",
              ...(ready ? {} : { disabled: "true" }),
              text: "Record",
              title: "Store the current readings as an example of this label",
              onclick: () => {
                if (model.examples.length >= AI_LIMITS.examples) return showErrors([`A model holds up to ${AI_LIMITS.examples} examples.`]);
                model.examples.push({ label, values: model.inputs.map(inputValue) });
                toast(`Recorded “${label}” (${model.inputs.map(inputValue).map((v) => Math.round(v * 10) / 10).join(", ")})`);
                changed();
              },
            }),
          ),
        ),
        el(
          "button",
          {
            class: "btn ghost small",
            type: "button",
            onclick: () => {
              model.examples = [];
              changed();
            },
          },
          "Clear examples",
        ),
      );
    }),
  );
  if (!models.length) $("ai-models").append(el("p", { class: "fine", text: "No models yet. Create one below, record examples from the sensors, then use the AI blocks." }));
}

function addModel(form) {
  const data = new FormData(form);
  const name = String(data.get("name") || "").trim();
  const inputs = String(data.get("inputs") || "").split(",").map((s) => s.trim()).filter(Boolean);
  const labels = String(data.get("labels") || "").split(",").map((s) => s.trim()).filter(Boolean);
  try {
    const models = state.project.models || [];
    const [model] = sanitizeModels([{ name, inputs, labels, examples: [] }]);
    if (models.some((m) => m.name === name)) throw new Error(`there is already a model called ${name}`);
    sanitizeModels([...models, model]);
    state.project.models = [...models, model];
    form.reset();
    changed();
    toast(`Model ${name} created: record examples for each label`);
  } catch (err) {
    showErrors([err.message]);
  }
}

// ---------------------------------------------------------------------------
// Export: project, MicroPython, C/EoS project, hardware CAD files
// ---------------------------------------------------------------------------

function downloadBytes(name, bytes, type) {
  const url = URL.createObjectURL(new Blob([bytes], { type }));
  const a = el("a", { href: url, download: name });
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function exportAs(what) {
  const p = state.project;
  const prof = profileOf();
  const stem = safeFileName(p.name, "").replace(/\.$/, "") || "project";
  if (what === "project") {
    download(safeFileName(p.name, ".EoStudio"), `${JSON.stringify(toEoStudio(p), null, 2)}\n`, "application/json");
    note("exported");
  } else if (what === "python") {
    download("main.py", projectCode(p).code, "text/x-python");
  } else if (what === "eos") {
    if (p.mode === "code") return showErrors(["The C/EoS export works from blocks; switch back to Blocks to use it."]);
    const targets = cTargetsFor(prof);
    const target = targets[0];
    const r = generateEosC(p.blocks, p.board, { hardware: p.hardware || [], models: p.models || [], profile: p.profile, target, name: p.name });
    if (r.errors.length) return showErrors(r.errors.map((e) => `C/EoS: ${e}`));
    const files = Object.fromEntries(Object.entries(r.files).map(([k, v]) => [`${r.name}/${k}`, v]));
    downloadBytes(`${r.name}-eos-${target}.zip`, makeZip(files), "application/zip");
    toast(`EoS C project for ${C_TARGETS[target].label}`);
    note("exported");
  } else if (what === "cad") {
    const files = {
      [`${stem}-hardware/bom.csv`]: bomCsv(p, prof),
      [`${stem}-hardware/wiring.svg`]: wiringSvg(p, prof),
      [`${stem}-hardware/${stem}.net`]: kicadNetlist(p, prof),
      [`${stem}-hardware/README.txt`]: `Hardware files for "${p.name}" on the ${prof.name}, from the EoStudio Web Launchpad.\n\nbom.csv     parts, pins, power and wiring notes\nwiring.svg  wiring diagram\n${stem}.net  KiCad netlist (version E): import it into a KiCad schematic or PCB and assign footprints\n`,
    };
    downloadBytes(`${stem}-hardware.zip`, makeZip(files), "application/zip");
    toast("Hardware files: BOM, wiring diagram, KiCad netlist");
  } else if (what === "link") {
    shareLink();
  }
}

// ---------------------------------------------------------------------------
// Share links: the project travels in the URL fragment (see share.js)
// ---------------------------------------------------------------------------

async function shareLink() {
  let url;
  try {
    url = shareUrl(location.href, await encodeShare(state.project));
  } catch (err) {
    return showErrors([`Share link: ${err instanceof ShareError ? err.message : "could not be made"}.`]);
  }
  try {
    await navigator.clipboard.writeText(url);
    // No note("exported") here: a mission's export reward toast would hide
    // this confirmation, and a link is not a file the user keeps.
    toast("Link copied. Anyone who opens it gets a copy of this project.");
  } catch {
    // No clipboard permission: show the link to copy by hand.
    const input = $("share-link");
    input.value = url;
    $("share-copy-msg").textContent = "";
    $("share-dialog").showModal();
    input.focus();
    input.select();
  }
}

// Whether the open project is in storage exactly as it is now.
function currentProjectSaved() {
  if (!state.projectId) return false;
  const e = listProjects(storage).find((x) => x.id === state.projectId);
  return Boolean(e) && JSON.stringify(toEoStudio(e.project)) === snapshot();
}

// Opens the project in the page's #project=... fragment, if there is one.
// The fragment is then cleared, so a reload or a later link does not open
// the same copy twice; the project is saved here only once it is changed.
async function openFromHash() {
  const payload = payloadFromHash(location.hash);
  if (payload === null) return;
  history.replaceState(null, "", location.pathname + location.search);
  try {
    const project = await decodeShare(payload);
    // A link must never replace the open project silently: the user may
    // have unsaved work, and another page that opened this window can
    // change its fragment without a reload.
    if (!$("screen-editor").hidden && state.project) {
      const here = `"${state.project.name}"`;
      const keep = currentProjectSaved() ? `${here} stays in Your projects.` : `${here} is not saved in this browser and will be lost: export it first if you need it.`;
      if (!confirm(`A link wants to open the shared project "${project.name}" in place of ${here}. ${keep}\n\nOpen the shared project?`)) return;
    }
    openProject(project);
    toast("Opened a shared project. Check its code before you run it on a board.");
  } catch (err) {
    const msg = `Could not open the shared project: ${err instanceof ShareError ? err.message : "the link is damaged"}.`;
    if ($("screen-editor").hidden) alert(msg);
    else showErrors([msg]);
  }
}

// ---------------------------------------------------------------------------
// Hardware CAD viewer (KiCad boards)
// ---------------------------------------------------------------------------

async function renderCadList() {
  const box = $("cad-list");
  let boards = [];
  try {
    const r = await fetch("cad-index.json");
    if (r.ok) boards = (await r.json()).boards || [];
  } catch {
    boards = [];
  }
  box.replaceChildren(
    ...boards.slice(0, 60).map((b) =>
      el(
        "button",
        { class: "card cad-card", type: "button", onclick: () => openSiteBoard(b) },
        el("strong", { text: String(b.name) }),
        el("span", { class: "muted small", text: String(b.licence || "") }),
      ),
    ),
  );
  $("cad-site").hidden = boards.length === 0;
}

async function openSiteBoard(b, view = "pcb") {
  try {
    const safe = (u) => typeof u === "string" && /^\/[A-Za-z0-9/_.-]+$/.test(u) && !u.includes("..");
    const url = view === "sch" ? b.sch : b.pcb;
    if (!safe(url) || !safe(b.licenceUrl)) throw new Error("bad board entry");
    const [text, lic] = await Promise.all([fetch(url).then((r) => r.text()), fetch(b.licenceUrl).then((r) => (r.ok ? r.text() : ""))]);
    openCad(view === "sch" ? readKicadSch(text) : readKicadPcb(text), { name: b.name, licence: lic, own: false });
    // PCB / schematic switch for a published board.
    const sw = $("cad-switch");
    sw.hidden = !safe(b.sch);
    $("cad-show-pcb").setAttribute("aria-pressed", String(view === "pcb"));
    $("cad-show-sch").setAttribute("aria-pressed", String(view === "sch"));
    $("cad-show-pcb").onclick = () => view !== "pcb" && openSiteBoard(b, "pcb");
    $("cad-show-sch").onclick = () => view !== "sch" && openSiteBoard(b, "sch");
  } catch (err) {
    alert(`Could not open ${b.name}: ${err.message}`);
  }
}

async function openPcbFile(input) {
  const file = input.files && input.files[0];
  input.value = "";
  if (!file) return;
  try {
    if (file.size > 40 * 1024 * 1024) throw new Error("the file is larger than 40 MB");
    const text = await file.text();
    const sch = /\.kicad_sch$/i.test(file.name);
    openCad(sch ? readKicadSch(text) : readKicadPcb(text), { name: file.name.replace(/\.kicad_(pcb|sch)$/i, ""), licence: "", own: true });
    $("cad-switch").hidden = true;
  } catch (err) {
    alert(`Could not open ${file.name}: ${err.message}`);
  }
}

function openCad(model, { name, licence, own }) {
  // Your own file: everything allowed. A published board: only what its
  // licence allows (All Rights Reserved boards are view-only).
  const allowed = own || licenceAllowsRemix(licence);
  showScreen("cad");
  window.scrollTo(0, 0);
  $("cad-title").textContent = model.title || name;
  const lic = $("cad-licence");
  lic.textContent = own ? "Your file" : allowed ? `Open licence: ${licence.split("\n")[0].trim()}` : "View only: All Rights Reserved";
  lic.classList.toggle("locked", !allowed);
  const s = model.stats;
  $("cad-stats").textContent =
    model.kind === "sch"
      ? `Schematic · ${s.symbols} symbols · ${s.wires} wires · ${s.labels} labels`
      : `${model.bounds.w.toFixed(1)} × ${model.bounds.h.toFixed(1)} mm · ${s.footprints} parts · ${s.pads} pads · ${s.tracks} tracks · ${s.vias} vias`;
  state.cad = createCadView($("cad-view"), model);
  $("cad-layers").replaceChildren(
    ...state.cad.layers.map((l) => {
      const id = `layer-${l.replace(/[^A-Za-z0-9]/g, "_")}`;
      const box = el("input", { id, type: "checkbox" });
      box.checked = state.cad.isVisible(l);
      box.addEventListener("change", () => state.cad.setLayer(l, box.checked));
      const sw = el("span", { class: "swatch" });
      sw.style.background = LAYER_COLORS[l] || "#666";
      return el("label", { class: "layer", for: id }, box, sw, el("span", { text: l }));
    }),
  );
  $("cad-licence-text").textContent = own ? "" : licence.split("\n").slice(0, 12).join("\n");
  $("cad-licence-box").hidden = own || !licence;
  const exp = $("cad-export");
  exp.hidden = !allowed;
  exp.onclick = () => download(`${safeFileName(name, "")}.svg`.replace(/\.\.svg$/, ".svg"), state.cad.svgText(), "image/svg+xml");
}

// --- Python editor: line numbers and highlighting under a transparent textarea ---

function renderCodeEditor() {
  const text = $("code-edit").value;
  renderHighlighted($("code-hl"), `${text}\n`);
  const lines = text.split("\n").length;
  $("code-gutter").textContent = Array.from({ length: lines }, (_, i) => i + 1).join("\n");
  syncCodeScroll();
}

function syncCodeScroll() {
  const ta = $("code-edit");
  $("code-hl").scrollTop = ta.scrollTop;
  $("code-hl").scrollLeft = ta.scrollLeft;
  $("code-gutter").scrollTop = ta.scrollTop;
}

// --- Palette search -------------------------------------------------------------------

function filterPalette(query) {
  const q = query.trim().toLowerCase();
  for (const group of document.querySelectorAll("#palette-groups .palette-group")) {
    let shown = 0;
    for (const b of group.querySelectorAll(".pal-block")) {
      const hit = !q || b.textContent.toLowerCase().includes(q) || (b.dataset.group || "").includes(q);
      b.hidden = !hit;
      if (hit) shown += 1;
    }
    group.hidden = shown === 0;
  }
}

// --- Keyboard shortcuts -----------------------------------------------------------------

function onKey(e) {
  const mod = e.metaKey || e.ctrlKey;
  const inField = /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName);
  const editorOpen = !$("screen-editor").hidden && !document.querySelector("dialog[open]");
  if (!editorOpen) return;
  if (mod && e.key === "Enter") {
    e.preventDefault();
    runOnBoard();
  } else if (e.key === "Escape" && !inField) {
    stopBoard();
  } else if (mod && !inField && e.key.toLowerCase() === "z") {
    e.preventDefault();
    if (e.shiftKey) redo();
    else undo();
  } else if (mod && !inField && e.key.toLowerCase() === "y") {
    e.preventDefault();
    redo();
  } else if (!inField && e.key === "?") {
    $("shortcuts").showModal();
  }
}

function init() {
  $("browser-warning").hidden = BoardConnection.supported();
  loadProgress();
  loadProfiles();
  renderPalette();
  renderLaunch();
  startHero();

  $("blank-project").onclick = () => openProject(newProject({ name: "My project", board: state.board }));
  $("open-file-launch").onchange = (e) => openFile(e.target);
  $("open-file").onchange = (e) => openFile(e.target);
  $("back").onclick = () => {
    state.restartSim = false;
    stopSim();
    showScreen("launch");
    renderLaunch();
  };
  for (const k of ["blocks", "hw", "ai"]) $(`stab-${k}`).onclick = () => selectSide(k);
  $("ai-new").addEventListener("submit", (e) => {
    e.preventDefault();
    addModel(e.target);
  });
  $("import-profile").onchange = (e) => importProfile(e.target);
  // Keep the AI panel's live readings fresh while the virtual board runs.
  setInterval(() => {
    if (state.sim && !$("spane-ai").hidden) renderAi();
  }, 500);
  $("tab-board").onclick = () => selectTab("board");
  $("tab-python").onclick = () => selectTab("python");
  $("tab-plot").onclick = () => selectTab("plot");
  // A change of screen (another monitor's pixel ratio) fires resize.
  window.addEventListener("resize", schedulePlot);
  // Tabs: arrow keys, Home and End move between tabs (ARIA tabs pattern).
  for (const list of document.querySelectorAll('[role="tablist"]')) {
    list.addEventListener("keydown", (e) => {
      const tabs = [...list.querySelectorAll('[role="tab"]')];
      const at = tabs.indexOf(document.activeElement);
      if (at === -1) return;
      const to = { ArrowRight: at + 1, ArrowLeft: at - 1, Home: 0, End: tabs.length - 1 }[e.key];
      if (to === undefined) return;
      e.preventDefault();
      const tab = tabs[(to + tabs.length) % tabs.length];
      tab.focus();
      tab.click();
    });
  }
  syncTabStops();
  if (typeof ResizeObserver === "function") new ResizeObserver(() => schedulePlot()).observe($("plot-canvas").parentElement);
  $("project-name").addEventListener("change", (e) => {
    state.project.name = cleanName(e.target.value);
    changed();
  });
  $("mode-blocks").onclick = () => {
    if (state.project.mode === "blocks") return;
    if (!confirm("Go back to blocks? Your Python edits will be discarded.")) return;
    state.project.mode = "blocks";
    state.project.code = "";
    changed();
  };
  $("mode-code").onclick = () => {
    if (state.project.mode === "code") return;
    state.project.code = projectCode(state.project).code;
    state.project.mode = "code";
    changed();
  };
  $("code-edit").addEventListener("input", (e) => {
    // One undo step per pause in typing, not per key.
    if (!typingTimer) {
      state.history.record(state.committed);
      renderHistory();
    }
    clearTimeout(typingTimer);
    typingTimer = setTimeout(() => {
      typingTimer = 0;
      state.committed = snapshot();
      renderHistory();
    }, 800);
    state.project.code = e.target.value.slice(0, LIMITS.maxCodeLength);
    state.project.modified = new Date().toISOString();
    storeProject();
    renderCodeEditor();
    renderHighlighted($("code-preview"), state.project.code);
  });
  $("code-edit").addEventListener("scroll", syncCodeScroll);
  $("undo").onclick = undo;
  $("redo").onclick = redo;
  $("palette-search").addEventListener("input", (e) => filterPalette(e.target.value));
  $("shortcuts-open").onclick = () => $("shortcuts").showModal();
  document.addEventListener("keydown", onKey);
  $("setup-board").onclick = openSetup;
  $("connect").onclick = toggleConnection;
  $("run").onclick = runOnBoard;
  $("stop").onclick = stopBoard;
  $("save-board").onclick = saveToBoard;
  $("clear-console").onclick = () => {
    clearPlot();
    $("console").textContent = "";
  };
  $("export-menu").addEventListener("change", (e) => {
    const what = e.target.value;
    e.target.value = "";
    exportAs(what);
  });
  $("run-target").addEventListener("change", (e) => setRunTarget(e.target.value));
  $("open-pcb").onchange = (e) => openPcbFile(e.target);
  $("cad-back").onclick = () => {
    showScreen("launch");
    renderLaunch();
  };
  $("cad-zoom-in").onclick = () => state.cad?.zoom(1 / 1.4);
  $("cad-zoom-out").onclick = () => state.cad?.zoom(1.4);
  $("cad-reset").onclick = () => state.cad?.reset();
  renderCadList();
  openFromHash();
  window.addEventListener("hashchange", openFromHash);
  // Share links need deflate-raw compression; older browsers do not offer it.
  if (!shareSupported()) $("export-menu").querySelector('option[value="link"]').remove();
  $("share-copy").onclick = async () => {
    try {
      await navigator.clipboard.writeText($("share-link").value);
      $("share-dialog").close();
      toast("Link copied. Anyone who opens it gets a copy of this project.");
    } catch {
      // Inside the dialog: a toast would sit under the modal's backdrop.
      $("share-link").select();
      $("share-copy-msg").textContent = "This browser would not copy it: press Ctrl/⌘ + C, or long-press the link.";
    }
  };
  // The chip emulator needs the RP2040 boot ROM file; offer it only if present.
  fetch(new URL("../vendor/rp2040-bootrom.js", import.meta.url), { method: "HEAD" })
    .then((r) => {
      state.emuAvailable = r.ok;
      if (state.project) renderTargets();
    })
    .catch(() => {});
}

init();
