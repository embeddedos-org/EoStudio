// KiCad PCB reader: parses a .kicad_pcb (S-expression) into a flat model of
// what to draw: board outline, copper tracks, vias, pads, footprint and board
// graphics, zones, and reference designators. Pure logic, no DOM.
//
// Coordinates are KiCad's (mm, y down). Footprint children are transformed
// into board coordinates here. Supports the shapes KiCad 6-10 write for these
// items; anything else is skipped, not guessed.

const MAX_BYTES = 40 * 1024 * 1024;

export function parseSexpr(text) {
  if (typeof text !== "string" || text.length > MAX_BYTES) throw new Error("not a KiCad file, or larger than 40 MB");
  let i = 0;
  const n = text.length;
  const stack = [[]];
  while (i < n) {
    const c = text[i];
    if (c === "(") {
      const list = [];
      stack[stack.length - 1].push(list);
      stack.push(list);
      i += 1;
    } else if (c === ")") {
      if (stack.length < 2) throw new Error("unbalanced parentheses");
      stack.pop();
      i += 1;
    } else if (c === '"') {
      let s = "";
      i += 1;
      while (i < n && text[i] !== '"') {
        if (text[i] === "\\" && i + 1 < n) {
          i += 1;
          s += text[i] === "n" ? "\n" : text[i];
        } else s += text[i];
        i += 1;
      }
      if (i >= n) throw new Error("unterminated string");
      i += 1;
      stack[stack.length - 1].push({ s });
    } else if (c === " " || c === "\n" || c === "\r" || c === "\t") {
      i += 1;
    } else {
      let j = i;
      while (j < n && !" \n\r\t()\"".includes(text[j])) j += 1;
      stack[stack.length - 1].push(text.slice(i, j));
      i = j;
    }
  }
  if (stack.length !== 1) throw new Error("unbalanced parentheses");
  return stack[0][0];
}

// Bounds by a loop: spreading a large array into Math.min overflows the stack.
function boundsOf(pts) {
  if (!pts.length) return { x: 0, y: 0, w: 10, h: 10 };
  let x0 = Infinity;
  let y0 = Infinity;
  let x1 = -Infinity;
  let y1 = -Infinity;
  for (const [x, y] of pts) {
    if (x < x0) x0 = x;
    if (y < y0) y0 = y;
    if (x > x1) x1 = x;
    if (y > y1) y1 = y;
  }
  return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
}

const head = (l) => (Array.isArray(l) ? l[0] : null);
const kids = (l, name) => (Array.isArray(l) ? l.filter((x) => head(x) === name) : []);
const kid = (l, name) => kids(l, name)[0];
const str = (v) => (v && typeof v === "object" ? v.s : v);
const num = (v) => Number(str(v));
const xy = (l, name) => {
  const k = kid(l, name);
  return k ? [num(k[1]), num(k[2]), k[3] !== undefined ? num(k[3]) : 0] : null;
};
const layerOf = (l) => str(kid(l, "layer")?.[1]) ?? null;
const layersOf = (l) => (kid(l, "layers") || []).slice(1).map(str);
const widthOf = (l) => {
  const w = kid(l, "width") || kid(kid(l, "stroke") || [], "width");
  return w ? num(w[1]) : 0.1;
};

// Rotate (x, y) by deg (KiCad: counter-clockwise on screen with y down means
// the matrix uses -deg) and translate.
function place(fp, [x, y]) {
  if (!fp) return [x, y];
  const a = (-fp.rot * Math.PI) / 180;
  return [fp.x + x * Math.cos(a) - y * Math.sin(a), fp.y + x * Math.sin(a) + y * Math.cos(a)];
}

