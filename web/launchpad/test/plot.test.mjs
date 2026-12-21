// Run with: node --test web/launchpad/test/plot.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";

import { PLOT_LIMITS, Plotter, drawPlot, formatValue, niceStep, parseLine } from "../js/plot.js";

test("plot: number lines are data; text, errors and the REPL are not", () => {
  assert.deepEqual(parseLine("42"), [{ label: null, value: 42 }]);
  assert.deepEqual(parseLine(" -3.5 "), [{ label: null, value: -3.5 }]);
  assert.deepEqual(parseLine("12, 30"), [
    { label: null, value: 12 },
    { label: null, value: 30 },
  ]);
  assert.deepEqual(
    parseLine("12 30\t7"),
    [12, 30, 7].map((value) => ({ label: null, value })),
  );
  assert.deepEqual(parseLine("light: 42 temp: 21.5"), [
    { label: "light", value: 42 },
    { label: "temp", value: 21.5 },
  ]);
  assert.deepEqual(parseLine("light level=1e3"), [
    { label: "light level", value: 1000 },
  ]);
  for (const bad of [
    "",
    "Motion!",
    ">>> 5",
    "Traceback (most recent call last):",
    '  File "<stdin>", line 5',
    "OK",
    "temp 21.5",
    "1, two",
    "nan",
    "Infinity",
    "1e999",
    "x: ",
    "a:b:3",
    "<script>: 1",
  ]) {
    assert.equal(parseLine(bad), null, JSON.stringify(bad));
  }
  assert.equal(
    parseLine("1 ".repeat(PLOT_LIMITS.series + 1)),
    null,
    "too many values on one line",
  );
  assert.equal(
    parseLine("1".repeat(PLOT_LIMITS.lineChars + 1)),
    null,
    "overlong line",
  );
});

test("plot: console chunks split mid-line are joined before parsing", () => {
  const p = new Plotter();
  for (const chunk of ["1", "0\r\n2", "0\n", "Hello\n3", "0"]) p.push(chunk);
  assert.deepEqual(
    p.series.map((s) => s.values),
    [[10, 20]],
    "the unfinished '30' waits for its newline",
  );
  p.push("\n");
  assert.deepEqual(p.series[0].values, [10, 20, 30]);
  assert.deepEqual(p.latest(), [{ name: "value 1", value: 30 }]);
});

test("plot: series stay aligned when one starts late or skips a line", () => {
  const p = new Plotter();
  p.push("a: 1\na: 2\na: 3 b: 10\nb: 20\na: 4 a: 99\n");
  const by = Object.fromEntries(p.series.map((s) => [s.name, s.values]));
  assert.deepEqual(
    by.a,
    [1, 2, 3, null, 4],
    "first value wins for a repeated label",
  );
  assert.deepEqual(by.b, [null, null, 10, 20, null]);
});

test("plot: memory is bounded and the range is padded", () => {
  const p = new Plotter();
  for (let i = 0; i < PLOT_LIMITS.points * 3; i += 1) p.push(`${i}, ${-i}\n`);
  assert.ok(p.series.every((s) => s.values.length === PLOT_LIMITS.points));
  assert.equal(
    p.series[0].values.at(-1),
    PLOT_LIMITS.points * 3 - 1,
    "keeps the newest",
  );
  for (let i = 0; i < 10; i += 1) p.push(`k${i}: ${i}\n`);
  assert.equal(p.series.length, PLOT_LIMITS.series, "at most six lines");
  const flat = new Plotter();
  flat.push("5\n5\n");
  assert.deepEqual(flat.range(), { lo: 4.75, hi: 5.25 }, "a flat line is still visible (5 % each side)");
  assert.equal(new Plotter().range(), null);
  p.clear();
  assert.deepEqual([p.series.length, p.count], [0, 0]);
});

test("plot: grid steps and labels read well", () => {
  assert.equal(niceStep(100), 50);
  assert.equal(niceStep(7), 2);
  assert.equal(niceStep(0.3), 0.1);
  assert.equal(niceStep(0), 1);
  assert.equal(formatValue(21.53333), "21.533");
  assert.equal(formatValue(2500000), "2.50e+6");
  assert.equal(formatValue(null), "–");
});

// A canvas stand-in that records what is drawn and fails on a runaway loop.
function mockCtx() {
  const calls = { text: [], lineTo: 0, arc: 0, stroke: 0 };
  let ops = 0;
  const tick = () => {
    ops += 1;
    if (ops > 100000) throw new Error("runaway drawing loop");
  };
  const ctx = new Proxy(
    {},
    {
      get: (_, k) => {
        if (k === "fillText") return (t) => (tick(), calls.text.push(t));
        if (k === "lineTo" || k === "arc" || k === "stroke") return () => (tick(), (calls[k] += 1));
        return () => tick();
      },
      set: () => true,
    },
  );
  return { ctx, calls };
}
const draw = (text) => {
  const p = new Plotter();
  p.push(text);
  const m = mockCtx();
  drawPlot(m.ctx, p, 600, 280, { grid: "#333", text: "#999", colors: ["#f00", "#0f0"] });
  return { p, ...m.calls };
};

