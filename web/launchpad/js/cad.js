// Hardware CAD outputs for a design (board + parts + wiring): a bill of
// materials (CSV), a wiring diagram (SVG) and a KiCad netlist (S-expression,
// version "E") to start a schematic or PCB from. Pure logic.

import { PART_TYPES, partSettings } from "./hw.js";

// What each part needs besides its signal pins, for the BOM and the nets.
const NEEDS = {
  led: { power: null, note: "add a 220-330 ohm series resistor" },
  relay: { power: "5V", note: "use a relay module with a driver transistor and flyback diode" },
  buzzer: { power: null, note: "passive piezo buzzer; a small one may be driven directly" },
  servo: { power: "5V", note: "power the servo from 5 V, not the 3.3 V rail; share ground" },
  motor: { power: "5V", note: "needs a motor driver (e.g. DRV8833/L298N); never drive a motor from a pin" },
  button: { power: null, note: "wire between the pin and GND (internal pull-up is used)" },
  pir: { power: "5V", note: "PIR modules run from 5 V and output 3.3 V" },
  potentiometer: { power: "3V3", note: "10 k; ends to 3V3 and GND, wiper to the pin" },
  light: { power: "3V3", note: "LDR + 10 k divider between 3V3 and GND, midpoint to the pin" },
  temperature: { power: "3V3", note: "TMP36: Vs to 3V3, GND to GND, Vout to the pin" },
  distance: { power: "5V", note: "HC-SR04 echo is 5 V: add a divider (e.g. 1 k / 2 k) to the echo pin" },
  oled: { power: "3V3", note: "I2C address 0x3C; module has its own pull-ups" },
  imu: { power: "3V3", note: "I2C address 0x68 (AD0 low)" },
  neopixel: { power: "5V", note: "330 ohm in series on data, 1000 uF across 5 V; 3.3 V data usually works" },
  digital_in: { power: null, note: "3.3 V logic only" },
  analog_in: { power: "3V3", note: "0-3.3 V on the pin" },
  digital_out: { power: null, note: "3.3 V logic, a few mA" },
  pwm_out: { power: null, note: "3.3 V PWM, 1 kHz" },
};

const csvCell = (v) => {
  const s = String(v);
  // Quote everything, double quotes inside, and neutralise spreadsheet formulas.
  return `"${(/^[=+\-@\t\r]/.test(s) ? `'${s}` : s).replace(/"/g, '""')}"`;
};

function powerPin(profile, rail) {
  const names = rail === "5V" ? ["5V", "VBUS", "VIN"] : ["3V3", "3.3V", "VCC"];
  return names.find((n) => profile.pins[n]) ?? null;
}

export function bomCsv(project, profile) {
  const rows = [["Reference", "Part", "Pins", "Power", "Notes"]];
  rows.push(["U1", `${profile.name} (${profile.chip})`, "", "USB", "MicroPython board"]);
  for (const p of project.hardware || []) {
    const n = NEEDS[p.type] || {};
    // Changed settings (a servo's pulse range) go in the notes with every
    // value of that part, defaults included, so whoever builds it can check
    // the part matches. Keys and numbers only: the file stays plain ASCII.
    const set = p.settings ? [Object.entries(partSettings(p)).map(([k, v]) => `${k}=${v}`).join(" ")] : [];
    rows.push([p.id, PART_TYPES[p.type].label, Object.entries(p.pins).map(([r, v]) => `${r}=${v}`).join(" "), n.power ?? "", [n.note, ...set].filter(Boolean).join("; ")]);
  }
  // The UTF-8 byte order mark makes Excel read names such as "128×64" and
  // "I²C" as UTF-8 instead of the system code page.
  return `\uFEFF${rows.map((r) => r.map(csvCell).join(",")).join("\r\n")}\r\n`;
}

const kq = (s) => `"${String(s).replace(/\\/g, "\\\\").replace(/"/g, '\\"')}"`;

export function kicadNetlist(project, profile, date = new Date().toISOString()) {
  const hw = project.hardware || [];
  const nets = new Map(); // name -> [[ref, pin]]
  const add = (net, ref, pin) => {
    if (!nets.has(net)) nets.set(net, []);
    nets.get(net).push([ref, pin]);
  };
  for (const p of hw) for (const [role, pin] of Object.entries(p.pins)) add(pin, p.id, role);
  for (const [net, nodes] of nets) nodes.unshift(["U1", net]);
  const gnd = profile.pins.GND ? "GND" : null;
  for (const p of hw) {
    if (gnd) add("GND", p.id, "GND");
    const rail = NEEDS[p.type]?.power;
    const pin = rail && powerPin(profile, rail);
    if (pin) add(pin, p.id, rail === "5V" ? "VCC_5V" : "VCC_3V3");
  }
  if (gnd && nets.has("GND")) nets.get("GND").unshift(["U1", "GND"]);
  for (const rail of ["3V3", "3.3V", "VCC", "5V", "VBUS", "VIN"]) if (nets.has(rail) && !nets.get(rail).some(([r]) => r === "U1")) nets.get(rail).unshift(["U1", rail]);
  const comps = [`    (comp (ref "U1") (value ${kq(profile.name)}) (footprint "") (fields (field (name "Chip") ${kq(profile.chip)})))`];
  for (const p of hw) comps.push(`    (comp (ref ${kq(p.id)}) (value ${kq(PART_TYPES[p.type].label)}) (footprint "") (fields (field (name "Notes") ${kq(NEEDS[p.type]?.note ?? "")})))`);
  let code = 0;
  const netLines = [...nets].map(([name, nodes]) => {
    code += 1;
    return `    (net (code "${code}") (name ${kq(name)})\n${nodes.map(([r, pin]) => `      (node (ref ${kq(r)}) (pin ${kq(pin)}))`).join("\n")})`;
  });
  return [
    `(export (version "E")`,
    `  (design (source ${kq(project.name || "launchpad")}) (date ${kq(date)}) (tool "EoStudio Web Launchpad"))`,
    "  (components",
    ...comps,
    "  )",
    "  (nets",
    ...netLines,
    "  )",
    ")",
    "",
  ].join("\n");
}