function arcPoints(s, m, e) {
  // Circle through three points, sampled from start through mid to end.
  const [ax, ay] = s;
  const [bx, by] = m;
  const [cx, cy] = e;
  const d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by));
  if (Math.abs(d) < 1e-9) return [s, e];
  const ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d;
  const uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d;
  const r = Math.hypot(ax - ux, ay - uy);
  const ang = (p) => Math.atan2(p[1] - uy, p[0] - ux);
  let a0 = ang(s);
  let a1 = ang(m);
  let a2 = ang(e);
  // Go the way that passes through the mid point.
  const norm = (a) => ((a % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);
  const ccw = norm(a1 - a0) < norm(a2 - a0);
  if (!ccw) {
    [a0, a2] = [a2, a0];
  }
  const sweep = norm(a2 - a0) || 2 * Math.PI;
  const steps = Math.max(8, Math.ceil(sweep / 0.15));
  const pts = [];
  for (let k = 0; k <= steps; k += 1) {
    const t = a0 + (sweep * k) / steps;
    pts.push([ux + r * Math.cos(t), uy + r * Math.sin(t)]);
  }
  return ccw ? pts : pts.reverse();
}

function graphic(g, fp) {
  const kind = head(g).replace(/^(fp|gr)_/, "");
  const layer = layerOf(g);
  const width = widthOf(g);
  const fillTok = str(kid(g, "fill")?.[1]);
  const fill = fillTok === "solid" || fillTok === "yes";
  const P = (name) => {
    const p = xy(g, name);
    return p ? place(fp, p) : null;
  };
  switch (kind) {
    case "line":
      return { kind: "path", layer, width, points: [P("start"), P("end")] };
    case "rect": {
      const s = xy(g, "start");
      const e = xy(g, "end");
      const pts = [place(fp, [s[0], s[1]]), place(fp, [e[0], s[1]]), place(fp, [e[0], e[1]]), place(fp, [s[0], e[1]]), place(fp, [s[0], s[1]])];
      return { kind: "path", layer, width, points: pts, fill };
    }
    case "circle": {
      const c = xy(g, "center");
      const e = xy(g, "end");
      const r = Math.hypot(e[0] - c[0], e[1] - c[1]);
      const [x, y] = place(fp, c);
      return { kind: "circle", layer, width, x, y, r, fill };
    }
    case "arc":
      return { kind: "path", layer, width, points: arcPoints(P("start"), P("mid"), P("end")) };
    case "poly": {
      const pts = (kid(kid(g, "pts") || [], "xy") ? kids(kid(g, "pts"), "xy") : []).map((p) => place(fp, [num(p[1]), num(p[2])]));
      if (pts.length) pts.push(pts[0]);
      return { kind: "path", layer, width, points: pts, fill };
    }
    default:
      return null;
  }
}

/**
 * @returns {{ title: string, bounds: {x:number,y:number,w:number,h:number}, layers: string[],
 *   items: object[], footprints: {ref:string, value:string, x:number, y:number, layer:string}[],
 *   stats: {footprints:number, pads:number, tracks:number, vias:number, zones:number} }}
 */
