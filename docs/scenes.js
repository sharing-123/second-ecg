// Each instrument is a pure function of u in [0, 1), so every loop can be recorded frame by frame.
import * as THREE from 'three';

const TAU = Math.PI * 2, FLOOR = -3;
const V = (x, y, z = 0) => new THREE.Vector3(x, y, z);
const clamp = x => Math.min(1, Math.max(0, x));
export const ease = (u, a, b) => { const x = clamp((u - a) / (b - a)); return x * x * x * (x * (6 * x - 15) + 10); };
const mix = THREE.MathUtils.lerp, hash = (i, k = 0) => { const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x); };
const PEARL = new THREE.Color(0xe9ecf4), GOLD = new THREE.Color(0xe0ad52), RUBY = new THREE.Color(0xd01238);
const during = (a, b, w = 0.04) => u => ease(u, a, a + w) * (1 - ease(u, b - w, b));

const gold = o => new THREE.MeshPhysicalMaterial({ color: 0xd8a850, metalness: 1, roughness: 0.24, clearcoat: 0.6, clearcoatRoughness: 0.2, ...o });
const pearl = o => new THREE.MeshPhysicalMaterial({ color: 0xe8ecf6, roughness: 0.3, clearcoat: 1, clearcoatRoughness: 0.06, sheen: 0.4, ...o });
const red = o => new THREE.MeshPhysicalMaterial({ color: 0xb80a2a, roughness: 0.22, clearcoat: 1, emissive: 0x7a0318, emissiveIntensity: 0.5, ...o });
const bead = o => new THREE.MeshPhysicalMaterial({ roughness: 0.22, clearcoat: 1, clearcoatRoughness: 0.08, ...o });
// Real refraction. Whatever stands behind the glass is bent by it, and dispersion splits the light.
const glass = o => new THREE.MeshPhysicalMaterial({ color: 0xffffff, transmission: 1, roughness: 0.03, ior: 1.46, thickness: 0.5, dispersion: 4, attenuationColor: 0xcfdcff, attenuationDistance: 7, ...o });

function mesh(geometry, material, at, shadow = true) {
  const m = new THREE.Mesh(geometry, material);
  if (at) m.position.copy(at);
  m.castShadow = shadow; m.receiveShadow = shadow;
  return m;
}
const ring = (r, w, m = gold()) => mesh(new THREE.TorusGeometry(r, w, 18, 220), m);
const flat = (r, w, y, m) => { const x = ring(r, w, m); x.rotation.x = Math.PI / 2; x.position.y = y; return x; };
const rod = (r, h, m, at) => mesh(new THREE.CylinderGeometry(r, r, h, 36), m, at);
function many(count, geometry, material) {
  const it = new THREE.InstancedMesh(geometry, material, count), o = new THREE.Object3D();
  it.frustumCulled = false; it.castShadow = true;
  for (let i = 0; i < count; i++) it.setColorAt(i, PEARL);
  it.put = (i, p, s, c) => { o.position.copy(p); typeof s === 'number' ? o.scale.setScalar(Math.max(s, 1e-4)) : o.scale.copy(s); o.updateMatrix(); it.setMatrixAt(i, o.matrix); if (c) it.setColorAt(i, c); };
  it.done = () => { it.instanceMatrix.needsUpdate = true; it.instanceColor.needsUpdate = true; };
  return it;
}
function foot(g, r = 1.1, y = FLOOR) {
  const p = [[0, 0], [r, 0], [r, 0.08], [r * 0.94, 0.14], [r * 0.55, 0.2], [r * 0.3, 0.32], [0.12, 0.5], [0, 0.5]].map(([a, b]) => new THREE.Vector2(a, b));
  g.add(mesh(new THREE.LatheGeometry(p, 90), gold(), V(0, y)));
}
function arc(r0, r1, a0, a1, m, z = 0, depth = 0.08) {
  const s = new THREE.Shape(); s.absarc(0, 0, r1, a0, a1, false); s.absarc(0, 0, r0, a1, a0, true);
  return mesh(new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: true, bevelSize: 0.012, bevelThickness: 0.012, curveSegments: 90 }), m, V(0, 0, z));
}

const label = (text, at, cls = '', show = () => 1) => ({ text, at, cls, show });

