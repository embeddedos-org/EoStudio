// Interactive 3D workbench, built procedurally with three.js (no model files).
//
// The board is drawn from its board profile (js/hw.js): outline, the two pad
// rows and their silkscreen names come from the profile, so any imported
// board gets a matching model. Two styles: "pico" (bare MCU, castellated
// pads) and "module" (a shielded radio module with a PCB antenna, on header
// pins). Nothing is taken from a vendor design file.
//
// Beside the board it shows the parts of the hardware design, each wired to
// the pads it uses: LEDs, relay, buzzer, servo (the horn turns), DC motor (the
// wheel spins), buttons (click to press), PIR, potentiometer, light and
// temperature sensors, an ultrasonic ranger, and generic modules. Drag to
// turn, scroll to zoom. Returns null when WebGL is unavailable.

import * as THREE from "../vendor/three.module.min.js";

const LED_COLORS = [0xff6a1a, 0x2fd3ff, 0x9b7bff, 0xff3355, 0x3cff9a];
const WIRE_COLORS = [0x2fd3ff, 0xff6a1a, 0x3cff9a, 0xffd23f, 0xff3355, 0x9b7bff];

function webglAvailable() {
  try {
    const c = document.createElement("canvas");
    return Boolean(c.getContext("webgl2") || c.getContext("webgl"));
  } catch {
    return false;
  }
}

function roundedRect(w, h, r) {
  const s = new THREE.Shape();
  const x = -w / 2;
  const y = -h / 2;
  s.moveTo(x + r, y);
  s.lineTo(x + w - r, y);
  s.quadraticCurveTo(x + w, y, x + w, y + r);
  s.lineTo(x + w, y + h - r);
  s.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  s.lineTo(x + r, y + h);
  s.quadraticCurveTo(x, y + h, x, y + h - r);
  s.lineTo(x, y + r);
  s.quadraticCurveTo(x, y, x + r, y);
  return s;
}

// A box with rounded vertical edges and a bevelled top, base on y = 0.
function roundedBox(w, d, h, r = 0.02, bevel = 0.008) {
  const g = new THREE.ExtrudeGeometry(roundedRect(w - 2 * bevel, d - 2 * bevel, Math.max(1e-4, Math.min(r, (Math.min(w, d) - 2 * bevel) / 2 - 1e-4))), {
    depth: Math.max(h - 2 * bevel, 0.001),
    bevelEnabled: true,
    bevelSize: bevel,
    bevelThickness: bevel,
    bevelSegments: 3,
    curveSegments: 6,
  });
  g.rotateX(-Math.PI / 2);
  g.translate(0, bevel, 0);
  return g;
}

function canvasTexture(draw, w, h, srgb = true) {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  draw(c.getContext("2d"), w, h);
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

const MONO = (px, weight = 600) => `${weight} ${px}px "JetBrains Mono", ui-monospace, Menlo, monospace`;

function markingTexture(lines, { w = 256, h = 256, bg = "#0c0c0d", color = "#8d8d92", dot = true } = {}) {
  return canvasTexture(
    (g) => {
      g.fillStyle = bg;
      g.fillRect(0, 0, w, h);
      for (let i = 0; i < 1200; i += 1) {
        g.fillStyle = `rgba(255,255,255,${Math.random() * 0.025})`;
        g.fillRect(Math.random() * w, Math.random() * h, 1.5, 1.5);
      }
      g.fillStyle = color;
      g.textAlign = "center";
      g.textBaseline = "middle";
      for (const { text, size, weight = 600, y } of lines) {
        g.font = MONO(size, weight);
        g.fillText(text, w / 2, y);
      }
      if (dot) {
        g.fillStyle = "#050505";
        g.beginPath();
        g.arc(w * 0.14, h * 0.14, w * 0.045, 0, Math.PI * 2);
        g.fill();
      }
    },
    w,
    h,
  );
}

function labelSprite(text) {
  const tex = canvasTexture(
    (g) => {
      g.font = MONO(30);
      g.textAlign = "center";
      g.textBaseline = "middle";
      g.fillStyle = "rgba(11,11,13,0.85)";
      const w = Math.min(248, g.measureText(text).width + 28);
      g.beginPath();
      g.roundRect((256 - w) / 2, 10, w, 44, 10);
      g.fill();
      g.fillStyle = "#d4d4d8";
      g.fillText(text, 128, 33, 230);
    },
    256,
    64,
  );
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false }));
  s.scale.set(1.1, 0.275, 1);
  return s;
}

function glowTexture() {
  return canvasTexture(
    (g) => {
      const grad = g.createRadialGradient(64, 64, 0, 64, 64, 64);
      grad.addColorStop(0, "rgba(255,255,255,1)");
      grad.addColorStop(0.2, "rgba(255,255,255,0.5)");
      grad.addColorStop(1, "rgba(255,255,255,0)");
      g.fillStyle = grad;
      g.fillRect(0, 0, 128, 128);
    },
    128,
    128,
  );
}

function studioEnvironment(renderer) {
  const env = new THREE.Scene();
  env.background = new THREE.Color(0x050506);
  const panel = (w, h, color, k, pos) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide }));
    m.material.color.multiplyScalar(k);
    m.position.set(...pos);
    m.lookAt(0, 0, 0);
    env.add(m);
  };
  panel(8, 8, 0xffffff, 2.2, [0, 9, 0]);
  panel(2, 10, 0xffffff, 3.2, [-8, 4, 2]);
  panel(2, 10, 0xdff6ff, 2.4, [8, 3, -3]);
  panel(6, 1.4, 0xffa060, 1.6, [0, 2, 9]);
  const pmrem = new THREE.PMREMGenerator(renderer);
  const tex = pmrem.fromScene(env, 0.03).texture;
  pmrem.dispose();
  return tex;
}

// --- Shared materials ---------------------------------------------------------------

function materials() {
  return {
    fr4: new THREE.MeshStandardMaterial({ color: 0x2b2618, roughness: 0.85 }),
    maskBottom: new THREE.MeshStandardMaterial({ color: 0x08090a, roughness: 0.7 }),
    gold: new THREE.MeshStandardMaterial({ color: 0xe6b964, roughness: 0.22, metalness: 1 }),
    tin: new THREE.MeshStandardMaterial({ color: 0xd8dade, roughness: 0.28, metalness: 1 }),
    steel: new THREE.MeshStandardMaterial({ color: 0xc9cdd3, roughness: 0.18, metalness: 1 }),
    epoxy: new THREE.MeshPhysicalMaterial({ color: 0x111113, roughness: 0.38, clearcoat: 0.25, clearcoatRoughness: 0.6 }),
    hole: new THREE.MeshBasicMaterial({ color: 0x020202 }),
    black: new THREE.MeshStandardMaterial({ color: 0x141416, roughness: 0.5 }),
    blue: new THREE.MeshStandardMaterial({ color: 0x1d4fb8, roughness: 0.45 }),
    pcbBlue: new THREE.MeshStandardMaterial({ color: 0x123a8a, roughness: 0.55 }),
    pcbGreen: new THREE.MeshStandardMaterial({ color: 0x0f5a33, roughness: 0.55 }),
    white: new THREE.MeshPhysicalMaterial({ color: 0xe9e9ec, roughness: 0.3, clearcoat: 0.4 }),
    yellow: new THREE.MeshStandardMaterial({ color: 0xf2c230, roughness: 0.5 }),
    rubber: new THREE.MeshStandardMaterial({ color: 0x18181a, roughness: 0.9 }),
    capBody: new THREE.MeshStandardMaterial({ color: 0x9b7f5c, roughness: 0.55 }),
  };
}