export function readKicadPcb(text) {
  const root = parseSexpr(text);
  if (head(root) !== "kicad_pcb") throw new Error("this is not a KiCad PCB file (.kicad_pcb)");
  const items = [];
  const footprints = [];
  const stats = { footprints: 0, pads: 0, tracks: 0, vias: 0, zones: 0 };
  const title = str(kid(kid(root, "title_block") || [], "title")?.[1]) || "";

  for (const g of root.slice(1)) {
    const h = head(g);
    if (!h) continue;
    if (h.startsWith("gr_")) {
      const it = graphic(g, null);
      if (it) items.push(it);
    } else if (h === "segment" || h === "arc") {
      const w = num(kid(g, "width")?.[1] ?? 0.2);
      const pts = h === "segment" ? [xy(g, "start"), xy(g, "end")] : arcPoints(xy(g, "start"), xy(g, "mid"), xy(g, "end"));
      items.push({ kind: "track", layer: layerOf(g), width: w, points: pts.map((p) => [p[0], p[1]]) });
      stats.tracks += 1;
    } else if (h === "via") {
      const [x, y] = xy(g, "at");
      items.push({ kind: "via", x, y, size: num(kid(g, "size")?.[1] ?? 0.6), drill: num(kid(g, "drill")?.[1] ?? 0.3), layers: layersOf(g) });
      stats.vias += 1;
    } else if (h === "zone") {
      stats.zones += 1;
      const layer = layerOf(g) ?? layersOf(g)[0];
      for (const fp of kids(g, "filled_polygon")) {
        const pts = kids(kid(fp, "pts") || [], "xy").map((p) => [num(p[1]), num(p[2])]);
        if (pts.length > 2) items.push({ kind: "zone", layer: layerOf(fp) ?? layer, points: pts });
      }
    } else if (h === "footprint" || h === "module") {
      stats.footprints += 1;
      const [x, y, rot] = xy(g, "at");
      const fp = { x, y, rot };
      const fpLayer = layerOf(g);
      const prop = (name) => str(kids(g, "property").find((p) => str(p[1]) === name)?.[2]);
      const text = (type) => str(kids(g, "fp_text").find((t) => t[1] === type)?.[2]);
      footprints.push({ ref: prop("Reference") ?? text("reference") ?? "", value: prop("Value") ?? text("value") ?? "", x, y, layer: fpLayer });
      for (const c of g.slice(1)) {
        const ch = head(c);
        if (ch && ch.startsWith("fp_") && ch !== "fp_text") {
          const it = graphic(c, fp);
          if (it) items.push(it);
        }
      }
      for (const p of kids(g, "pad")) {
        stats.pads += 1;
        const [px, py, prot] = xy(p, "at");
        const [cx, cy] = place(fp, [px, py]);
        const size = kid(p, "size");
        const drill = kid(p, "drill");
        items.push({
          kind: "pad",
          x: cx,
          y: cy,
          rot: prot || 0,
          w: num(size?.[1] ?? 1),
          h: num(size?.[2] ?? size?.[1] ?? 1),
          shape: p[3],
          type: p[2],
          drill: drill ? num(drill.find((d, k) => k > 0 && !Number.isNaN(num(d)))) || 0 : 0,
          layers: layersOf(p),
          name: str(p[1]),
          ref: footprints.at(-1).ref,
        });
      }
    }
  }
  // Bounds from the board outline, else from everything.
  const pts = [];
  const collect = (filter) => {
    for (const it of items) {
      if (!filter(it)) continue;
      if (it.points) for (const pt of it.points) pts.push(pt);
      if (it.kind === "circle") pts.push([it.x - it.r, it.y - it.r], [it.x + it.r, it.y + it.r]);
      if (it.kind === "pad" || it.kind === "via") pts.push([it.x, it.y]);
    }
  };
  collect((it) => it.layer === "Edge.Cuts");
  if (!pts.length) collect(() => true);
  const bounds = boundsOf(pts);
  const layers = [...new Set(items.flatMap((it) => (it.layer ? [it.layer] : it.layers || [])))].filter(Boolean);
  return { title, bounds, layers, items, footprints, stats };
}

// Board licences: only a licence that names a known open hardware or open
// source licence allows remix and export; anything else is view-only.
export function licenceAllowsRemix(text) {
  const first = String(text || "").split("\n").find((l) => l.trim()) || "";
  if (/all rights reserved/i.test(first)) return false;
  // The NonCommercial and NoDerivatives variants of CC-BY are not open licences.
  return /\b(CERN-OHL|MIT|Apache-2\.0|CC-BY(-SA)?(?!-N[CD]\b)|BSD|TAPR)\b/.test(first);
}

// --- Schematics -------------------------------------------------------------------------
//
// readKicadSch: symbols drawn from the file's embedded lib_symbols, placed by
// each instance's position, rotation and mirror; wires, buses, junctions,
// labels and no-connect marks. Library graphics are y-up; the sheet is y-down.

function symbolTransform(at, mirror) {
  const [x0, y0, angle = 0] = at;
  const a = (angle * Math.PI) / 180;
  const c = Math.round(Math.cos(a) * 1e9) / 1e9;
  const s = Math.round(Math.sin(a) * 1e9) / 1e9;
  return ([x, y]) => {
    let u = x;
    let v = -y; // library y-up -> sheet y-down
    // Rotation is counter-clockwise as seen on the sheet (y down).
    let rx = u * c + v * s;
    let ry = -u * s + v * c;
    if (mirror === "x") ry = -ry;
    if (mirror === "y") rx = -rx;
    return [x0 + rx, y0 + ry];
  };
}