test("plot: huge, near-equal and extreme values draw without hanging", () => {
  for (const text of ["1700000000000000000\n", "1700000000000000000\n1700000000000000000\n", "1e16\n10000000000000002\n", "1e308\n-1e308\n", "5e-300\n6e-300\n"]) {
    const r = draw(text);
    assert.ok(r.text.length >= 2 && r.text.length <= 12, `${JSON.stringify(text)}: ${r.text.length} grid labels`);
    assert.ok(r.text.every((t) => !/NaN|Infinity/.test(t)), r.text.join(" "));
    assert.equal(new Set(r.text).size, r.text.length, `labels differ: ${r.text.join(" ")}`);
    const range = r.p.range();
    assert.ok(Number.isFinite(range.lo) && Number.isFinite(range.hi) && range.hi > range.lo);
  }
  const narrow = draw("1.0001\n1.0003\n");
  assert.equal(new Set(narrow.text).size, narrow.text.length, `narrow span labels differ: ${narrow.text.join(" ")}`);
});

test("plot: one reading, and series printed on separate lines, are drawn", () => {
  assert.ok(draw("42\n").arc === 1, "a single reading gets a dot");
  const alt = draw("temp: 21\nlight: 40\ntemp: 22\nlight: 45\n");
  assert.equal(alt.arc, 2, "a dot per series");
  assert.ok(alt.lineTo >= 2, "lines bridge the other series' lines");
});

test("plot: a clear always forces a redraw", () => {
  const p = new Plotter();
  p.push("1\n2\n3\n");
  const seen = p.version;
  p.clear();
  p.push("100\n100\n100\n");
  assert.notEqual(p.version, seen, "same reading count after a clear is still a new version");
});

test("plot: counters, error lines and carriage returns are not mistaken for data", () => {
  assert.equal(parseLine("reading 5 temp: 21"), null);
  assert.equal(parseLine("temp 21 hum: 40"), null);
  assert.deepEqual(parseLine("light level: 3"), [{ label: "light level", value: 3 }]);
  for (const e of ["KeyError: 3", "OSError: -1", "ValueError: 2", "KeyboardInterrupt: 1"]) assert.equal(parseLine(e), null, e);
  const p = new Plotter();
  p.push("1\r2\r3\r");
  assert.deepEqual(p.series.map((s) => s.values), [[1, 2, 3]], "print(x, end='\\r') is one series");
  p.push("4");
  p.dropPartial();
  p.push("\n");
  assert.deepEqual(p.series[0].values, [1, 2, 3], "a page message drops the half-received number");
});

test("plot: values past the six-line limit are flagged, not counted", () => {
  const p = new Plotter();
  p.push("a:1 b:1 c:1 d:1 e:1 f:1\n");
  const count = p.count;
  p.push("g: 7\n");
  assert.equal(p.count, count, "a line with nothing plotted is not counted");
  assert.equal(p.dropped, true);
});

test("plot: small signals fill the height; flat lines get a sensible window", () => {
  const span = (text) => {
    const p = new Plotter();
    p.push(text);
    const r = p.range();
    return r.hi - r.lo;
  };
  assert.ok(span("3.300\n3.310\n") < 0.02, "3.300-3.310 V is not squashed into a 2 V window");
  assert.ok(span("21.3\n21.7\n") < 0.6);
  assert.ok(span("0.0001\n0.0002\n") < 0.0002);
  assert.ok(Math.abs(span("3.3\n3.3\n") - 0.33) < 1e-9, "flat line: 5 % each side");
  assert.equal(span("0\n0\n"), 2, "flat at zero: 1 each side");
  assert.deepEqual(parseLine("pidError: 0.5"), [{ label: "pidError", value: 0.5 }], "only capitalised exception names are refused");
});

test("plot: a page message breaks the line the board was printing", () => {
  const p = new Plotter();
  p.push("12");
  p.dropPartial();
  p.push("3\n45\n");
  assert.deepEqual(p.series.map((s) => s.values), [[45]], "neither 12 nor 3 is a reading");
  p.dropPartial(); // between lines: nothing to break, the next line counts
  p.push("6\n");
  assert.deepEqual(p.series[0].values, [45, 6]);
});

test("plot: a pending prompt does not cost a reading; tiny values stay finite", () => {
  const p = new Plotter();
  p.push(">>> ");
  p.dropPartial();
  p.push("7\n8\n");
  assert.deepEqual(p.series[0].values, [7, 8]);
  const tiny = new Plotter();
  tiny.push("0\n5e-324\n");
  const r = tiny.range();
  assert.ok(r.hi / 2 - r.lo / 2 > 0, "a non-zero span");
  const m = mockCtx();
  const coords = [];
  const ctx = new Proxy({}, { get: (_, k) => (k === "lineTo" || k === "moveTo" ? (x, y) => coords.push(x, y) : m.ctx[k]), set: () => true });
  drawPlot(ctx, tiny, 600, 280, { grid: "#333", text: "#999", colors: ["#f00"] });
  assert.ok(coords.length > 0 && coords.every(Number.isFinite), "all coordinates finite");
});

test("plot: continuation prompt, odd spaces and a flat line near the float limit", () => {
  const p = new Plotter();
  p.push("... ");
  p.dropPartial();
  p.push("7\n8\n");
  assert.deepEqual(p.series[0].values, [7, 8]);
  const q = new Plotter();
  q.push("12\u00a0");
  q.dropPartial();
  q.push("3\n4\n");
  assert.deepEqual(q.series[0].values, [4], "the cut-off fragment is skipped");
  for (const v of ["1.72e308", "-1.75e308", "1.7976931348623157e308"]) {
    const f = new Plotter();
    f.push(`${v}\n${v}\n`);
    const r = f.range();
    assert.ok(Number.isFinite(r.lo) && Number.isFinite(r.hi) && r.hi > r.lo, v);
  }
});
