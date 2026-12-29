// Physical AI: teach the board to recognise situations from its sensors.
//
// A model is a list of labelled examples of some variables (for example the
// light level and the distance). Training standardises each input (mean and
// standard deviation over all examples) and keeps one centroid per label; a
// reading is classified as the label of the nearest centroid. It is small
// enough to run on a microcontroller with no libraries, and the same maths
// runs in the simulator, so both give the same answer.

import { isIdent } from "./hw.js";

export const AI_LIMITS = Object.freeze({ models: 8, inputs: 8, labels: 8, examples: 400, label: 24 });

export function sanitizeModels(raw) {
  if (raw == null) return [];
  if (!Array.isArray(raw) || raw.length > AI_LIMITS.models) throw new Error(`models must be a list of up to ${AI_LIMITS.models}`);
  const names = new Set();
  return raw.map((m) => {
    if (!m || typeof m !== "object") throw new Error("a model must be an object");
    if (!isIdent(m.name)) throw new Error(`model name ${String(m.name).slice(0, 24)} must be a lowercase name`);
    if (names.has(m.name)) throw new Error(`two models are called ${m.name}`);
    names.add(m.name);
    if (!Array.isArray(m.inputs) || m.inputs.length < 1 || m.inputs.length > AI_LIMITS.inputs) throw new Error(`${m.name}: choose 1 to ${AI_LIMITS.inputs} inputs`);
    for (const v of m.inputs) if (!isIdent(v)) throw new Error(`${m.name}: input ${String(v).slice(0, 24)} must be a variable name`);
    if (!Array.isArray(m.labels) || m.labels.length < 2 || m.labels.length > AI_LIMITS.labels) throw new Error(`${m.name}: give 2 to ${AI_LIMITS.labels} labels`);
    const labels = m.labels.map((l) => {
      if (typeof l !== "string" || !/^[A-Za-z0-9 _-]{1,24}$/.test(l)) throw new Error(`${m.name}: labels use letters, digits, spaces, - and _`);
      return l;
    });
    if (new Set(labels).size !== labels.length) throw new Error(`${m.name}: labels must differ`);
    const examples = Array.isArray(m.examples) ? m.examples : [];
    if (examples.length > AI_LIMITS.examples) throw new Error(`${m.name}: more than ${AI_LIMITS.examples} examples`);
    return {
      name: m.name,
      inputs: [...m.inputs],
      labels,
      examples: examples.map((e) => {
        if (!e || !labels.includes(e.label)) throw new Error(`${m.name}: an example has an unknown label`);
        if (!Array.isArray(e.values) || e.values.length !== m.inputs.length || !e.values.every((v) => Number.isFinite(v) && Math.abs(v) <= 1e9)) {
          throw new Error(`${m.name}: each example needs one number per input`);
        }
        return { label: e.label, values: [...e.values] };
      }),
    };
  });
}

export function exampleCounts(model) {
  const counts = Object.fromEntries(model.labels.map((l) => [l, 0]));
  for (const e of model.examples) counts[e.label] += 1;
  return counts;
}

// Returns { means, stds, labels, centroids } or throws if the model cannot
// be trained yet (every label needs at least one example).
export function train(model) {
  const counts = exampleCounts(model);
  const missing = model.labels.filter((l) => counts[l] === 0);
  if (missing.length) throw new Error(`teach ${model.name} at least one example of ${missing.join(", ")}`);
  const n = model.inputs.length;
  const all = model.examples.map((e) => e.values);
  const means = Array.from({ length: n }, (_, i) => all.reduce((s, v) => s + v[i], 0) / all.length);
  if (!all.every((v) => v.every((x) => Number.isFinite(x) && Math.abs(x) <= 1e9))) throw new Error(`${model.name}: examples must be numbers between -1e9 and 1e9`);
  // A floor keeps the standard deviation positive after the 6-decimal
  // rounding the board code uses (a tiny spread would round to 0 and divide by 0).
  const stds = Array.from({ length: n }, (_, i) => {
    const varc = all.reduce((s, v) => s + (v[i] - means[i]) ** 2, 0) / all.length;
    return Math.max(Math.sqrt(varc), 1e-3);
  });
  const centroids = model.labels.map((label) => {
    const rows = model.examples.filter((e) => e.label === label).map((e) => e.values);
    return Array.from({ length: n }, (_, i) => rows.reduce((s, v) => s + (v[i] - means[i]) / stds[i], 0) / rows.length);
  });
  return { means, stds, labels: [...model.labels], centroids };
}

export function classify(trained, values) {
  let best = 0;
  let bestD = Infinity;
  trained.centroids.forEach((c, k) => {
    let d = 0;
    for (let i = 0; i < c.length; i += 1) {
      const z = (Number(values[i]) - trained.means[i]) / trained.stds[i];
      d += (z - c[i]) ** 2;
    }
    if (d < bestD) {
      bestD = d;
      best = k;
    }
  });
  return trained.labels[best];
}

const r6 = (x) => Number(x.toFixed(6));

// MicroPython for a trained model: a data tuple per model and one shared
// classify function.
export function pythonModel(name, trained) {
  const list = (a) => `[${a.map((x) => String(r6(x))).join(", ")}]`;
  return `_m_${name} = (${list(trained.means)}, ${list(trained.stds)}, ${JSON.stringify(trained.labels)}, [${trained.centroids.map(list).join(", ")}])`;
}

export const PY_CLASSIFY = `def _classify(m, x):
    means, stds, labels, cents = m
    best = 0
    best_d = 1e30
    for k in range(len(cents)):
        d = 0
        for i in range(len(x)):
            t = (x[i] - means[i]) / stds[i] - cents[k][i]
            d += t * t
        if d < best_d:
            best_d = d
            best = k
    return labels[best]`;