function libGraphics(def, unit, T, items, pinEnds) {
  for (const sub of kids(def, "symbol")) {
    const m = /_(\d+)_(\d+)$/.exec(str(sub[1]) || "");
    const u = m ? Number(m[1]) : 0;
    const style = m ? Number(m[2]) : 1;
    if ((u !== 0 && u !== unit) || style > 1) continue;
    for (const g of sub.slice(2)) {
      const h = head(g);
      const width = widthOf(g) || 0.15;
      const fillTok = str(kid(kid(g, "fill") || [], "type")?.[1]);
      const fill = fillTok === "background" || fillTok === "outline";
      if (h === "rectangle") {
        const s = xy(g, "start");
        const e = xy(g, "end");
        const pts = [[s[0], s[1]], [e[0], s[1]], [e[0], e[1]], [s[0], e[1]], [s[0], s[1]]].map(T);
        items.push({ kind: "path", layer: "Symbols", width, points: pts, fill });
      } else if (h === "polyline") {
        const pts = kids(kid(g, "pts") || [], "xy").map((p) => T([num(p[1]), num(p[2])]));
        if (pts.length > 1) items.push({ kind: "path", layer: "Symbols", width, points: pts, fill });
      } else if (h === "circle") {
        const [cx, cy] = T(xy(g, "center"));
        items.push({ kind: "circle", layer: "Symbols", width, x: cx, y: cy, r: num(kid(g, "radius")?.[1] ?? 1), fill });
      } else if (h === "arc") {
        const pts = arcPoints(T(xy(g, "start")), T(xy(g, "mid")), T(xy(g, "end")));
        items.push({ kind: "path", layer: "Symbols", width, points: pts });
      } else if (h === "pin") {
        const [px, py, pr] = xy(g, "at");
        const len = num(kid(g, "length")?.[1] ?? 2.54);
        const r = (pr * Math.PI) / 180;
        const end = T([px, py]);
        const body = T([px + Math.cos(r) * len, py + Math.sin(r) * len]);
        items.push({ kind: "path", layer: "Pins", width: 0.15, points: [end, body] });
        pinEnds.push(end);
      }
    }
  }
}