// ------------------------------------------------ lead II of one person, recorded twice within two days
export function twice({ evidence }) {
  const g = new THREE.Group(), { traces, reads, age, hours_apart } = evidence.example, W = 7.4, STEPS = 1250;
  const tubes = traces.map((values, i) => {
    const y0 = i ? -1.25 : 1.15, mean = values.reduce((a, b) => a + b) / values.length;
    const points = values.map((v, k) => V((k / (values.length - 1) - 0.5) * W, y0 + (v - mean) * 1.25, 0));
    const curve = new THREE.CatmullRomCurve3(points, false, 'catmullrom', 0.2), geometry = new THREE.TubeGeometry(curve, STEPS, 0.034, 10);
    const tube = mesh(geometry, i ? gold({ emissive: 0x6b4308, emissiveIntensity: 0.55 }) : red({ emissiveIntensity: 0.95 })); g.add(tube);
    const ghost = mesh(new THREE.TubeGeometry(curve, STEPS, 0.012, 6), new THREE.MeshStandardMaterial({ color: 0x4a5c8c, roughness: 0.5, transparent: true, opacity: 0.55 }), null, false); g.add(ghost);
    const plate = mesh(new THREE.BoxGeometry(W + 0.7, 2.15, 0.07), glass({ thickness: 0.12, dispersion: 2, roughness: 0.32, specularIntensity: 0.25 }), V(0, y0 + 0.12, -0.34)); g.add(plate);
    for (const s of [-1, 1]) g.add(rod(0.05, 2.35, gold(), V(s * (W / 2 + 0.42), y0 + 0.12, -0.3)));
    const tip = mesh(new THREE.SphereGeometry(0.105, 32, 24), i ? gold({ emissive: 0xffb84a, emissiveIntensity: 1.6 }) : red({ emissiveIntensity: 3 })); g.add(tip);
    return { tube, tip, points, total: geometry.index.count };
  });
  for (const s of [-1, 1]) { g.add(rod(0.075, 5.6, gold(), V(s * (W / 2 + 0.42), -0.2, -0.3))); const f = new THREE.Group(); foot(f, 0.75); f.position.set(s * (W / 2 + 0.42), 0, -0.3); g.add(f); }
  const late = u => ease(u, 0.5, 0.58) * (1 - ease(u, 0.95, 1));
  const tags = [
    label(`reads ${Math.round(reads[0])} years`, V(-1.9, 2.62, 0.2), 'big ruby', late), label(`reads ${Math.round(reads[1])} years`, V(-1.9, -0.12, 0.2), 'big gold', late),
    label(`${hours_apart} hours later`, V(2.3, -0.12, 0.2), '', u => 1), label(`true age ${age}`, V(2.3, 2.62, 0.2), '', u => 1),
  ];
  return { group: g, tags, z: 14.4, mid: 0.05, small: 1.15, update(u) {
    const drawn = ease(u, 0.02, 0.5) * (1 - ease(u, 0.96, 1));
    tubes.forEach(({ tube, tip, points, total }) => { tube.geometry.setDrawRange(0, Math.floor(drawn * STEPS) * (total / STEPS)); tip.position.copy(points[Math.min(points.length - 1, Math.floor(drawn * (points.length - 1)))]); tip.scale.setScalar(1 + 0.18 * Math.sin(u * TAU * 6)); });
    g.rotation.y = Math.sin(u * TAU) * 0.16;
  } };
}