// --- The board ------------------------------------------------------------------------

function buildBoard(profile, M) {
  const W = profile.layout.width / 10;
  const H = profile.layout.length / 10;
  const T = 0.16;
  const TOP = T + 0.001;
  const style = profile.layout.style;
  const group = new THREE.Group();
  const left = profile.layout.left;
  const right = profile.layout.right;
  const rowZ = (n, i) => -H / 2 + 0.3 + (n === 1 ? (H - 0.6) / 2 : i * ((H - 0.6) / (n - 1)));
  const pads = new Map();
  left.forEach((pin, i) => pads.set(pin, { x: -W / 2 + 0.11, z: rowZ(left.length, i), side: -1 }));
  right.forEach((pin, i) => pads.set(pin, { x: W / 2 - 0.11, z: rowZ(right.length, i), side: 1 }));
  const castellated = style === "pico";
  const padX = (side) => (castellated ? side * (W / 2) : side * (W / 2 - 0.13));

  // Where the MCU (or module) sits and the parts around it.
  const hub = style === "module" ? { x: 0, z: -H / 2 + 1.2 } : { x: 0, z: 0.02 };

  // Top layer: mask, copper, silkscreen.
  const CW = 1024;
  const CH = Math.round((CW * H) / W);
  const cx = (x) => (x / W + 0.5) * CW;
  const cy = (z) => (z / H + 0.5) * CH;
  const cs = (d) => (d / W) * CW;
  const drawTop = (g, bump) => {
    g.fillStyle = bump ? "#000" : "#08090a";
    g.fillRect(0, 0, CW, CH);
    g.fillStyle = bump ? "#2a2a2a" : "#0d100f";
    g.fillRect(cs(0.34), cs(0.28), CW - cs(0.68), CH - cs(0.56));
    const trace = (pts, width = 5) => {
      for (const [col, w] of bump ? [["#000", width + 10], ["#9a9a9a", width]] : [["#08090a", width + 10], ["#15191a", width]]) {
        g.strokeStyle = col;
        g.lineWidth = w;
        g.lineJoin = "round";
        g.lineCap = "round";
        g.beginPath();
        pts.forEach(([x, z], i) => (i ? g.lineTo(cx(x), cy(z)) : g.moveTo(cx(x), cy(z))));
        g.stroke();
      }
    };
    for (const [pin, p] of pads) {
      if (!profile.pins[pin]?.caps?.length) continue;
      const inner = p.side * 0.62;
      const tz = hub.z + Math.max(-0.3, Math.min(0.3, (p.z - hub.z) * 0.25));
      trace([
        [p.x - p.side * 0.08, p.z],
        [inner + p.side * 0.1, p.z],
        [p.side * 0.42, tz + Math.sign(p.z - tz) * 0.05],
        [p.side * 0.36, tz],
      ]);
    }
    if (bump) return;
    const via = (x, z) => {
      g.fillStyle = "#1b1f20";
      g.beginPath();
      g.arc(cx(x), cy(z), 7, 0, Math.PI * 2);
      g.fill();
      g.fillStyle = "#030303";
      g.beginPath();
      g.arc(cx(x), cy(z), 3, 0, Math.PI * 2);
      g.fill();
    };
    for (let k = 0; k < 10; k += 1) via(-0.5 + (k % 5) * 0.25, H / 2 - 0.95 + Math.floor(k / 5) * 0.2);
    g.fillStyle = "#ecebe6";
    g.strokeStyle = "#ecebe6";
    g.lineWidth = 3;
    g.textBaseline = "middle";
    const labelSize = Math.max(11, Math.min(17, Math.floor(cs(rowZ(left.length, 1) - rowZ(left.length, 0)) * 0.42)));
    for (const [pin, p] of pads) {
      g.font = MONO(pin.length > 5 ? labelSize - 3 : labelSize);
      g.textAlign = p.side < 0 ? "left" : "right";
      g.fillText(pin, cx(p.x - p.side * 0.12), cy(p.z) - (castellated ? 22 : 0) + (castellated ? 0 : 0), cs(0.6));
    }
    g.textAlign = "center";
    g.font = '700 40px "Space Grotesk", "DM Sans", system-ui, sans-serif';
    g.fillText(style === "module" ? "EoS·DEV" : "EoS LEARN", cx(0), cy(H / 2 - 0.55));
    g.font = MONO(16, 500);
    g.fillText(`${profile.name}`.slice(0, 30), cx(0), cy(H / 2 - 0.36), cs(W - 0.7));
    if (style === "pico") {
      g.strokeRect(cx(-0.43), cy(hub.z - 0.43), cs(0.86), cs(0.86));
      g.font = MONO(16, 700);
      g.fillText("BOOTSEL", cx(0.5 * (W / 2.1)), cy(-H / 2 + 1.25));
    } else {
      g.font = MONO(15, 700);
      g.fillText("EN", cx(-0.75), cy(H / 2 - 0.15));
      g.fillText("BOOT", cx(0.75), cy(H / 2 - 0.15));
    }
  };
  const map = canvasTexture((g) => drawTop(g, false), CW, CH);
  const bumpMap = canvasTexture((g) => drawTop(g, true), CW, CH, false);

  const outline = roundedRect(W, H, 0.1);
  const pcbGeo = new THREE.ExtrudeGeometry(outline, { depth: T, bevelEnabled: false, curveSegments: 10 });
  pcbGeo.rotateX(-Math.PI / 2);
  const pcb = new THREE.Mesh(pcbGeo, [M.maskBottom, M.fr4]);
  pcb.castShadow = true;
  pcb.receiveShadow = true;
  group.add(pcb);
  const topGeo = new THREE.ShapeGeometry(outline, 10);
  const uv = topGeo.attributes.uv;
  const pos = topGeo.attributes.position;
  for (let i = 0; i < uv.count; i += 1) uv.setXY(i, pos.getX(i) / W + 0.5, pos.getY(i) / H + 0.5);
  topGeo.rotateX(-Math.PI / 2);
  const top = new THREE.Mesh(
    topGeo,
    new THREE.MeshPhysicalMaterial({ map, bumpMap, bumpScale: 1.4, roughness: 0.62, clearcoat: 0.35, clearcoatRoughness: 0.45 }),
  );
  top.position.y = TOP;
  top.receiveShadow = true;
  group.add(top);

  const add = (mesh, x, y, z) => {
    mesh.position.set(x, y, z);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    group.add(mesh);
    return mesh;
  };

  // Pads: castellated half-holes, or plated holes with header pins below.
  const ringGeo = new THREE.RingGeometry(0.045, 0.085, 28);
  ringGeo.rotateX(-Math.PI / 2);
  const holeGeo = new THREE.CircleGeometry(0.046, 24);
  holeGeo.rotateX(-Math.PI / 2);
  const barrelGeo = new THREE.CylinderGeometry(0.046, 0.046, T + 0.004, 20, 1, true, 0, Math.PI);
  const headerPin = new THREE.BoxGeometry(0.06, 0.62, 0.06);
  const headerBody = new THREE.BoxGeometry(0.2, 0.2, 0.2);
  for (const [, p] of pads) {
    const x = padX(p.side);
    const ring = new THREE.Mesh(ringGeo, M.gold);
    ring.position.set(x, TOP + 0.0015, p.z);
    group.add(ring);
    const h = new THREE.Mesh(holeGeo, M.hole);
    h.position.set(x, TOP + 0.002, p.z);
    group.add(h);
    if (castellated) {
      const barrel = new THREE.Mesh(barrelGeo, M.gold);
      barrel.position.set(x, T / 2, p.z);
      barrel.rotation.y = p.side > 0 ? Math.PI / 2 : -Math.PI / 2;
      group.add(barrel);
    } else {
      add(new THREE.Mesh(headerPin, M.gold), x, -0.25, p.z);
      add(new THREE.Mesh(headerBody, M.black), x, -0.1, p.z);
    }
    p.top = { x, y: TOP, z: p.z };
  }

  let led = null;
  if (style === "pico") {
    const sx = W / 2.1;
    const MCU = 0.7;
    add(new THREE.Mesh(roundedBox(MCU, MCU, 0.09, 0.012, 0.006), M.epoxy), 0, TOP, hub.z);
    const mark = new THREE.Mesh(
      new THREE.PlaneGeometry(MCU - 0.03, MCU - 0.03),
      new THREE.MeshStandardMaterial({
        map: markingTexture([
          { text: "EoS", size: 54, weight: 700, y: 92 },
          { text: profile.chip.slice(0, 10), size: 26, y: 142 },
          { text: "2449 TW", size: 20, weight: 500, y: 180 },
        ]),
        roughness: 0.5,
      }),
    );
    mark.rotation.x = -Math.PI / 2;
    add(mark, 0, TOP + 0.0905, hub.z);
    const qfnPad = new THREE.BoxGeometry(0.022, 0.012, 0.04);
    for (let k = 0; k < 14; k += 1) {
      const o = -MCU / 2 + 0.07 + k * ((MCU - 0.14) / 13);
      for (const s of [-1, 1]) {
        add(new THREE.Mesh(qfnPad, M.tin), s * (MCU / 2 + 0.008), TOP + 0.006, hub.z + o);
        add(new THREE.Mesh(qfnPad, M.tin), o, TOP + 0.006, hub.z + s * (MCU / 2 + 0.008)).rotation.y = Math.PI / 2;
      }
    }
    // Flash (SOIC-8).
    const fz = hub.z + 1.1;
    add(new THREE.Mesh(roundedBox(0.5, 0.38, 0.12, 0.01, 0.008), M.epoxy), 0, TOP + 0.02, fz);
    for (let k = 0; k < 4; k += 1) {
      for (const s of [-1, 1]) {
        const x = -0.19 + k * 0.127;
        add(new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.02, 0.05), M.tin), x, TOP + 0.07, fz + s * 0.21);
        add(new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.06, 0.02), M.tin), x, TOP + 0.04, fz + s * 0.235);
        add(new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.015, 0.06), M.tin), x, TOP + 0.008, fz + s * 0.27);
      }
    }
    // Crystal, regulator, passives.
    add(new THREE.Mesh(roundedBox(0.27, 0.17, 0.07, 0.025, 0.01), M.steel), 0.5 * sx, TOP + 0.03, -0.86);
    add(new THREE.Mesh(roundedBox(0.2, 0.12, 0.08, 0.006, 0.006), M.epoxy), -0.52 * sx, TOP + 0.015, -1.08);
    for (const [x, z] of [[-0.5, -0.42], [-0.5, -0.27], [0.5, -0.42], [0.5, -0.27], [-0.5, 0.42], [0.5, 0.42], [-0.25, 0.55], [0.25, 0.55], [0.22, -0.56], [-0.22, -0.56]]) {
      add(new THREE.Mesh(roundedBox(0.07, 0.05, 0.045, 0.004, 0.003), M.capBody), x * sx, TOP, hub.z + z);
      for (const s of [-1, 1]) add(new THREE.Mesh(roundedBox(0.022, 0.052, 0.047, 0.004, 0.003), M.tin), x * sx + s * 0.042, TOP, hub.z + z);
    }
    // Micro USB at the top edge, BOOTSEL.
    const usbShape = new THREE.Shape();
    usbShape.moveTo(-0.36, 0);
    usbShape.lineTo(0.36, 0);
    usbShape.lineTo(0.36, 0.2);
    usbShape.quadraticCurveTo(0.36, 0.27, 0.3, 0.27);
    usbShape.lineTo(-0.3, 0.27);
    usbShape.quadraticCurveTo(-0.36, 0.27, -0.36, 0.2);
    usbShape.lineTo(-0.36, 0);
    add(new THREE.Mesh(new THREE.ExtrudeGeometry(usbShape, { depth: 0.52, bevelEnabled: true, bevelSize: 0.008, bevelThickness: 0.008, bevelSegments: 2 }), M.steel), 0, TOP, -H / 2 - 0.1);
    add(new THREE.Mesh(roundedBox(0.34, 0.34, 0.1, 0.03, 0.008), M.steel), 0.5 * sx, TOP, -H / 2 + 0.98);
    add(new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.09, 0.06, 32), M.black), 0.5 * sx, TOP + 0.13, -H / 2 + 0.98);
    if (profile.led) led = { x: -0.52 * sx, z: -H / 2 + 0.82, color: 0x3cff9a };
  } else {
    // Radio module: blue-black module PCB with a meandered antenna, a steel
    // shield over the chip, castellations to the carrier board.
    const mw = Math.min(1.8, W - 0.6);
    const mh = 2.55;
    const mz = -H / 2 + mh / 2 + 0.05;
    const modTex = canvasTexture(
      (g, w, h) => {
        g.fillStyle = "#0b1020";
        g.fillRect(0, 0, w, h);
        g.strokeStyle = "#c9a24a";
        g.lineWidth = 10;
        g.beginPath();
        let x = 30;
        g.moveTo(x, 40);
        for (let k = 0; k < 7; k += 1) {
          g.lineTo(x, 130);
          x += 30;
          g.lineTo(x, 130);
          g.lineTo(x, 40);
          x += 30;
          g.lineTo(x, 40);
        }
        g.stroke();
      },
      512,
      720,
    );
    const modTop = new THREE.Mesh(new THREE.PlaneGeometry(mw, mh), new THREE.MeshStandardMaterial({ map: modTex, roughness: 0.5 }));
    modTop.rotation.x = -Math.PI / 2;
    add(new THREE.Mesh(roundedBox(mw, mh, 0.08, 0.02, 0.006), M.pcbBlue), 0, TOP, mz);
    add(modTop, 0, TOP + 0.081, mz);
    const shieldH = mh * 0.68;
    const shield = add(new THREE.Mesh(roundedBox(mw - 0.12, shieldH, 0.2, 0.03, 0.012), M.steel), 0, TOP + 0.08, mz + (mh - shieldH) / 2 - 0.06);
    const shieldMark = new THREE.Mesh(
      new THREE.PlaneGeometry(mw - 0.3, shieldH - 0.3),
      new THREE.MeshStandardMaterial({
        map: markingTexture(
          [
            { text: profile.chip.slice(0, 12), size: 44, weight: 700, y: 120 },
            { text: "WI-FI · BT MODULE", size: 22, y: 180 },
          ],
          { bg: "#b9bdc4", color: "#3a3d44", dot: false },
        ),
        roughness: 0.3,
        metalness: 0.6,
      }),
    );
    shieldMark.rotation.x = -Math.PI / 2;
    add(shieldMark, 0, TOP + 0.281, shield.position.z);
    // USB at the far end, EN and BOOT buttons either side, power LED.
    add(new THREE.Mesh(roundedBox(0.75, 0.55, 0.28, 0.06, 0.01), M.steel), 0, TOP, H / 2 - 0.2);
    for (const s of [-1, 1]) {
      add(new THREE.Mesh(roundedBox(0.36, 0.36, 0.12, 0.03, 0.008), M.steel), s * 0.75, TOP, H / 2 - 0.45);
      add(new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.085, 0.07, 32), M.black), s * 0.75, TOP + 0.15, H / 2 - 0.45);
    }
    // USB-UART bridge and regulator.
    add(new THREE.Mesh(roundedBox(0.4, 0.4, 0.08, 0.01, 0.006), M.epoxy), 0, TOP, H / 2 - 0.95);
    add(new THREE.Mesh(roundedBox(0.5, 0.3, 0.14, 0.01, 0.008), M.epoxy), -0.6, TOP, H / 2 - 1.6);
    add(new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.03, 0.12), M.tin), -0.6, TOP + 0.015, H / 2 - 1.42);
    const pwr = new THREE.Mesh(roundedBox(0.14, 0.08, 0.05, 0.006, 0.004), new THREE.MeshStandardMaterial({ color: 0xff3a3a, emissive: 0xff2020, emissiveIntensity: 1.6 }));
    add(pwr, 0.55, TOP, H / 2 - 1.2);
    if (profile.led) led = { x: 0.55, z: H / 2 - 1.45, color: 0x2f8bff };
  }

  // On-board user LED.
  let ledApi = { set() {} };
  if (led) {
    const ledMat = new THREE.MeshPhysicalMaterial({ color: 0xdfeee6, emissive: led.color, emissiveIntensity: 0, roughness: 0.2, clearcoat: 1 });
    add(new THREE.Mesh(roundedBox(0.16, 0.08, 0.05, 0.006, 0.004), ledMat), led.x, TOP, led.z);
    for (const s of [-1, 1]) add(new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.052, 0.082), M.tin), led.x + s * 0.08, TOP + 0.026, led.z);
    const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTexture(), color: led.color, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    glow.scale.set(0.75, 0.75, 1);
    glow.position.set(led.x, TOP + 0.08, led.z);
    group.add(glow);
    const light = new THREE.PointLight(led.color, 0, 1.6, 2);
    light.position.set(led.x, TOP + 0.2, led.z);
    group.add(light);
    ledApi = {
      set(v) {
        ledMat.emissiveIntensity = v * 4;
        glow.material.opacity = v * 0.9;
        light.intensity = v * 1.2;
      },
    };
  }

  return { group, W, H, TOP, pads, led: ledApi, castellated };
}

