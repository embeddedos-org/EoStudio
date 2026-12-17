// Live plot of the numbers a program prints, like a serial plotter. Pure
// logic (no DOM) plus a draw function that takes a 2D canvas context.
//
// A line of output is a data point when every item on it is a number, alone
// or labelled: "42", "12, 30", "12 30", "light: 42 temp: 21.5" or
// "light=42". Any other line (text, errors, the REPL) is ignored, so a
// program can print words and numbers side by side.

export const PLOT_LIMITS = Object.freeze({
  series: 6,
  points: 300,
  lineChars: 400,
});

const NUMBER = /^[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?$/;
const LABEL = /^[A-Za-z_][A-Za-z0-9_ ]{0,23}$/;

/**
 * The values on one line of output, or null if it is not a data line.
 * @returns {{label: string|null, value: number}[] | null}
 */
export function parseLine(line) {
  const text = String(line).trim();
  if (!text || text.length > PLOT_LIMITS.lineChars) return null;
  const items = [];
  // "name: value" and "name=value" pairs, or bare numbers, separated by
  // commas, tabs or spaces.
  const re = /\s*(?:([A-Za-z_][A-Za-z0-9_ ]*?)\s*[:=]\s*)?([^\s,:=]+)\s*,?/gy;
  let at = 0;
  while (at < text.length) {
    re.lastIndex = at;
    const m = re.exec(text);
    if (!m || m[0] === "") return null;
    const [, label, num] = m;
    if (!NUMBER.test(num)) return null;
    if (label !== undefined && !LABEL.test(label)) return null;
    const value = Number(num);
    if (!Number.isFinite(value)) return null;
    items.push({ label: label === undefined ? null : label.trim(), value });
    at = re.lastIndex;
  }
  return items.length && items.length <= PLOT_LIMITS.series ? items : null;
}

export class Plotter {
  constructor() {
    this.clear();
  }

  clear() {
    this.partial = "";
    this.series = []; // { name, values: number[] } in first-seen order
    this.count = 0; // data lines seen, for the x axis
    this.version = 0; // bumps on every change, so a view redraws only when needed
  }

  /** Feeds console text, which may end in the middle of a line. */
  push(text) {
    if (!text) return;
    const lines = (this.partial + text).split(/\r?\n/);
    this.partial = lines.pop().slice(-PLOT_LIMITS.lineChars);
    for (const line of lines) this.addLine(line);
  }

  addLine(line) {
    const items = parseLine(line);
    if (!items) return false;
    const seen = new Set();
    items.forEach((item, i) => {
      const name = item.label ?? `value ${i + 1}`;
      if (seen.has(name)) return; // "a: 1 a: 2": the first value wins
      seen.add(name);
      let s = this.series.find((x) => x.name === name);
      if (!s) {
        if (this.series.length >= PLOT_LIMITS.series) return;
        // A series that starts late is padded so the x axis lines up.
        s = {
          name,
          values: new Array(Math.min(this.count, PLOT_LIMITS.points)).fill(
            null,
          ),
        };
        this.series.push(s);
      }
      s.values.push(item.value);
    });
    this.count += 1;
    // Every series gets one entry per data line (null where it had none).
    for (const s of this.series) {
      while (s.values.length < Math.min(this.count, PLOT_LIMITS.points + 1))
        s.values.push(null);
      if (s.values.length > PLOT_LIMITS.points)
        s.values.splice(0, s.values.length - PLOT_LIMITS.points);
    }
    this.version += 1;
    return true;
  }

  /** Smallest and largest value shown, padded so a flat line is visible. */
  range() {
    let lo = Infinity;
    let hi = -Infinity;
    for (const s of this.series) {
      for (const v of s.values) {
        if (v === null) continue;
        if (v < lo) lo = v;
        if (v > hi) hi = v;
      }
    }
    if (lo === Infinity) return null;
    if (lo === hi) return { lo: lo - 1, hi: hi + 1 };
    const pad = (hi - lo) * 0.08;
    return { lo: lo - pad, hi: hi + pad };
  }

  /** The newest value of each series, for the text summary. */
  latest() {
    return this.series.map((s) => ({
      name: s.name,
      value: [...s.values].reverse().find((v) => v !== null) ?? null,
    }));
  }
}

// "Nice" grid steps: 1, 2 or 5 times a power of ten.
export function niceStep(span, lines = 4) {
  const raw = span / lines;
  if (!(raw > 0) || !Number.isFinite(raw)) return 1;
  const p = 10 ** Math.floor(Math.log10(raw));
  return [1, 2, 5, 10].map((k) => k * p).find((s) => s >= raw);
}

export function formatValue(v) {
  if (v === null) return "–";
  const a = Math.abs(v);
  if (a !== 0 && (a >= 1e6 || a < 1e-3)) return v.toExponential(2);
  return String(Math.round(v * 1000) / 1000);
}

/**
 * Draws the plot into a 2D context of size w x h (CSS pixels).
 * @param {{grid:string, text:string, colors:string[]}} theme
 */
export function drawPlot(ctx, plotter, w, h, theme) {
  ctx.clearRect(0, 0, w, h);
  const r = plotter.range();
  if (!r) return;
  const left = 48;
  const right = 8;
  const top = 8;
  const bottom = 18;
  const pw = Math.max(1, w - left - right);
  const ph = Math.max(1, h - top - bottom);
  const y = (v) => top + ph - ((v - r.lo) / (r.hi - r.lo)) * ph;

  ctx.font = "11px ui-monospace, SFMono-Regular, Menlo, monospace";
  ctx.textAlign = "right";
  ctx.textBaseline = "middle";
  ctx.lineWidth = 1;
  const step = niceStep(r.hi - r.lo);
  for (let v = Math.ceil(r.lo / step) * step; v <= r.hi; v += step) {
    const yy = Math.round(y(v)) + 0.5;
    ctx.strokeStyle = theme.grid;
    ctx.beginPath();
    ctx.moveTo(left, yy);
    ctx.lineTo(left + pw, yy);
    ctx.stroke();
    ctx.fillStyle = theme.text;
    ctx.fillText(formatValue(Math.abs(v) < step / 1e6 ? 0 : v), left - 6, yy);
  }

  // The x axis spans the data there is (at least 30 readings), growing to
  // the full window, then scrolls: a few readings are not squeezed into a
  // corner.
  const longest = Math.max(...plotter.series.map((s) => s.values.length));
  const n = Math.max(30, Math.min(PLOT_LIMITS.points, longest));
  const x = (i, len) => left + pw - ((len - 1 - i) / (n - 1)) * pw;
  ctx.lineWidth = 2;
  ctx.lineJoin = "round";
  plotter.series.forEach((s, k) => {
    ctx.strokeStyle = theme.colors[k % theme.colors.length];
    ctx.beginPath();
    let pen = false;
    s.values.forEach((v, i) => {
      if (v === null) {
        pen = false;
        return;
      }
      const px = x(i, s.values.length);
      if (pen) ctx.lineTo(px, y(v));
      else ctx.moveTo(px, y(v));
      pen = true;
    });
    ctx.stroke();
  });
}