// ------------------------------------------------ 1,285 differences between two readings, one bead for each pair
export function spread({ evidence }) {
  const g = new THREE.Group(), seen = [...evidence.differences].sort((a, b) => Math.abs(a) - Math.abs(b)), limit = evidence.repeatability.ptbxl.rc[0], X = 4.1 / 32, base = -1.95, rows = 5;
  const bins = {}, places = seen.map((d, i) => { const k = Math.max(-32, Math.min(32, Math.round(d))), n = bins[k] = (bins[k] ?? -1) + 1; return { x: k * X, y: base + 0.075 + Math.floor(n / rows) * 0.128, z: (n % rows - (rows - 1) / 2) * 0.132, far: Math.abs(d) > 8, r: hash(i) }; });
  const it = many(seen.length, new THREE.SphereGeometry(0.063, 18, 14), bead()); g.add(it);
  g.add(mesh(new THREE.BoxGeometry(9, 0.09, 1.15), gold(), V(0, base - 0.05)), mesh(new THREE.BoxGeometry(8.6, 0.16, 0.92), pearl({ color: 0x1b2b57 }), V(0, base - 0.17)));
  for (const s of [-1, 1]) { const pane = mesh(new THREE.BoxGeometry(0.07, 3.5, 1.5), glass({ thickness: 0.2, dispersion: 6 }), V(s * limit * X, base + 1.75)); g.add(pane); for (const z of [-0.77, 0.77]) g.add(rod(0.028, 3.6, gold(), V(s * limit * X, base + 1.78, z))); g.add(mesh(new THREE.SphereGeometry(0.075, 24, 18), gold(), V(s * limit * X, base + 3.62, 0.77))); }
  const stem = new THREE.Group(); foot(stem, 1.3); stem.add(rod(0.11, 0.95, gold(), V(0, FLOOR + 0.6))); g.add(stem);
  const p = V(0, 0), c = new THREE.Color(), after = u => ease(u, 0.4, 0.48) * (1 - ease(u, 0.93, 0.98));
  const tags = [
    label('0', V(0, base - 0.55, 0.6)), label(`−${limit.toFixed(0)} years`, V(-limit * X, base + 4.0, 0.2), 'big gold'), label(`+${limit.toFixed(0)} years`, V(limit * X, base + 4.0, 0.2), 'big gold'),
    label('more than 8 apart', V(-3.15, base + 1.25, 0.4), 'ruby', after),
  ];
  return { group: g, tags, z: 13.4, mid: -0.35, small: 1.25, update(u) {
    const leave = ease(u, 0.93, 1);
    places.forEach(({ x, y, z, far, r }, i) => { const t = ease(u, r * 0.22, 0.16 + r * 0.26), hover = (1 - t) * (3.6 + r * 2.5), a = r * 40; it.put(i, p.set(x + (1 - t) * Math.sin(a) * 1.2, y + hover + leave * (4 + r * 3), z + (1 - t) * Math.cos(a) * 0.9), 0.15 + 0.85 * t * (1 - leave), c.copy(PEARL).lerp(far ? RUBY : PEARL, ease(u, 0.36, 0.46))); });
    it.done(); g.rotation.y = 0.2 + Math.sin(u * TAU) * 0.2;
  } };
}

// ------------------------------------------------ a hundred older labels, and those a second ECG gives back
export function reproduced({ evidence }) {
  const g = new THREE.Group(), kept = Math.round(100 * evidence.label.code[0]), halo = new THREE.Group(); halo.position.y = 1.0; g.add(halo);
  halo.add(flat(2.95, 0.045, 0.16, gold()), flat(2.95, 0.03, -0.16, gold()), flat(3.12, 0.02, 0, gold()));
  const core = mesh(new THREE.IcosahedronGeometry(0.72, 0), glass({ thickness: 1.2, dispersion: 9, ior: 1.7 }), V(0, 1.0)); g.add(core); const cage = ring(1.05, 0.022), cage2 = ring(1.18, 0.016); cage.position.y = cage2.position.y = 1; g.add(cage, cage2);
  const dish = [[0, 0], [1.6, 0.02], [2.3, 0.2], [2.62, 0.52], [2.66, 0.52], [2.36, 0.14], [1.62, -0.07], [0, -0.09]].map(([a, b]) => new THREE.Vector2(a, b)); const bowl = mesh(new THREE.LatheGeometry(dish, 140), pearl({ color: 0x1a2a58, side: THREE.DoubleSide })); bowl.position.y = -2.15; g.add(bowl, flat(2.64, 0.035, -1.63, gold())); foot(g, 1.2); g.add(rod(0.12, 0.6, gold(), V(0, -2.5)));
  const it = many(100, new THREE.SphereGeometry(0.1, 32, 24), bead({ clearcoat: 1, iridescence: 0.7 })); g.add(it);
  const order = [...Array(100).keys()].sort((a, b) => hash(a, 3) - hash(b, 3)), falls = new Set(order.slice(kept)); let m = 0;
  const lands = new Map([...falls].map(i => { const k = m++, r = 0.28 + 1.62 * Math.sqrt((k + 0.5) / (100 - kept)), a = k * 2.39996; return [i, V(Math.cos(a) * r, -2.02 + 0.045 * r * r, Math.sin(a) * r)]; }));
  const p = V(0, 0), q = V(0, 0), c = new THREE.Color(), after = u => ease(u, 0.56, 0.66) * (1 - ease(u, 0.93, 0.98));
  const tags = [label(`${kept} come back`, V(0, 2.35, 0.4), 'big gold', after), label(`${100 - kept} do not`, V(0, -0.95, 1.6), 'big ruby', after), label('100 ECGs called older', V(0, 2.35, 0.4), 'big', during(0.03, 0.4))];
  return { group: g, tags, z: 12.6, mid: -0.2, lift: 0.7, update(u) {
    const back = ease(u, 0.94, 1);
    for (let i = 0; i < 100; i++) { const a = i / 100 * TAU + u * TAU / 4, drop = falls.has(i) ? ease(u, 0.36 + hash(i) * 0.12, 0.5 + hash(i) * 0.14) * (1 - back) : 0; p.set(Math.cos(a) * 2.95, 1.0, Math.sin(a) * 2.95); if (falls.has(i)) { q.copy(lands.get(i)); p.lerp(q, drop); p.y += Math.sin(drop * Math.PI) * 0.7; } it.put(i, p, 1, falls.has(i) ? c.copy(PEARL).lerp(RUBY, drop) : c.copy(PEARL).lerp(GOLD, ease(u, 0.5, 0.62) * (1 - back))); }
    it.done(); core.rotation.set(u * TAU / 2, u * TAU, 0); cage.rotation.set(u * TAU, 0.6, 0); cage2.rotation.set(0.5, u * TAU, 0.4);
  } };
}