// --- Parts --------------------------------------------------------------------------

function partModel(type, M, glow, color) {
  const g = new THREE.Group();
  const shadow = (m) => {
    m.castShadow = true;
    return m;
  };
  const api = { group: g, set() {}, input() {}, clickable: null, spin: 0 };
  const ledOn = (mat, halo, light, v) => {
    mat.emissiveIntensity = v * 2.6;
    if (halo) halo.material.opacity = v * 0.8;
    if (light) light.intensity = v * 2.4;
  };
  const indicator = (x, y, z, c = 0xff3355) => {
    const mat = new THREE.MeshStandardMaterial({ color: 0x220000, emissive: c, emissiveIntensity: 0 });
    const m = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.04, 0.05), mat);
    m.position.set(x, y, z);
    g.add(m);
    return mat;
  };
  switch (type) {
    case "led": {
      const lens = new THREE.MeshPhysicalMaterial({ color, emissive: color, emissiveIntensity: 0, roughness: 0.08, clearcoat: 1, transparent: true, opacity: 0.78 });
      const dome = shadow(new THREE.Mesh(new THREE.SphereGeometry(0.25, 32, 16, 0, Math.PI * 2, 0, Math.PI / 2), lens));
      dome.position.y = 0.62;
      const body = shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.25, 0.25, 0.42, 32), lens));
      body.position.y = 0.41;
      const flange = new THREE.Mesh(new THREE.CylinderGeometry(0.29, 0.29, 0.07, 32), lens);
      flange.position.y = 0.2;
      const legs = [-0.1, 0.1].map((x) => {
        const l = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.24, 8), M.tin);
        l.position.set(x, 0.06, 0);
        return l;
      });
      const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
      halo.scale.set(2, 2, 1);
      halo.position.y = 0.55;
      const light = new THREE.PointLight(color, 0, 3, 2);
      light.position.y = 0.7;
      g.add(dome, body, flange, ...legs, halo, light);
      api.set = (v) => ledOn(lens, halo, light, Math.max(0, Math.min(1, v / 100)));
      break;
    }
    case "relay": {
      g.add(shadow(new THREE.Mesh(roundedBox(0.9, 0.6, 0.06, 0.03, 0.006), M.pcbBlue)));
      const cube = shadow(new THREE.Mesh(roundedBox(0.55, 0.42, 0.42, 0.03, 0.01), new THREE.MeshPhysicalMaterial({ color: 0x1f5fd6, roughness: 0.3, clearcoat: 0.6 })));
      cube.position.set(-0.1, 0.06, 0);
      const term = shadow(new THREE.Mesh(roundedBox(0.2, 0.5, 0.2, 0.01, 0.005), new THREE.MeshStandardMaterial({ color: 0x2f7d4a, roughness: 0.5 })));
      term.position.set(0.32, 0.06, 0);
      g.add(cube, term);
      const ind = indicator(-0.35, 0.09, 0.22);
      api.set = (v) => {
        ind.emissiveIntensity = v > 0 ? 3 : 0;
      };
      break;
    }
    case "buzzer": {
      const body = shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 0.3, 40), M.epoxy));
      body.position.y = 0.15;
      const holeM = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.02, 20), M.hole);
      holeM.position.y = 0.305;
      const ring = new THREE.Mesh(new THREE.TorusGeometry(0.33, 0.012, 8, 40), new THREE.MeshStandardMaterial({ color: 0x222226 }));
      ring.rotation.x = Math.PI / 2;
      ring.position.y = 0.3;
      g.add(body, holeM, ring);
      const waves = new THREE.Mesh(new THREE.TorusGeometry(0.45, 0.01, 6, 40), new THREE.MeshBasicMaterial({ color: 0xf97316, transparent: true, opacity: 0 }));
      waves.rotation.x = Math.PI / 2;
      waves.position.y = 0.32;
      g.add(waves);
      api.set = (v) => {
        waves.material.opacity = v > 0 ? 0.8 : 0;
        api.spin = v > 0 ? 1 : 0;
      };
      api.tick = (t) => {
        if (api.spin) waves.scale.setScalar(1 + ((t / 300) % 1) * 0.6);
      };
      break;
    }
    case "servo": {
      const body = shadow(new THREE.Mesh(roundedBox(0.46, 0.92, 0.82, 0.03, 0.012), new THREE.MeshPhysicalMaterial({ color: 0x1d5be0, roughness: 0.35, clearcoat: 0.4 })));
      const ears = shadow(new THREE.Mesh(roundedBox(0.46, 1.32, 0.06, 0.02, 0.006), new THREE.MeshPhysicalMaterial({ color: 0x1d5be0, roughness: 0.35 })));
      ears.position.y = 0.62;
      const boss = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 0.1, 24), M.white);
      boss.position.set(0, 0.87, -0.22);
      const horn = new THREE.Group();
      const arm = shadow(new THREE.Mesh(roundedBox(0.12, 0.7, 0.05, 0.05, 0.01), M.white));
      arm.position.z = -0.25;
      horn.add(arm);
      horn.position.set(0, 0.92, -0.22);
      g.add(body, ears, boss, horn);
      let target = 0;
      api.set = (v) => {
        target = ((Math.max(0, Math.min(180, v)) - 90) * Math.PI) / 180;
      };
      api.tick = () => {
        horn.rotation.y += (target - horn.rotation.y) * 0.15;
        return Math.abs(target - horn.rotation.y) > 1e-3;
      };
      break;
    }
    case "motor": {
      const box = shadow(new THREE.Mesh(roundedBox(0.5, 0.9, 0.45, 0.04, 0.01), M.yellow));
      const can = shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.55, 32), M.steel));
      can.rotation.x = Math.PI / 2;
      can.position.set(0, 0.22, 0.7);
      const wheel = new THREE.Group();
      const tyre = shadow(new THREE.Mesh(new THREE.TorusGeometry(0.42, 0.12, 16, 40), M.rubber));
      const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 0.12, 32), M.yellow);
      hub.rotation.x = Math.PI / 2;
      for (let k = 0; k < 6; k += 1) {
        const spoke = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.6, 0.06), M.white);
        spoke.rotation.z = (k * Math.PI) / 6;
        wheel.add(spoke);
      }
      wheel.add(tyre, hub);
      wheel.rotation.y = Math.PI / 2;
      const axle = new THREE.Group();
      axle.position.set(0.45, 0.25, 0);
      axle.add(wheel);
      g.add(box, can, axle);
      let speed = 0;
      api.set = (v) => {
        speed = Math.max(-100, Math.min(100, v));
        api.spin = speed ? 1 : 0;
      };
      api.tick = () => {
        wheel.rotation.z -= speed * 0.004;
        return speed !== 0;
      };
      break;
    }
    case "button": {
      const base = shadow(new THREE.Mesh(roundedBox(0.62, 0.62, 0.2, 0.03, 0.01), M.black));
      const plate = new THREE.Mesh(roundedBox(0.6, 0.6, 0.02, 0.03, 0.005), M.steel);
      plate.position.y = 0.2;
      const cap = shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.19, 0.16, 40), new THREE.MeshPhysicalMaterial({ color: 0xf97316, roughness: 0.35, clearcoat: 0.5, emissive: 0xf97316, emissiveIntensity: 0.05 })));
      cap.position.y = 0.3;
      g.add(base, plate, cap);
      api.clickable = cap;
      api.input = (down) => {
        cap.position.y = down ? 0.25 : 0.3;
        cap.material.emissiveIntensity = down ? 0.6 : 0.05;
      };
      break;
    }
    case "pir": {
      g.add(shadow(new THREE.Mesh(roundedBox(0.8, 0.8, 0.06, 0.03, 0.006), M.pcbGreen)));
      const dome = shadow(new THREE.Mesh(new THREE.SphereGeometry(0.34, 32, 16, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.MeshPhysicalMaterial({ color: 0xf3f3ee, roughness: 0.6, transmission: 0, clearcoat: 0.3, emissive: 0xff6a1a, emissiveIntensity: 0 })));
      dome.position.y = 0.07;
      dome.scale.y = 0.9;
      g.add(dome);
      api.input = (v) => {
        dome.material.emissiveIntensity = v ? 0.5 : 0;
      };
      break;
    }
    case "potentiometer": {
      const body = shadow(new THREE.Mesh(roundedBox(0.62, 0.62, 0.22, 0.04, 0.012), M.blue));
      const bush = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 0.1, 24), M.steel);
      bush.position.y = 0.27;
      const dial = new THREE.Group();
      const shaft = shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.2, 0.28, 40), M.white));
      shaft.position.y = 0.46;
      const mark = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.012, 0.14), new THREE.MeshStandardMaterial({ color: 0xf97316 }));
      mark.position.set(0, 0.605, -0.08);
      dial.add(shaft, mark);
      g.add(body, bush, dial);
      api.input = (v, [lo, hi]) => {
        dial.rotation.y = -(((v - lo) / (hi - lo)) * 1.5 - 0.75) * Math.PI;
      };
      break;
    }
    case "light": {
      const disc = shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.08, 40), new THREE.MeshPhysicalMaterial({ color: 0xd6a35a, roughness: 0.3, clearcoat: 1 })));
      disc.position.y = 0.42;
      const track = canvasTexture(
        (c, w, h) => {
          c.fillStyle = "#d6a35a";
          c.fillRect(0, 0, w, h);
          c.strokeStyle = "#7a2b12";
          c.lineWidth = 10;
          c.beginPath();
          for (let k = 0; k < 6; k += 1) {
            const y = 30 + k * 18;
            c.moveTo(30, y);
            c.lineTo(98, y);
          }
          c.stroke();
        },
        128,
        160,
      );
      const face = new THREE.Mesh(new THREE.CircleGeometry(0.2, 40), new THREE.MeshStandardMaterial({ map: track, roughness: 0.4 }));
      face.rotation.x = -Math.PI / 2;
      face.position.y = 0.461;
      const legs = [-0.08, 0.08].map((x) => {
        const l = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.015, 0.4, 8), M.tin);
        l.position.set(x, 0.2, 0);
        return l;
      });
      const sun = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color: 0xfff2c4, transparent: true, opacity: 0.4, depthWrite: false, blending: THREE.AdditiveBlending }));
      sun.scale.set(1.4, 1.4, 1);
      sun.position.y = 0.8;
      g.add(disc, face, ...legs, sun);
      api.input = (v, [lo, hi]) => {
        sun.material.opacity = ((v - lo) / (hi - lo)) * 0.9;
      };
      break;
    }
    case "temperature": {
      const body = shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.16, 0.36, 32, 1, false, 0, Math.PI), M.epoxy));
      body.position.y = 0.45;
      const flat = new THREE.Mesh(new THREE.PlaneGeometry(0.32, 0.36), M.epoxy);
      flat.position.y = 0.45;
      const legs = [-0.09, 0, 0.09].map((x) => {
        const l = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.3, 8), M.tin);
        l.position.set(x, 0.12, 0);
        return l;
      });
      const heat = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color: 0xff5a2a, transparent: true, opacity: 0.2, depthWrite: false, blending: THREE.AdditiveBlending }));
      heat.scale.set(1.2, 1.2, 1);
      heat.position.y = 0.5;
      g.add(body, flat, ...legs, heat);
      api.input = (v, [lo, hi]) => {
        const t = (v - lo) / (hi - lo);
        heat.material.color.setHSL(0.6 - t * 0.6, 1, 0.55);
        heat.material.opacity = 0.25 + t * 0.5;
      };
      break;
    }
    case "distance": {
      g.add(shadow(new THREE.Mesh(roundedBox(1.0, 0.45, 0.06, 0.02, 0.006), M.pcbBlue)));
      for (const x of [-0.27, 0.27]) {
        const can = shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 0.3, 40, 1, true), M.steel));
        can.position.set(x, 0.21, 0);
        const mesh = new THREE.Mesh(new THREE.CircleGeometry(0.16, 40), new THREE.MeshStandardMaterial({ color: 0x1a1a1a, roughness: 0.9 }));
        mesh.rotation.x = -Math.PI / 2;
        mesh.position.set(x, 0.33, 0);
        g.add(can, mesh);
      }
      g.rotation.x = -0.25;
      const beam = new THREE.Mesh(new THREE.ConeGeometry(0.4, 1, 32, 1, true), new THREE.MeshBasicMaterial({ color: 0x2fd3ff, transparent: true, opacity: 0.12, side: THREE.DoubleSide, depthWrite: false }));
      beam.rotation.x = Math.PI;
      g.add(beam);
      api.input = (v, [lo, hi]) => {
        const len = 0.3 + ((v - lo) / (hi - lo)) * 2;
        beam.scale.set(1, len, 1);
        beam.position.y = 0.36 + len / 2;
      };
      break;
    }
    case "oled": {
      g.add(shadow(new THREE.Mesh(roundedBox(1.1, 1.0, 0.06, 0.03, 0.006), M.pcbBlue)));
      const bezel = shadow(new THREE.Mesh(roundedBox(1.0, 0.62, 0.05, 0.02, 0.006), M.epoxy));
      bezel.position.set(0, 0.06, -0.05);
      g.add(bezel);
      const canvas = document.createElement("canvas");
      canvas.width = 256;
      canvas.height = 128;
      const ctx = canvas.getContext("2d");
      const tex = new THREE.CanvasTexture(canvas);
      tex.colorSpace = THREE.SRGBColorSpace;
      tex.magFilter = THREE.NearestFilter;
      const screen = new THREE.Mesh(new THREE.PlaneGeometry(0.92, 0.46), new THREE.MeshBasicMaterial({ map: tex }));
      screen.rotation.x = -Math.PI / 2;
      screen.position.set(0, 0.111, -0.05);
      g.add(screen);
      for (let k = 0; k < 4; k += 1) {
        const hdr = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.04, 0.08), M.gold);
        hdr.position.set(-0.24 + k * 0.16, 0.07, 0.4);
        g.add(hdr);
      }
      const draw = (paint) => {
        ctx.fillStyle = "#020306";
        ctx.fillRect(0, 0, 256, 128);
        ctx.fillStyle = "#7fe9ff";
        paint();
        tex.needsUpdate = true;
      };
      draw(() => {});
      // data: { bitmap: Uint8Array(1024) } from the emulated SSD1306, or
      // { lines: string[8] } from the block simulator.
      api.display = (data) =>
        draw(() => {
          if (data.bitmap) {
            for (let page = 0; page < 8; page += 1)
              for (let x = 0; x < 128; x += 1) {
                const b = data.bitmap[page * 128 + x];
                for (let bit = 0; bit < 8; bit += 1) if (b & (1 << bit)) ctx.fillRect(x * 2, (page * 8 + bit) * 2, 2, 2);
              }
          } else {
            ctx.font = '600 15px "JetBrains Mono", ui-monospace, Menlo, monospace';
            ctx.textBaseline = "top";
            (data.lines || []).forEach((t, row) => t && ctx.fillText(t.slice(0, 16), 2, row * 16 + 1, 252));
          }
        });
      break;
    }
    case "imu": {
      const tilt = new THREE.Group();
      tilt.position.y = 0.2;
      tilt.add(shadow(new THREE.Mesh(roundedBox(0.8, 0.6, 0.06, 0.03, 0.006), new THREE.MeshStandardMaterial({ color: 0x5b2a9e, roughness: 0.5 }))));
      const chip = shadow(new THREE.Mesh(roundedBox(0.22, 0.22, 0.05, 0.01, 0.004), M.epoxy));
      chip.position.y = 0.06;
      tilt.add(chip);
      const arrow = new THREE.Mesh(new THREE.ConeGeometry(0.06, 0.18, 16), new THREE.MeshStandardMaterial({ color: 0xf97316, emissive: 0xf97316, emissiveIntensity: 0.4 }));
      arrow.rotation.x = -Math.PI / 2;
      arrow.position.set(0, 0.08, -0.22);
      tilt.add(arrow);
      const post = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.2, 12), M.steel);
      post.position.y = 0.1;
      g.add(post, tilt);
      api.input = (v) => {
        const { pitch = 0, roll = 0 } = v || {};
        tilt.rotation.x = (pitch * Math.PI) / 180;
        tilt.rotation.z = (-roll * Math.PI) / 180;
      };
      break;
    }
    case "neopixel": {
      const n = 8;
      g.add(shadow(new THREE.Mesh(roundedBox(0.32 * n + 0.1, 0.36, 0.03, 0.04, 0.005), M.black)));
      const mats = [];
      for (let k = 0; k < n; k += 1) {
        const body = new THREE.Mesh(roundedBox(0.2, 0.2, 0.06, 0.01, 0.004), M.white);
        body.position.set(-0.16 * (n - 1) + k * 0.32, 0.03, 0);
        const mat = new THREE.MeshStandardMaterial({ color: 0xf2f2f2, emissive: 0x000000, emissiveIntensity: 2.2 });
        const lens = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.07, 0.015, 24), mat);
        lens.position.set(body.position.x, 0.095, 0);
        g.add(body, lens);
        mats.push(mat);
      }
      g.rotation.y = Math.PI / 2;
      api.pixels = (colors) =>
        colors.forEach(([r, gg, b], k) => {
          if (mats[k]) mats[k].emissive.setRGB(r / 255, gg / 255, b / 255);
        });
      break;
    }
    default: {
      // Generic module: small PCB with a black IC and an indicator.
      g.add(shadow(new THREE.Mesh(roundedBox(0.7, 0.5, 0.06, 0.02, 0.006), M.pcbGreen)));
      const ic = shadow(new THREE.Mesh(roundedBox(0.3, 0.3, 0.08, 0.01, 0.006), M.epoxy));
      ic.position.y = 0.06;
      g.add(ic);
      const ind = indicator(0.25, 0.09, 0.15, 0x3cff9a);
      api.set = (v) => {
        ind.emissiveIntensity = v > 0 ? Math.min(3, (v / (type === "pwm_out" ? 100 : 1)) * 3) : 0;
      };
      api.input = (v, [lo, hi]) => {
        ind.emissiveIntensity = ((v - lo) / (hi - lo)) * 3;
      };
    }
  }
  return api;
}

