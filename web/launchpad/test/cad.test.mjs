// Run with: node --test web/launchpad/test/cad.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

import { licenceAllowsRemix, parseSexpr, readKicadPcb, readKicadSch, wireConnectivity } from "../js/kicad.js";
import { bomCsv, kicadNetlist, wiringSvg } from "../js/cad.js";
import { BOARD_PROFILES } from "../js/hw.js";

const SAMPLE = `(kicad_pcb (version 20240108) (generator "pcbnew")
  (title_block (title "Sample \\"board\\""))
  (gr_rect (start 0 0) (end 20 10) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts"))
  (footprint "R_0603" (layer "F.Cu") (at 10 5 90)
    (property "Reference" "R1" (at 0 -1 0) (layer "F.SilkS"))
    (property "Value" "330R" (at 0 1 0) (layer "F.Fab"))
    (fp_line (start -1 0) (end 1 0) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
    (pad "1" smd roundrect (at -0.8 0) (size 0.8 0.9) (layers "F.Cu" "F.Mask"))
    (pad "2" smd roundrect (at 0.8 0) (size 0.8 0.9) (layers "F.Cu" "F.Mask")))
  (segment (start 1 1) (end 9 1) (width 0.25) (layer "F.Cu") (net 1))
  (arc (start 0 5) (mid 5 0) (end 10 5) (width 0.2) (layer "B.Cu") (net 1))
  (via (at 9 1) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") (net 1))
  (zone (net 0) (layer "B.Cu") (filled_polygon (layer "B.Cu") (pts (xy 0 0) (xy 20 0) (xy 20 10) (xy 0 10)))))`;

test("parseSexpr reads lists, atoms, quoted strings and escapes", () => {
  assert.deepEqual(parseSexpr('(a 1 "b c" (d "e\\"f"))'), ["a", "1", { s: "b c" }, ["d", { s: 'e"f' }]]);
  assert.throws(() => parseSexpr("(a (b)"), /unbalanced/);
  assert.throws(() => parseSexpr('(a "b'), /unterminated/);
});

test("readKicadPcb places footprint pads in board coordinates and counts items", () => {
  const m = readKicadPcb(SAMPLE);
  assert.equal(m.title, 'Sample "board"');
  assert.deepEqual(m.stats, { footprints: 1, pads: 2, tracks: 2, vias: 1, zones: 1 });
  assert.deepEqual(m.bounds, { x: 0, y: 0, w: 20, h: 10 });
  assert.deepEqual(m.footprints[0], { ref: "R1", value: "330R", x: 10, y: 5, layer: "F.Cu" });
  const pads = m.items.filter((i) => i.kind === "pad");
  // A 90 degree footprint turns pad 1 (at -0.8, 0) to (10, 5.8) in KiCad's y-down frame.
  assert.ok(Math.abs(pads[0].x - 10) < 1e-9 && Math.abs(pads[0].y - 5.8) < 1e-9, JSON.stringify(pads[0]));
  const arc = m.items.find((i) => i.kind === "track" && i.layer === "B.Cu");
  assert.ok(arc.points.length > 8);
  assert.ok(arc.points.every(([x, y]) => Math.abs(Math.hypot(x - 5, y - 5) - 5) < 1e-6), "arc points lie on the circle");
  assert.throws(() => readKicadPcb("(kicad_sch)"), /not a KiCad PCB/);
});

test("licences: All Rights Reserved boards are view-only; open licences allow remix", () => {
  assert.equal(licenceAllowsRemix("All Rights Reserved Board Licence\n..."), false);
  assert.equal(licenceAllowsRemix("CERN-OHL-S-2.0\n"), true);
  assert.equal(licenceAllowsRemix("MIT License"), true);
  assert.equal(licenceAllowsRemix(""), false);
  assert.equal(licenceAllowsRemix("Some custom terms"), false);
});

const WWW = fileURLToPath(new URL("../../../../wt-www-eostudio-lab/client/public", import.meta.url));
test("every board the website serves parses, with a real outline", { skip: !existsSync(join(WWW, "cad")) && "website checkout not present" }, () => {
  const dirs = readdirSync(join(WWW, "cad"));
  assert.ok(dirs.length >= 10);
  for (const d of dirs) {
    const f = readdirSync(join(WWW, "cad", d)).find((x) => x.endsWith(".kicad_pcb"));
    if (!f) continue;
    const m = readKicadPcb(readFileSync(join(WWW, "cad", d, f), "utf8"));
    assert.ok(m.stats.footprints > 10 && m.stats.pads > 50, d);
    assert.ok(m.bounds.w > 15 && m.bounds.h > 15, `${d} outline ${JSON.stringify(m.bounds)}`);
    const licence = readFileSync(join(WWW, "board-licences", `${d}.txt`), "utf8");
    assert.equal(licenceAllowsRemix(licence), false, `${d} is All Rights Reserved`);
  }
});