const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

// A wiring diagram: the board's pin rows in the middle, each part on the side
// of its first pin, a coloured wire per connection.
export function wiringSvg(project, profile) {
  const hw = project.hardware || [];
  const left = profile.layout.left;
  const right = profile.layout.right;
  const rowH = 22;
  const rows = Math.max(left.length, right.length);
  const boardW = 220;
  const W = 900;
  const H = Math.max(rows * rowH + 120, hw.length * 70 + 120);
  const bx = (W - boardW) / 2;
  const by = 60;
  const used = new Map();
  for (const p of hw) for (const [role, pin] of Object.entries(p.pins)) used.set(pin, [...(used.get(pin) || []), `${p.id}.${role}`]);
  const pinY = (i) => by + 30 + i * rowH;
  // Several pads can have one name (GND), so the pads are a list.
  const pads = [...left.map((pin, i) => [pin, [bx, pinY(i), -1]]), ...right.map((pin, i) => [pin, [bx + boardW, pinY(i), 1]])];
  const pinPos = new Map(pads);
  const colors = ["#f97316", "#22d3ee", "#34d399", "#a78bfa", "#f43f5e", "#facc15"];
  const out = [];
  out.push(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" font-family="monospace" font-size="12">`);
  out.push(`<rect width="${W}" height="${H}" fill="#0b0b0d"/>`);
  out.push(`<text x="${W / 2}" y="30" fill="#f5f5f7" font-size="16" text-anchor="middle">${esc(project.name || "Design")} - ${esc(profile.name)}</text>`);
  out.push(`<rect x="${bx}" y="${by}" width="${boardW}" height="${rows * rowH + 30}" rx="10" fill="#141417" stroke="#3a3a40"/>`);
  out.push(`<text x="${W / 2}" y="${by + 18}" fill="#a1a1a6" text-anchor="middle">${esc(profile.chip)}</text>`);
  for (const [pin, [x, y, side]] of pads) {
    const on = used.has(pin);
    out.push(`<circle cx="${x}" cy="${y}" r="5" fill="${on ? "#f97316" : "#2e2e33"}"/>`);
    out.push(`<text x="${x - side * 10}" y="${y + 4}" fill="${on ? "#f5f5f7" : "#6b6b70"}" text-anchor="${side < 0 ? "start" : "end"}">${esc(pin)}</text>`);
  }
  const placed = { "-1": 0, 1: 0 };
  hw.forEach((p, n) => {
    const pins = Object.entries(p.pins);
    const side = pinPos.get(pins[0][1])?.[2] ?? 1;
    const k = placed[side]++;
    const pw = 190;
    const px = side < 0 ? 30 : W - 30 - pw;
    const py = by + k * 70;
    const color = colors[n % colors.length];
    out.push(`<rect x="${px}" y="${py}" width="${pw}" height="56" rx="8" fill="#141417" stroke="${color}"/>`);
    out.push(`<text x="${px + 10}" y="${py + 20}" fill="#f5f5f7">${esc(p.id)}</text>`);
    out.push(`<text x="${px + 10}" y="${py + 38}" fill="#a1a1a6" font-size="10">${esc(PART_TYPES[p.type].label.slice(0, 30))}</text>`);
    pins.forEach(([role, pin], j) => {
      const to = pinPos.get(pin);
      if (!to) return;
      const sx = side < 0 ? px + pw : px;
      const sy = py + 14 + j * 14;
      const mx = (sx + to[0]) / 2;
      out.push(`<path d="M${sx} ${sy} C${mx} ${sy} ${mx} ${to[1]} ${to[0]} ${to[1]}" fill="none" stroke="${color}" stroke-width="2"/>`);
      out.push(`<text x="${sx + (side < 0 ? 4 : -4)}" y="${sy - 2}" fill="${color}" font-size="10" text-anchor="${side < 0 ? "start" : "end"}">${esc(role)}</text>`);
    });
  });
  out.push(`<text x="${W / 2}" y="${H - 16}" fill="#6b6b70" font-size="10" text-anchor="middle">Generated by the EoStudio Web Launchpad. Power and ground wiring: see bom.csv notes.</text>`);
  out.push("</svg>");
  return `${out.join("\n")}\n`;
}