// ------------------------------------------------ six nested rings, each as wide as the error at that interval
export function time({ evidence }) {
  const g = new THREE.Group(), sd = evidence.within_sd, K = 0.4, y0 = 0.25, sphere = new THREE.Group(); sphere.position.y = y0; g.add(sphere);
  const tones = [red({ emissiveIntensity: 1.2 }), pearl(), pearl({ color: 0x9fb4ea }), pearl({ color: 0x5b7ad0 }), gold(), pearl({ color: 0x2c4596 })];
  const rings = sd.map((v, i) => { const r = new THREE.Group(), band = new THREE.Mesh(new THREE.CylinderGeometry(v * K, v * K, i ? 0.13 : 0.1, 200, 1, true), tones[i]); band.material.side = THREE.DoubleSide; band.castShadow = true; r.add(band); for (const s of [-1, 1]) { const e = ring(v * K, 0.016); e.rotation.x = Math.PI / 2; e.position.y = s * 0.065; r.add(e); } r.add(mesh(new THREE.SphereGeometry(0.075, 24, 18), gold(), V(v * K, 0))); sphere.add(r); return r; });
  sphere.add(mesh(new THREE.SphereGeometry(0.3, 64, 48), glass({ thickness: 0.6, dispersion: 8 }))); const axis = rod(0.022, 5.2, gold(), V(0, 0)); sphere.add(axis);
  g.add(arc(2.86, 2.98, Math.PI * 1.02, Math.PI * 1.98, gold(), -0.05, 0.1)); g.children.at(-1).position.y = y0; g.add(rod(0.1, 0.5, gold(), V(0, -2.72))); foot(g, 1.4);
  const names = ['within one recording', 'within an hour', '1 to 24 hours', '1 to 7 days', '8 to 30 days', '31 to 365 days'], w = 0.96 / 6;
  const tags = sd.flatMap((v, i) => { const show = during(0.02 + i * w, 0.02 + (i + 1) * w, 0.03); return [label(`± ${v.toFixed(1)} years`, V(0, 3.55, 0.2), i === 0 ? 'big ruby' : 'big gold', show), label(names[i], V(0, 3.12, 0.2), '', show)]; });
  return { group: g, tags, z: 13.2, mid: 0.1, update(u) { const at = (u - 0.02) / w; rings.forEach((r, i) => { const on = Math.max(0, 1 - Math.abs(at - i - 0.5) * 1.5); r.rotation.set(0.35 + i * 0.42 + Math.sin(u * TAU + i) * 0.35, 0, u * TAU * (i % 2 ? -1 : 1) + i); r.scale.setScalar(1 + 0.045 * on); }); sphere.rotation.y = u * TAU / 1; } };
}