const design = {
  name: "Night =light",
  hardware: [
    { id: "light1", type: "light", pins: { pin: "GP26" } },
    { id: "lamp1", type: "led", pins: { pin: "GP15" } },
    { id: "screen1", type: "oled", pins: { sda: "GP4", scl: "GP5" } },
    { id: "imu1", type: "imu", pins: { sda: "GP4", scl: "GP5" } },
  ],
};

test("BOM lists the board and every part with wiring notes, safe for spreadsheets", () => {
  const csv = bomCsv(design, BOARD_PROFILES.pico);
  assert.ok(csv.startsWith("\uFEFF\"Reference\","), "UTF-8 mark first, for Excel");
  const lines = csv.trim().split("\r\n");
  assert.equal(lines.length, 6);
  assert.match(lines[2], /^"light1","Light sensor","pin=GP26","3V3","LDR \+ 10 k divider/);
  assert.match(lines[3], /series resistor/);
  // A cell starting with = + - @ is prefixed so spreadsheets do not run it.
  const evil = bomCsv({ hardware: [{ id: "x", type: "led", pins: { pin: "GP1" } }] }, { ...BOARD_PROFILES.pico, name: "=HYPERLINK(1)" });
  assert.match(evil, /"'=HYPERLINK\(1\) \(RP2040\)"/);
});

test("KiCad netlist: balanced, one net per pin plus power and ground", () => {
  const net = kicadNetlist(design, BOARD_PROFILES.pico, "2026-12-17T00:00:00Z");
  assert.doesNotThrow(() => parseSexpr(net));
  const root = parseSexpr(net);
  assert.equal(root[0], "export");
  const nets = root.find((x) => x[0] === "nets").slice(1);
  const byName = Object.fromEntries(nets.map((n) => [n[2][1].s, n.slice(3).map((node) => `${node[1][1].s}.${node[2][1].s}`)]));
  assert.deepEqual(byName.GP15, ["U1.GP15", "lamp1.pin"]);
  assert.deepEqual(byName.GP4, ["U1.GP4", "screen1.sda", "imu1.sda"], "the I2C bus is one net");
  assert.ok(byName.GND.includes("U1.GND") && byName.GND.length === 5);
  assert.deepEqual(byName["3V3"], ["U1.3V3", "light1.VCC_3V3", "screen1.VCC_3V3", "imu1.VCC_3V3"]);
});

test("wiring SVG is self-contained and escapes text", () => {
  const svg = wiringSvg({ ...design, name: "<script>x</script>" }, BOARD_PROFILES.pico);
  assert.match(svg, /^<svg xmlns="http:\/\/www\.w3\.org\/2000\/svg"/);
  assert.doesNotMatch(svg, /<script/);
  assert.match(svg, /&lt;script&gt;/);
  assert.equal((svg.match(/<path /g) || []).length, 6, "one wire per part pin");
});

const SCH = `(kicad_sch (version 20250114)
  (lib_symbols
    (symbol "Device:R" (symbol "R_0_1" (rectangle (start -1 2.54) (end 1 -2.54) (stroke (width 0.25)) (fill (type none))))
      (symbol "R_1_1" (pin passive line (at 0 3.81 270) (length 1.27)) (pin passive line (at 0 -3.81 90) (length 1.27)))))
  (symbol (lib_id "Device:R") (at 100 50 90) (unit 1)
    (property "Reference" "R1" (at 100 46 0))
    (property "Value" "330" (at 100 54 0)))
  (wire (pts (xy 96.19 50) (xy 90 50)))
  (wire (pts (xy 103.81 50) (xy 110 50)))
  (label "LED" (at 110 50 0))
  (no_connect (at 90 50)))`;

test("readKicadSch places symbol pins where the wires meet them", () => {
  const m = readKicadSch(SCH);
  assert.deepEqual(m.stats, { symbols: 1, wires: 2, junctions: 0, labels: 1 });
  // Rotated 90 degrees, the pins at (0, +-3.81) land at x = 100 -+ 3.81 on the sheet.
  const ends = m.pinEnds.map(([x, y]) => [Math.round(x * 100) / 100, Math.round(y * 100) / 100]).sort((a, b) => a[0] - b[0]);
  assert.deepEqual(ends, [[96.19, 50], [103.81, 50]]);
  assert.equal(wireConnectivity(m), 1);
  assert.ok(m.items.some((i) => i.kind === "text" && i.text === "R1"));
  assert.throws(() => readKicadSch("(kicad_pcb)"), /not a KiCad schematic/);
});

test("every schematic the website serves: every wire end lands on a pin, label or wire", { skip: !existsSync(join(WWW, "cad")) && "website checkout not present" }, () => {
  for (const d of readdirSync(join(WWW, "cad"))) {
    const f = readdirSync(join(WWW, "cad", d)).find((x) => x.endsWith(".kicad_sch"));
    if (!f) continue;
    const m = readKicadSch(readFileSync(join(WWW, "cad", d, f), "utf8"));
    assert.ok(m.stats.symbols > 20, d);
    assert.equal(wireConnectivity(m), 1, d);
  }
});