export function readKicadSch(text) {
  const root = parseSexpr(text);
  if (head(root) !== "kicad_sch") throw new Error("this is not a KiCad schematic (.kicad_sch)");
  const libs = new Map(kids(kid(root, "lib_symbols") || [], "symbol").map((s) => [str(s[1]), s]));
  const items = [];
  const pinEnds = [];
  const ends = { wire: [], junction: [], label: [], noconnect: [] };
  const symbols = [];
  const title = str(kid(kid(root, "title_block") || [], "title")?.[1]) || "";
  for (const g of root.slice(1)) {
    const h = head(g);
    if (h === "symbol") {
      const libId = str(kid(g, "lib_id")?.[1]);
      const def = libs.get(libId);
      const at = xy(g, "at");
      if (!def || !at) continue;
      const mirror = kid(g, "mirror")?.[1];
      const unit = num(kid(g, "unit")?.[1] ?? 1);
      libGraphics(def, unit, symbolTransform(at, mirror), items, pinEnds);
      const prop = (name) => kids(g, "property").find((p) => str(p[1]) === name);
      const ref = prop("Reference");
      const val = prop("Value");
      // KiCad 7 writes a bare "hide" token in effects; KiCad 8+ writes (hide yes).
      const hidden = (p) => {
        const eff = kid(p, "effects") || [];
        const h = kid(eff, "hide") || kid(p, "hide");
        return eff.includes("hide") || p.includes("hide") || (h && str(h[1]) !== "no");
      };
      for (const p of [ref, val]) {
        if (!p || hidden(p) || !str(p[2]) || str(p[2]).startsWith("#")) continue;
        const pa = xy(p, "at");
        items.push({ kind: "text", layer: "Labels", x: pa[0], y: pa[1], text: str(p[2]), size: 1.27 });
      }
      symbols.push({ ref: str(ref?.[2]) ?? "", value: str(val?.[2]) ?? "", lib: libId, x: at[0], y: at[1] });
    } else if (h === "wire" || h === "bus") {
      const pts = kids(kid(g, "pts") || [], "xy").map((p) => [num(p[1]), num(p[2])]);
      if (pts.length > 1) {
        items.push({ kind: "path", layer: h === "bus" ? "Buses" : "Wires", width: h === "bus" ? 0.5 : 0.18, points: pts });
        if (h === "wire") ends.wire.push(pts[0], pts.at(-1));
      }
    } else if (h === "junction") {
      const [x, y] = xy(g, "at");
      items.push({ kind: "circle", layer: "Wires", x, y, r: 0.45, fill: true, width: 0 });
      ends.junction.push([x, y]);
    } else if (h === "no_connect") {
      const [x, y] = xy(g, "at");
      const d = 0.6;
      items.push({ kind: "path", layer: "Labels", width: 0.15, points: [[x - d, y - d], [x + d, y + d]] });
      items.push({ kind: "path", layer: "Labels", width: 0.15, points: [[x - d, y + d], [x + d, y - d]] });
      ends.noconnect.push([x, y]);
    } else if (h === "label" || h === "global_label" || h === "hierarchical_label" || h === "text") {
      const [x, y] = xy(g, "at");
      items.push({ kind: "text", layer: "Labels", x, y, text: str(g[1]), size: 1.27, anchor: h === "text" ? "start" : "start" });
      if (h !== "text") ends.label.push([x, y]);
    }
  }
  const pts = items.flatMap((it) => (it.points ? it.points : [[it.x, it.y]]));
  const bounds = boundsOf(pts);
  return {
    kind: "sch",
    title,
    bounds,
    items,
    footprints: [],
    symbols,
    pinEnds,
    wireEnds: ends,
    stats: { symbols: symbols.length, wires: ends.wire.length / 2, junctions: ends.junction.length, labels: ends.label.length },
  };
}

// Share of wire ends that land on a pin end, a junction, a label, a no-connect
// mark or another wire's end: a self-check of the symbol placement maths.
export function wireConnectivity(model) {
  const key = ([x, y]) => `${Math.round(x * 100)},${Math.round(y * 100)}`;
  const counts = new Map();
  for (const p of model.wireEnds.wire) counts.set(key(p), (counts.get(key(p)) || 0) + 1);
  const anchors = new Set([...model.pinEnds, ...model.wireEnds.junction, ...model.wireEnds.label, ...model.wireEnds.noconnect].map(key));
  // A wire end can also land in the middle of another wire (a T without a junction mark).
  const segs = [];
  for (const it of model.items) if (it.layer === "Wires" && it.points) for (let i = 1; i < it.points.length; i += 1) segs.push([it.points[i - 1], it.points[i]]);
  const onSeg = ([x, y]) =>
    segs.some(([a, b]) => {
      const cross = (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]);
      if (Math.abs(cross) > 1e-3) return false;
      return x >= Math.min(a[0], b[0]) - 1e-3 && x <= Math.max(a[0], b[0]) + 1e-3 && y >= Math.min(a[1], b[1]) - 1e-3 && y <= Math.max(a[1], b[1]) + 1e-3 && !(Math.abs(x - a[0]) < 1e-3 && Math.abs(y - a[1]) < 1e-3) && !(Math.abs(x - b[0]) < 1e-3 && Math.abs(y - b[1]) < 1e-3);
    });
  let ok = 0;
  for (const p of model.wireEnds.wire) if (anchors.has(key(p)) || counts.get(key(p)) > 1 || onSeg(p)) ok += 1;
  return model.wireEnds.wire.length ? ok / model.wireEnds.wire.length : 1;
}