// ------------------------------------------------ the frozen curve, with the PTB-XL readings it had never seen
export function chance({ evidence }) {
  const g = new THREE.Group(), { parameters: [a, b], zone, observed } = evidence.retest, X = x => (x - 10) * 0.158, Y = p => -2.1 + p * 4.4, P = x => 1 / (1 + Math.exp(-(a + b * x)));
  const curve = new THREE.CatmullRomCurve3([...Array(101)].map((_, i) => { const x = -15 + i * 0.5; return V(X(x), Y(P(x)), 0); }));
  g.add(mesh(new THREE.TubeGeometry(curve, 400, 0.055, 16), gold({ emissive: 0x4a2d05, emissiveIntensity: 0.4 })));
  const slab = mesh(new THREE.BoxGeometry(X(zone[1]) - X(zone[0]), 4.75, 0.9), glass({ thickness: 0.35, dispersion: 5, attenuationColor: 0x8ea8ff, attenuationDistance: 2.4 }), V((X(zone[0]) + X(zone[1])) / 2, 0.18, -0.55)); g.add(slab);
  for (const x of zone) for (const z of [-1.02, -0.08]) g.add(rod(0.03, 4.95, gold(), V(X(x), 0.2, z)));
  g.add(mesh(new THREE.BoxGeometry(8.5, 0.1, 1.7), gold(), V(0, -2.24, -0.4)), mesh(new THREE.BoxGeometry(8.1, 0.2, 1.4), pearl({ color: 0x1b2b57 }), V(0, -2.38, -0.4))); for (const x of [-3.2, 3.2]) { const f = new THREE.Group(); foot(f, 0.7); f.position.set(x, 0, -0.4); g.add(f); }
  for (const [x, p] of observed) { g.add(mesh(new THREE.SphereGeometry(0.115, 32, 24), red({ emissiveIntensity: 0.9 }), V(X(x), Y(p), 0.12))); g.add(rod(0.01, Math.max(0.02, Y(p) - Y(0) + 0.05), gold(), V(X(x), (Y(p) + Y(0)) / 2, 0.12))); }
  const ball = mesh(new THREE.SphereGeometry(0.2, 48, 32), bead({ color: 0xf4f6ff, iridescence: 1, iridescenceIOR: 1.6 })); g.add(ball);
  const stops = [8, 11.2, zone[1]], spans = [[0.12, 0.34], [0.4, 0.62], [0.68, 0.92]];
  const tags = stops.flatMap((x, i) => [label(`${(100 * P(x)).toFixed(0)}% chance`, V(X(x) - 1.75, Y(P(x)) + 0.68, 0.4), 'big gold pill', during(...spans[i])), label(`${x.toFixed(0)} years older`, V(X(x) - 1.75, Y(P(x)) + 0.16, 0.4), 'pill', during(...spans[i]))]);
  return { group: g, tags, z: 13.2, mid: -0.1, small: 1.2, update(u) { const x = -14 + (stops[0] + 14) * ease(u, 0, 0.14) + (stops[1] - stops[0]) * ease(u, 0.32, 0.42) + (stops[2] - stops[1]) * ease(u, 0.6, 0.7) + (34 - stops[2]) * ease(u, 0.9, 1); ball.position.set(X(x), Y(P(x)) + 0.22, 0.05); ball.scale.setScalar(ease(u, 0, 0.05) * (1 - ease(u, 0.96, 1)) + 0.001); ball.rotation.z = -x; g.rotation.y = -0.1 + Math.sin(u * TAU) * 0.14; } };
}

// ------------------------------------------------ standardized mortality as three ranks of organ pipes
export function risk({ evidence }) {
  const g = new THREE.Group(), curves = evidence.mortality.curves, ranks = [['both', RUBY, -1.05], ['one', GOLD, 0], ['neither', PEARL, 1.05]], n = 41, base = -2.0, H = 3.9 / 12;
  const it = many(n * 3, new THREE.CylinderGeometry(0.062, 0.062, 1, 28), new THREE.MeshPhysicalMaterial({ metalness: 0.55, roughness: 0.2, clearcoat: 1 })), caps = many(n * 3, new THREE.SphereGeometry(0.072, 22, 16), bead({ metalness: 0.4 })); g.add(it, caps);
  ranks.forEach(([, , z]) => g.add(mesh(new THREE.BoxGeometry(7.2, 0.08, 0.44), gold(), V(0, base - 0.04, z)))); g.add(mesh(new THREE.BoxGeometry(7.7, 0.34, 3.2), pearl({ color: 0x15234a }), V(0, base - 0.27))); g.add(mesh(new THREE.BoxGeometry(7.86, 0.05, 3.36), gold(), V(0, base - 0.45)));
  for (const x of [-3.2, 3.2]) { const f = new THREE.Group(); foot(f, 0.9); f.position.x = x; g.add(f); g.add(rod(0.1, 0.5, gold(), V(x, -2.68))); }
  const p = V(0, 0), s = V(1, 1, 1), after = u => ease(u, 0.52, 0.6) * (1 - ease(u, 0.93, 0.98)), last = k => curves[k].at(-1);
  const tags = [label(`both ECGs ${last('both').toFixed(1)}%`, V(1.6, base + last('both') * H + 0.55, -1.05), 'big ruby', after), label(`one ECG ${last('one').toFixed(1)}%`, V(3.95, base + last('one') * H + 0.45, 0), 'gold pill', after), label(`neither ${last('neither').toFixed(1)}%`, V(4.0, base + last('neither') * H * 0.55, 1.05), 'pill', after)];
  return { group: g, tags, z: 15.4, mid: -0.3, lift: 1.5, small: 1.2, update(u) {
    ranks.forEach(([k, colour, z], j) => { for (let i = 0; i < n; i++) { const t = ease(u, 0.02 + i / n * 0.36, 0.14 + i / n * 0.38) * (1 - ease(u, 0.95, 1)), h = Math.max(0.03, curves[k][i] * H * t), x = (i / (n - 1) - 0.5) * 6.8; s.set(1, h, 1); it.put(j * n + i, p.set(x, base + h / 2, z), s, colour); caps.put(j * n + i, p.set(x, base + h, z), 1, colour); } });
    it.done(); caps.done(); g.rotation.y = -0.34 + Math.sin(u * TAU) * 0.16;
  } };
}

