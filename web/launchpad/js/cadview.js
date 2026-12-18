// KiCad PCB viewer: draws the model from js/kicad.js as SVG, one group per
// layer, with pan (drag), zoom (wheel, buttons) and layer toggles. Browser
// only. All text goes in through textContent / attributes, never markup.

const NS = "http://www.w3.org/2000/svg";
const COLORS = {
  "F.Cu": "#e0533d",
  "B.Cu": "#3d7be0",
  "In1.Cu": "#c9a227",
  "In2.Cu": "#3fbf7f",
  "F.SilkS": "#f5f5f7",
  "B.SilkS": "#c4a8ff",
  "Edge.Cuts": "#facc15",
  "F.Fab": "#7d7d85",
  "B.Fab": "#5d5d65",
  "F.CrtYd": "#555",
  "B.CrtYd": "#444",
  "F.Mask": "#a0446a",
  "B.Mask": "#4a6aa0",
  "Dwgs.User": "#888",
  // Schematics
  Wires: "#34d399",
  Buses: "#22d3ee",
  Symbols: "#f97316",
  Pins: "#f5c16c",
  Labels: "#e4e4e7",
};
export const DEFAULT_LAYERS = ["Edge.Cuts", "B.Cu", "In2.Cu", "In1.Cu", "F.Cu", "F.SilkS", "B.SilkS", "Wires", "Buses", "Symbols", "Pins", "Labels"];

const svg = (tag, attrs = {}) => {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v));
  return e;
};
const f = (n) => Number(n.toFixed(3));

function padShape(p, color) {
  const g = svg("g", { transform: `translate(${f(p.x)} ${f(p.y)}) rotate(${f(-p.rot)})` });
  const { w, h } = p;
  if (p.shape === "circle") g.append(svg("circle", { r: f(w / 2), fill: color }));
  else if (p.shape === "oval") g.append(svg("rect", { x: f(-w / 2), y: f(-h / 2), width: f(w), height: f(h), rx: f(Math.min(w, h) / 2), fill: color }));
  else if (p.shape === "roundrect") g.append(svg("rect", { x: f(-w / 2), y: f(-h / 2), width: f(w), height: f(h), rx: f(Math.min(w, h) * 0.25), fill: color }));
  else g.append(svg("rect", { x: f(-w / 2), y: f(-h / 2), width: f(w), height: f(h), fill: color }));
  if (p.drill) g.append(svg("circle", { r: f(p.drill / 2), fill: "#050506" }));
  return g;
}

function padLayer(p) {
  if (p.layers.includes("*.Cu") || p.layers.includes("F.Cu")) return "F.Cu";
  if (p.layers.includes("B.Cu")) return "B.Cu";
  return p.layers[0] || "F.Cu";
}

