// Live plot of the numbers a program prints, like a serial plotter. Pure
// logic (no DOM) plus a draw function that takes a 2D canvas context.
//
// A line of output is a data point when every item on it is a number, alone
// or labelled: "42", "12, 30", "12 30", "light: 42 temp: 21.5" or
// "light=42". Any other line (text, errors, the REPL) is ignored, so a
// program can print words and numbers side by side.

export const PLOT_LIMITS = Object.freeze({ series: 6, points: 300, lineChars: 400 });

const NUMBER = /^[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?$/;
// Every word of a label starts with a letter or "_", so "reading 5 temp: 21"
// (a counter, then a value) is not read as one label "reading 5 temp".
const LABEL = /^[A-Za-z_][A-Za-z0-9_]*(?: [A-Za-z_][A-Za-z0-9_]*){0,3}$/;
// "KeyError: 3" and "OSError: -1" end MicroPython tracebacks: not data.
// Python's exception names are capitalised, so "pidError: 0.5" is still data.
const ERROR_LABEL = /^[A-Z][A-Za-z]*(Error|Exception|Warning|Interrupt|Exit)$/;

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
    if (label !== undefined && (!LABEL.test(label.trim()) || ERROR_LABEL.test(label.trim()))) return null;
    const value = Number(num);
    if (!Number.isFinite(value)) return null;
    items.push({ label: label === undefined ? null : label.trim(), value });
    at = re.lastIndex;
  }
  return items.length && items.length <= PLOT_LIMITS.series ? items : null;
}

export class Plotter {
  constructor() {
    this.version = 0; // bumps on every change, so a view redraws only when needed
    this.clear();
  }

  clear() {
    this.partial = "";
    this.skip = false; // discard output up to the next line end
    this.series = []; // { name, values: number[] } in first-seen order
    this.count = 0; // data lines plotted, for the x axis
    this.dropped = false; // a line had more series than fit
    // Bumped, never reset: a view that last drew "version 3" must redraw
    // after a clear followed by three new readings.
    this.version += 1;
  }

  /** Feeds console text, which may end in the middle of a line. */
  push(text) {
    if (!text) return;
    if (this.skip) {
      const end = text.search(/[\r\n]/);
      if (end === -1) return;
      this.skip = false;
      text = text.slice(end + 1);
    }
    // A lone "\r" ends a line too (print(x, end="\r")).
    const lines = (this.partial + text).split(/\r\n|\r|\n/);
    this.partial = lines.pop().slice(-PLOT_LIMITS.lineChars);
    for (const line of lines) this.addLine(line);
  }

  /**
   * Called before the page prints a message of its own: a line the board was
   * part-way through is now broken, so the rest of it is discarded too
   * ("12", a message, then "3\n" is not a reading of 3).
   */
  dropPartial() {
    // Only a line that could be data is broken off; a pending prompt
    // (">>> ") is not, so the board's next line still counts.
    // The REPL's continuation prompt ("... ") can't start a reading either.
    if (/^[\w\s.,:=+-]+$/.test(this.partial) && !this.partial.startsWith("... ")) this.skip = true;
    this.partial = "";
  }

  addLine(line) {
    const items = parseLine(line);
    if (!items) return false;
    const seen = new Set();
    const take = [];
    let fresh = 0;
    items.forEach((item, i) => {
      const name = item.label ?? `value ${i + 1}`;
      if (seen.has(name)) return; // "a: 1 a: 2": the first value wins
      seen.add(name);
      const s = this.series.find((x) => x.name === name);
      if (s) take.push({ s, name, value: item.value });
      else if (this.series.length + fresh < PLOT_LIMITS.series) {
        fresh += 1;
        take.push({ s: null, name, value: item.value });
      } else this.dropped = true;
    });
    if (!take.length) return false;
    for (const t of take) {
      if (t.s) t.s.values.push(t.value);
      else {
        // A series that starts late is padded so the x axis lines up.
        const values = new Array(Math.min(this.count, PLOT_LIMITS.points)).fill(null);
        values.push(t.value);
        this.series.push({ name: t.name, values });
      }
    }
    this.count += 1;
    // Every series gets one entry per data line (null where it had none).
    for (const s of this.series) {
      while (s.values.length < Math.min(this.count, PLOT_LIMITS.points + 1)) s.values.push(null);
      if (s.values.length > PLOT_LIMITS.points) s.values.splice(0, s.values.length - PLOT_LIMITS.points);
    }
    this.version += 1;
    return true;
  }