// ------------------------------------------------ everybody in the mortality analysis, gathered into a heart
export function heart({ evidence }) {
  const g = new THREE.Group(), { patients, deaths } = evidence.mortality, inside = (x, y, z) => { const r = x * x + 2.25 * y * y + z * z - 1; return r * r * r - x * x * z ** 3 - 0.1125 * y * y * z ** 3; };
  const at = []; for (let i = 0; at.length < patients; i++) { const t = hash(i, 1) * 2 - 1, f = hash(i, 2) * TAU, q = Math.sqrt(1 - t * t), d = [q * Math.cos(f), q * Math.sin(f), t]; let lo = 0, hi = 1.6; for (let k = 0; k < 22; k++) { const m = (lo + hi) / 2; inside(d[0] * m, d[1] * m, d[2] * m) < 0 ? lo = m : hi = m; } const r = lo * (hash(i, 4) < 0.72 ? 1 - 0.035 * hash(i, 5) : Math.cbrt(hash(i, 6))); at.push(V(d[0] * r, d[2] * r, d[1] * r).multiplyScalar(2.15)); }
  const it = many(patients, new THREE.IcosahedronGeometry(0.021, 1), bead({ roughness: 0.3, emissive: 0x0a1230, emissiveIntensity: 0.6 })), hearth = new THREE.Group(); it.castShadow = false; hearth.position.y = 0.25; hearth.add(it); g.add(hearth);
  const o = V(0, 0), lost = i => i % Math.floor(patients / deaths) === 0 && i / Math.floor(patients / deaths) < deaths, c = new THREE.Color();
  at.forEach((p, i) => it.put(i, p, lost(i) ? 1.8 : 0.75 + 0.6 * hash(i, 7), lost(i) ? RUBY : c.copy(PEARL).lerp(GOLD, hash(i, 8) * 0.55))); it.done();
  const values = evidence.example.traces[1].slice(0, 500), mean = values.reduce((x, y) => x + y) / values.length, blend = values.map((v, k) => (v - mean) * Math.min(1, k / 20, (499 - k) / 20));
  const wave = blend.map((v, k) => { const a = k / 500 * TAU; return V(Math.cos(a) * 3.25, v * 0.75, Math.sin(a) * 3.25); }), orbit = mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(wave, true), 1500, 0.024, 8, true), gold({ emissive: 0x7a4c08, emissiveIntensity: 0.7 })), tilt = new THREE.Group(); tilt.position.y = 0.2; tilt.rotation.set(0.22, 0, 0.12); tilt.add(orbit); g.add(tilt);
  const rail = flat(3.62, 0.02, 0, gold()); tilt.add(rail); foot(g, 1.6); g.add(flat(1.9, 0.03, -2.92, gold()), flat(2.4, 0.02, -2.95, gold()));
  const beat = u => { const x = u * 4 % 1; return Math.exp(-(((x - 0.18) / 0.06) ** 2)) + 0.55 * Math.exp(-(((x - 0.42) / 0.08) ** 2)); };
  const tags = [label(`${patients.toLocaleString('en')} people`, V(-2.75, 3.0, 0.2), 'big gold'), label(`${deaths} deaths`, V(2.75, 3.0, 0.2), 'big ruby')];
  return { group: g, tags, z: 14, mid: -0.05, small: 1.2, update(u) { hearth.scale.setScalar(1 + 0.05 * beat(u)); hearth.rotation.y = Math.sin(u * TAU) * 0.6; orbit.rotation.y = -u * TAU; } };
}