/** Renders `model` into `host` (an empty element). Returns a controller. */
export function createCadView(host, model, { layers = DEFAULT_LAYERS } = {}) {
  const root = svg("svg", { class: "cad-svg", role: "img", "aria-label": model.title || "PCB" });
  const bg = svg("rect", { x: -1e4, y: -1e4, width: 2e4, height: 2e4, fill: "#050506" });
  root.append(bg);
  const groups = new Map();
  const group = (layer) => {
    if (!groups.has(layer)) groups.set(layer, svg("g", { "data-layer": layer }));
    return groups.get(layer);
  };
  const order = (l) => {
    const i = ["Edge.Cuts", "B.Cu", "In2.Cu", "In1.Cu", "B.SilkS", "F.Cu", "F.SilkS"].indexOf(l);
    return i === -1 ? -1 : i;
  };
  for (const it of model.items) {
    if (it.kind === "via") {
      for (const l of ["F.Cu", "B.Cu"]) {
        const g = group(l);
        g.append(svg("circle", { cx: f(it.x), cy: f(it.y), r: f(it.size / 2), fill: "#c9cdd3", opacity: 0.9 }));
        g.append(svg("circle", { cx: f(it.x), cy: f(it.y), r: f(it.drill / 2), fill: "#050506" }));
      }
      continue;
    }
    if (it.kind === "pad") {
      const l = padLayer(it);
      group(l).append(padShape(it, l === "B.Cu" ? "#6f9cf0" : "#e8b04a"));
      continue;
    }
    const layer = it.layer || "Dwgs.User";
    const color = COLORS[layer] || "#666";
    const g = group(layer);
    if (it.kind === "text") {
      const t = svg("text", { x: f(it.x), y: f(it.y), "font-size": f(it.size || 1.27), fill: color, "font-family": "monospace", "dominant-baseline": "middle" });
      t.textContent = it.text;
      g.append(t);
    } else if (it.kind === "zone") {
      g.append(svg("polygon", { points: it.points.map((p) => `${f(p[0])},${f(p[1])}`).join(" "), fill: color, opacity: 0.22 }));
    } else if (it.kind === "circle") {
      g.append(svg("circle", { cx: f(it.x), cy: f(it.y), r: f(it.r), fill: it.fill ? color : "none", stroke: color, "stroke-width": f(it.width || 0.1) }));
    } else if (it.points?.length) {
      const d = it.points.map((p, i) => `${i ? "L" : "M"}${f(p[0])} ${f(p[1])}`).join("");
      g.append(svg("path", { d, fill: it.fill ? color : "none", stroke: color, "stroke-width": f(it.width || 0.1), "stroke-linecap": "round", "stroke-linejoin": "round", opacity: it.kind === "track" ? 0.85 : 1 }));
    }
  }
  const refs = svg("g", { "data-layer": "refs" });
  for (const fp of model.footprints) {
    if (!fp.ref) continue;
    const t = svg("text", { x: f(fp.x), y: f(fp.y), "font-size": 0.9, "text-anchor": "middle", "dominant-baseline": "middle", fill: "#f5f5f7", opacity: 0.75 });
    t.textContent = fp.ref;
    refs.append(t);
  }
  groups.set("refs", refs);
  for (const [l, g] of [...groups].sort((a, b) => order(a[0]) - order(b[0]))) {
    if (l !== "refs") root.append(g);
  }
  root.append(refs);

  // View box, pan and zoom.
  const pad = Math.max(model.bounds.w, model.bounds.h) * 0.06;
  let vb = { x: model.bounds.x - pad, y: model.bounds.y - pad, w: model.bounds.w + 2 * pad, h: model.bounds.h + 2 * pad };
  const home = { ...vb };
  const apply = () => root.setAttribute("viewBox", `${f(vb.x)} ${f(vb.y)} ${f(vb.w)} ${f(vb.h)}`);
  apply();
  const zoom = (k, cx = vb.x + vb.w / 2, cy = vb.y + vb.h / 2) => {
    const w = Math.max(2, Math.min(home.w * 4, vb.w * k));
    const h = (vb.h * w) / vb.w;
    vb = { x: cx - ((cx - vb.x) * w) / vb.w, y: cy - ((cy - vb.y) * h) / vb.h, w, h };
    apply();
  };
  const toModel = (e) => {
    const r = root.getBoundingClientRect();
    const s = Math.max(vb.w / r.width, vb.h / r.height);
    return [vb.x + (e.clientX - r.left) * s, vb.y + (e.clientY - r.top) * s, s];
  };
  root.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      const [x, y] = toModel(e);
      zoom(e.deltaY > 0 ? 1.15 : 1 / 1.15, x, y);
    },
    { passive: false },
  );
  let drag = null;
  root.addEventListener("pointerdown", (e) => {
    root.setPointerCapture(e.pointerId);
    drag = { x: e.clientX, y: e.clientY, vb: { ...vb }, s: toModel(e)[2] };
  });
  root.addEventListener("pointermove", (e) => {
    if (!drag) return;
    vb = { ...drag.vb, x: drag.vb.x - (e.clientX - drag.x) * drag.s, y: drag.vb.y - (e.clientY - drag.y) * drag.s };
    apply();
  });
  const end = () => {
    drag = null;
  };
  root.addEventListener("pointerup", end);
  root.addEventListener("pointercancel", end);
  host.replaceChildren(root);

  const visible = new Set(layers);
  const show = () => {
    for (const [l, g] of groups) g.setAttribute("display", visible.has(l) || l === "refs" ? "inline" : "none");
  };
  show();
  return {
    layers: [...groups.keys()].filter((l) => l !== "refs"),
    isVisible: (l) => visible.has(l),
    setLayer(l, on) {
      if (on) visible.add(l);
      else visible.delete(l);
      show();
    },
    zoom,
    reset() {
      vb = { ...home };
      apply();
    },
    // A standalone SVG of what is shown, for export where the licence allows.
    svgText() {
      const copy = root.cloneNode(true);
      copy.setAttribute("xmlns", NS);
      copy.setAttribute("viewBox", `${f(home.x)} ${f(home.y)} ${f(home.w)} ${f(home.h)}`);
      return new XMLSerializer().serializeToString(copy);
    },
  };
}

export const LAYER_COLORS = COLORS;