  /**
   * The value range to show, padded. A flat line gets a window of 5 % of its
   * value (1 at zero); otherwise the span is kept above a billionth of the
   * values' size, which only matters where float precision runs out (past
   * 2^53 "v - 1" equals v). Small signals such as 3.300-3.310 V still fill
   * the height.
   */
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
    const mag = Math.max(Math.abs(lo), Math.abs(hi));
    // Halves keep the arithmetic finite even for +-1e308.
    const half = hi / 2 - lo / 2;
    if (half === 0) {
      // The 1e-300 floor stops 5 % of a subnormal value rounding to zero.
      const d = mag === 0 ? 1 : Math.max(mag * 0.05, 1e-300);
      return { lo: Math.max(-Number.MAX_VALUE, lo - d), hi: Math.min(Number.MAX_VALUE, hi + d) };
    }
    // 1e-300 keeps subnormal values (5e-324) from dividing by zero.
    const minSpan = Math.max(mag * 1e-9, 1e-300);
    if (half * 2 < minSpan) {
      const mid = lo / 2 + hi / 2;
      return { lo: mid - minSpan / 2, hi: mid + minSpan / 2 };
    }
    const pad = half * 0.16;
    return { lo: Math.max(-Number.MAX_VALUE, lo - pad), hi: Math.min(Number.MAX_VALUE, hi + pad) };
  }

  /** The newest value of each series, for the text summary. */
  latest() {
    return this.series.map((s) => ({ name: s.name, value: [...s.values].reverse().find((v) => v !== null) ?? null }));
  }
}

// "Nice" grid steps: 1, 2 or 5 times a power of ten.
export function niceStep(span, lines = 4) {
  const raw = span / lines;
  if (!(raw > 0) || !Number.isFinite(raw)) return 1;
  const p = 10 ** Math.floor(Math.log10(raw));
  return [1, 2, 5, 10].map((k) => k * p).find((s) => s >= raw);
}

/** A value as text; with `step`, enough digits that neighbouring grid labels differ. */
export function formatValue(v, step = 0) {
  if (v === null) return "–";
  const a = Math.abs(v);
  if (a !== 0 && (a >= 1e6 || a < 1e-3)) {
    const digits = step > 0 ? Math.min(12, Math.max(2, Math.ceil(Math.log10(a / step)) + 1)) : 2;
    return v.toExponential(digits);
  }
  if (step > 0 && step < 1) return v.toFixed(Math.min(9, Math.ceil(-Math.log10(step))));
  return String(Math.round(v * 1000) / 1000);
}

const MAX_GRID_LINES = 12;

/**
 * Draws the plot into a 2D context of size w x h (CSS pixels).
 * @param {{grid:string, text:string, colors:string[]}} theme
 */
export function drawPlot(ctx, plotter, w, h, theme) {
  ctx.clearRect(0, 0, w, h);
  const r = plotter.range();
  if (!r) return;
  const left = 64;
  const right = 10;
  const top = 8;
  const bottom = 18;
  const pw = Math.max(1, w - left - right);
  const ph = Math.max(1, h - top - bottom);
  // Halves keep (v - lo) / (hi - lo) finite for any finite values.
  const halfSpan = r.hi / 2 - r.lo / 2;
  const y = (v) => top + ph - ((v / 2 - r.lo / 2) / halfSpan) * ph;

  ctx.font = "11px ui-monospace, SFMono-Regular, Menlo, monospace";
  ctx.textAlign = "right";
  ctx.textBaseline = "middle";
  ctx.lineWidth = 1;
  const gridLine = (v, label) => {
    const yy = Math.round(y(v)) + 0.5;
    ctx.strokeStyle = theme.grid;
    ctx.beginPath();
    ctx.moveTo(left, yy);
    ctx.lineTo(left + pw, yy);
    ctx.stroke();
    ctx.fillStyle = theme.text;
    ctx.fillText(label, left - 6, yy);
  };
  const step = niceStep(halfSpan * 2);
  const start = Math.ceil(r.lo / step) * step;
  // Each line is computed from its index, never by adding to the last one
  // (which stops moving once step is below the value's precision).
  if (Number.isFinite(step) && Number.isFinite(start) && start + step !== start && (r.hi - start) / step < MAX_GRID_LINES) {
    for (let i = 0; i < MAX_GRID_LINES; i += 1) {
      const v = start + i * step;
      if (v > r.hi) break;
      gridLine(v, formatValue(Math.abs(v) < step / 1e6 ? 0 : v, step));
    }
  } else {
    gridLine(r.lo, formatValue(r.lo, halfSpan));
    gridLine(r.hi, formatValue(r.hi, halfSpan));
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
    const color = theme.colors[k % theme.colors.length];
    ctx.strokeStyle = color;
    ctx.fillStyle = color;
    // A missing reading is bridged: series printed on separate lines
    // ("temp: 21" then "light: 40") alternate with nulls.
    ctx.beginPath();
    let last = null;
    s.values.forEach((v, i) => {
      if (v === null) return;
      const p = [x(i, s.values.length), y(v)];
      if (last) ctx.lineTo(...p);
      else ctx.moveTo(...p);
      last = p;
    });
    ctx.stroke();
    // The newest reading gets a dot, so even a single reading shows.
    if (last) {
      ctx.beginPath();
      ctx.arc(last[0], last[1], 3, 0, Math.PI * 2);
      ctx.fill();
    }
  });
}