// --- Scene ------------------------------------------------------------------------------

export function createBoard3D(container, { interactive = true, autoRotate = true, compact = false } = {}) {
  if (!webglAvailable()) return null;
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "low-power" });
  } catch {
    return null;
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.domElement.className = "board3d-canvas";
  renderer.domElement.setAttribute("aria-hidden", "true");
  container.append(renderer.domElement);

  const scene = new THREE.Scene();
  scene.environment = studioEnvironment(renderer);
  const camera = new THREE.PerspectiveCamera(26, 1, 0.1, 100);
  const glow = glowTexture();
  const M = materials();

  const key = new THREE.DirectionalLight(0xffffff, 1.6);
  key.position.set(3, 9, 4);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  Object.assign(key.shadow.camera, { left: -7, right: 7, top: 7, bottom: -7, near: 1, far: 25 });
  key.shadow.radius = 6;
  key.shadow.bias = -0.0005;
  scene.add(key);
  const rim = new THREE.DirectionalLight(0x9fe7ff, 0.7);
  rim.position.set(-5, 3, -6);
  scene.add(rim);

  const world = new THREE.Group();
  scene.add(world);
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.ShadowMaterial({ opacity: 0.55 }));
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = -0.6;
  ground.receiveShadow = true;
  world.add(ground);

  let board = null;
  let boardId = "";
  const parts = new THREE.Group();
  world.add(parts);
  const partApis = new Map(); // id -> api
  const clickables = [];
  let onPress = () => {};

  function disposeGroup(g) {
    g.traverse((o) => {
      o.geometry?.dispose();
    });
  }

  function setBoard(profile) {
    if (board && boardId === profile.id && !profile.custom) return;
    if (board) {
      world.remove(board.group);
      disposeGroup(board.group);
    }
    board = buildBoard(profile, M);
    boardId = profile.id;
    world.add(board.group);
  }

  function wire(pin, to, color) {
    const p = board?.pads.get(pin);
    if (!p?.top) return;
    const start = new THREE.Vector3(p.top.x, p.top.y + 0.02, p.top.z);
    const side = Math.sign(to.x - start.x) || p.side;
    const curve = new THREE.CatmullRomCurve3([
      start,
      new THREE.Vector3(start.x, start.y + 0.35, start.z),
      new THREE.Vector3((start.x + to.x) / 2, 0.7, (start.z + to.z) / 2),
      new THREE.Vector3(to.x - side * 0.5, 0.35, to.z),
      new THREE.Vector3(to.x - side * 0.4, 0.02, to.z),
    ]);
    const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, 64, 0.022, 10, false), new THREE.MeshPhysicalMaterial({ color, roughness: 0.4, clearcoat: 0.6 }));
    tube.castShadow = true;
    parts.add(tube);
    const tip = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.12, 12), M.tin);
    tip.position.copy(start);
    parts.add(tip);
  }

  // items: [{ id, type, pins: [pinNames], label, range }]
  function setScene(profile, items) {
    setBoard(profile);
    for (const c of [...parts.children]) {
      parts.remove(c);
      disposeGroup(c);
    }
    partApis.clear();
    clickables.length = 0;
    const PART_X = board.W / 2 + 1.25;
    const taken = { "-1": [], 1: [] };
    let ledIndex = 0;
    items.forEach((item, n) => {
      const first = board.pads.get(item.pins[0]);
      const side = first?.side ?? 1;
      let z = Math.max(-board.H / 2 + 0.4, Math.min(board.H / 2 - 0.4, first?.z ?? 0));
      let col = 0;
      while (taken[side].some((t) => t.col === col && Math.abs(t.z - z) < 1.15)) {
        z += 1.15;
        if (z > board.H / 2 + 0.6) {
          col += 1;
          z = -board.H / 2 + 0.4;
        }
      }
      taken[side].push({ z, col });
      const color = item.type === "led" ? LED_COLORS[ledIndex++ % LED_COLORS.length] : 0xffffff;
      const api = partModel(item.type, M, glow, color);
      const x = side * (PART_X + col * 1.4);
      api.group.position.set(x, 0, z);
      if (item.type === "servo" || item.type === "motor") api.group.rotation.y = side < 0 ? Math.PI : 0;
      parts.add(api.group);
      const tag = labelSprite(item.label);
      tag.position.set(x, -0.2, z + 0.62);
      parts.add(tag);
      item.pins.forEach((pin, k) => wire(pin, new THREE.Vector3(x, 0, z + (k - (item.pins.length - 1) / 2) * 0.18), WIRE_COLORS[(n + k) % WIRE_COLORS.length]));
      if (api.clickable) {
        api.clickable.userData.id = item.id;
        clickables.push(api.clickable);
      }
      api.range = item.range || [0, 1];
      partApis.set(item.id, api);
    });
    fit(items.length);
    requestRender();
  }

  const setOnboard = (v) => {
    board?.led.set(Math.max(0, Math.min(1, v)));
    requestRender();
  };
  function setPart(id, value) {
    partApis.get(id)?.set(value);
    requestRender();
  }
  function setDisplay(id, data) {
    partApis.get(id)?.display?.(data);
    requestRender();
  }
  function setPixels(id, colors) {
    partApis.get(id)?.pixels?.(colors);
    requestRender();
  }
  function setInput(id, value) {
    const api = partApis.get(id);
    api?.input(value, api.range);
    requestRender();
  }
  function resetLevels() {
    setOnboard(0);
    for (const api of partApis.values()) api.set(0);
  }

  // --- Camera and interaction -------------------------------------------------------
  const start = compact ? { yaw: -0.62, pitch: 0.62 } : { yaw: -0.4, pitch: 0.82 };
  const view = { yaw: start.yaw, pitch: start.pitch, dist: 12, targetYaw: start.yaw, targetPitch: start.pitch, targetDist: 12 };
  let lastInteract = 0;
  function fit(n = parts.children.length ? 1 : 0) {
    const span = board ? Math.max(board.H, board.W) : 5;
    view.targetDist = compact ? span * 3.5 : n ? span * 2.6 + 2 : span * 2.1;
  }
  function placeCamera() {
    const { yaw, pitch, dist } = view;
    camera.position.set(Math.sin(yaw) * Math.cos(pitch) * dist, Math.sin(pitch) * dist, Math.cos(yaw) * Math.cos(pitch) * dist);
    camera.lookAt(0, 0.1, 0);
  }
  const pointer = new THREE.Vector2();
  const ray = new THREE.Raycaster();
  let drag = null;
  let pressed = null;
  function hit(event) {
    const r = renderer.domElement.getBoundingClientRect();
    pointer.set(((event.clientX - r.left) / r.width) * 2 - 1, -((event.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(pointer, camera);
    return ray.intersectObjects(clickables, false)[0]?.object;
  }
  function press(cap, down) {
    const id = cap.userData.id;
    partApis.get(id)?.input(down);
    onPress(id, down);
    requestRender();
  }
  if (interactive) {
    const el = renderer.domElement;
    el.addEventListener("pointerdown", (e) => {
      lastInteract = performance.now();
      const cap = hit(e);
      el.setPointerCapture(e.pointerId);
      if (cap) {
        pressed = cap;
        press(cap, true);
        return;
      }
      drag = { x: e.clientX, y: e.clientY, yaw: view.targetYaw, pitch: view.targetPitch };
      el.classList.add("dragging");
    });
    el.addEventListener("pointermove", (e) => {
      if (drag) {
        view.targetYaw = drag.yaw - (e.clientX - drag.x) * 0.008;
        view.targetPitch = Math.max(0.2, Math.min(1.4, drag.pitch + (e.clientY - drag.y) * 0.006));
        lastInteract = performance.now();
        requestRender();
      } else el.classList.toggle("pointing", Boolean(hit(e)));
    });
    const end = () => {
      if (pressed) press(pressed, false);
      pressed = null;
      drag = null;
      el.classList.remove("dragging");
    };
    el.addEventListener("pointerup", end);
    el.addEventListener("pointercancel", end);
    el.addEventListener(
      "wheel",
      (e) => {
        e.preventDefault();
        view.targetDist = Math.max(5, Math.min(30, view.targetDist * (1 + Math.sign(e.deltaY) * 0.08)));
        lastInteract = performance.now();
        requestRender();
      },
      { passive: false },
    );
  }

  let raf = 0;
  let visible = true;
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  function resize() {
    const w = container.clientWidth || 1;
    const h = container.clientHeight || 1;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }
  function requestRender() {
    if (!raf && visible) raf = requestAnimationFrame(frame);
  }
  function frame(now) {
    raf = 0;
    if (autoRotate && now - lastInteract > 2500 && !reduced) view.targetYaw += 0.0018;
    const before = view.yaw + view.pitch + view.dist;
    view.yaw += (view.targetYaw - view.yaw) * 0.1;
    view.pitch += (view.targetPitch - view.pitch) * 0.1;
    view.dist += (view.targetDist - view.dist) * 0.1;
    let animating = Math.abs(view.yaw + view.pitch + view.dist - before) > 1e-4;
    for (const api of partApis.values()) if (api.tick?.(now) || api.spin) animating = true;
    if (compact && !reduced && board) board.group.position.y = Math.sin(now / 1600) * 0.05;
    placeCamera();
    renderer.render(scene, camera);
    if (visible && (animating || (autoRotate && !reduced))) raf = requestAnimationFrame(frame);
  }
  const ro = new ResizeObserver(() => {
    resize();
    requestRender();
  });
  ro.observe(container);
  const io = new IntersectionObserver((entries) => {
    visible = entries.some((e) => e.isIntersecting) && !document.hidden;
    if (visible) requestRender();
  });
  io.observe(container);
  const onVisibility = () => {
    visible = !document.hidden;
    if (visible) requestRender();
  };
  document.addEventListener("visibilitychange", onVisibility);
  resize();

  return {
    setScene,
    setOnboard,
    setPart,
    setInput,
    setDisplay,
    setPixels,
    resetLevels,
    onButton(cb) {
      onPress = cb;
    },
    start() {
      fit();
      view.dist = view.targetDist;
      placeCamera();
      requestRender();
    },
    dispose() {
      cancelAnimationFrame(raf);
      ro.disconnect();
      io.disconnect();
      document.removeEventListener("visibilitychange", onVisibility);
      renderer.dispose();
      renderer.domElement.remove();
    },
  };
}
