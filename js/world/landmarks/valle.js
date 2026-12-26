// Castles and museum on the road from Rovereto to Trento. build({ lod }) -> [{ name, geometry, replaces, extra }]. Castel Beseno comes from the measured surface (tools/stage/castles.py), Castel Pietra and the dome of the MART are modelled here on measured corners and heights.
import * as THREE from 'three';
import { M, frame, seq, bays, up, unit } from './castello_kit.js';
const { hypot, PI, sin, cos, max, min, round } = Math;

let D = null; // measured solids
export async function prepare(load) { try { const [J, b] = await Promise.all([load('assets/landmarks.json'), load('assets/landmarks.bin', 'arrayBuffer')]); let o = 0; D = J.map(({ name, n }) => { const g = new THREE.BufferGeometry(), take = (T, k, m) => { const a = new T(b, o, k); o += k * m; return a; }; g.setAttribute('position', new THREE.BufferAttribute(take(Float32Array, n * 3, 4), 3)); g.setAttribute('normal', new THREE.BufferAttribute(take(Int8Array, n * 4, 1), 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(take(Float32Array, n * 2, 4), 2)); g.setAttribute('tint', new THREE.BufferAttribute(take(Uint8Array, n * 4, 1), 4, true)); g.setAttribute('layer', new THREE.BufferAttribute(take(Uint8Array, n, 1), 1)); o = (o + 3) & ~3; g.computeBoundingSphere(); g.computeBoundingBox(); return { name, g }; }); } catch (e) { console.warn('Measured landmarks missing', e); D = []; } }

const P = q => q.map(([a, b]) => [-2200 + a / 8, 14905 + b / 8]), WALL = '#cfc3ab', RUB = '#b3a893', TILE = '#9a6d50', ST = '#d3c9b6';
// roof over any convex plan: every corner leans on the nearer end of the ridge a-b
function hipRoof(m, ring, y, a, b, yr, over = .45) {
  const n = ring.length, c = ring.reduce((s, p) => [s[0] + p[0] / n, s[1] + p[1] / n], [0, 0]), k = ring.map(p => { const l = hypot(p[0] - c[0], p[1] - c[1]); return [p[0] + (p[0] - c[0]) / l * over, p[1] + (p[1] - c[1]) / l * over]; }), d = (p, q) => hypot(p[0] - q[0], p[1] - q[1]), end = k.map(p => d(p, a) < d(p, b) ? a : b), ye = y - .12;
  for (let i = 0; i < n; i++) { const p = k[i], q = k[(i + 1) % n], e = end[i], f = end[(i + 1) % n], A = [p[0], ye, p[1]], B = [q[0], ye, q[1]], E = [e[0], yr, e[1]], F = [f[0], yr, f[1]]; if (e === f) m.roof(up([A, B, E]), { hex: TILE }); else { m.roof(up([A, B, F]), { hex: TILE }); m.roof(up([A, F, E]), { hex: TILE }); } }
  m.cap([a[0], yr, a[1]], [b[0], yr, b[1]]);
}
// roof on one slope: height given at every corner
const lean = (m, ring, ys, over = .35) => { const n = ring.length, c = ring.reduce((s, p) => [s[0] + p[0] / n, s[1] + p[1] / n], [0, 0]); m.roof(up(ring.map((p, i) => { const l = hypot(p[0] - c[0], p[1] - c[1]); return [p[0] + (p[0] - c[0]) / l * over, ys[i], p[1] + (p[1] - c[1]) / l * over]; })), { hex: TILE }); };
const win = (x, y, w = .95, h = 1.45, o = {}) => ({ x, y, w, h, depth: .35, bars: [2, 2], frame: { w: .17, d: .05, hex: ST }, sill: true, ...o });
const slit = (x, y) => ({ x, y, w: .3, h: 1.1, depth: .4, fill: 'dark' });
// block of a wing: walls from y0 up to a height per corner, windows per side: rows = [[side, count, y, w, h]...]
function wing(m, ring, y0, ys, rows, yg = null, layer = ['plasterOld', WALL]) {
  const r = P(ring), a2 = r.reduce((s, p, i) => { const q = r[(i + 1) % r.length]; return s + p[0] * q[1] - q[0] * p[1]; }, 0), n = r.length; // clockwise on the map
  for (let i = 0; i < n; i++) { const j = (i + 1) % n, a = a2 > 0 ? r[j] : r[i], b = a2 > 0 ? r[i] : r[j], ya = a2 > 0 ? ys[j] : ys[i], yb = a2 > 0 ? ys[i] : ys[j], L = hypot(a[0] - b[0], a[1] - b[1]), ops = rows.filter(q => q[0] === i).flatMap(([, c, y, w, h]) => bays(.8, L - .8, c).map(x => h ? win(x, y, w, h) : slit(x, y))), lo = min(ya, yb); m.with(...layer, () => m.W(a, b, y0, lo, ops, { top: ya === yb ? null : [[0, ya], [L, yb]], yg: yg ?? y0 + 1.5, eave: ya === yb ? .5 : 0 })); }
  return r;
}
function pietra(lod) {
  const m = new M(lod), A = [[178, 300], [398, 171], [440, 243], [220, 370]], F = [[48, 481], [150, 490], [314, 656], [284, 702], [222, 690], [54, 540]], W = [[62, 480], [100, 402], [150, 334], [205, 338], [224, 372], [196, 398], [150, 490]];
  // north-west wing on the outer wall, 15 m above the ground: two rows of windows towards the road
  let r = wing(m, A, 9, [27.4, 27.4, 23.2, 23.2], [[0, 7, 18.2, .8, 1.2], [0, 7, 22.6, 1.05, 1.6], [0, 5, 13.6], [2, 5, 19.5, 1, 1.5], [3, 1, 19.6, 1, 1.5], [1, 1, 19.6, 1, 1.5]], 12.6); lean(m, r, [27.6, 27.6, 23.2, 23.2]);
  r = wing(m, W, 11, [28.6, 29.4, 29.4, 28.2, 27.6, 27.6, 28.2], [[0, 3, 24, 1, 1.5], [1, 3, 24, 1, 1.5], [0, 2, 19.4, .8, 1.2], [1, 2, 19.4, .8, 1.2], [1, 2, 15.5], [2, 2, 24, 1, 1.5], [5, 3, 22.5, 1, 1.5]], 14); lean(m, r, [28.7, 29.5, 29.5, 28.4, 27.8, 27.8, 28.3]);
  r = wing(m, F, 13, [29.9, 29.9, 29.6, 27.8, 27.8, 28.7], [[5, 2, 24.4, 1, 1.5], [4, 7, 24.4, 1.05, 1.6], [4, 7, 20.6, .8, 1.2], [3, 2, 23.5, 1, 1.5], [1, 6, 24.5, 1.05, 1.6], [1, 5, 20.6, .9, 1.4]], 18); lean(m, r, [30.1, 30.1, 29.8, 28, 28, 28.9]);
  // outer ward: low wall in front of the west wing
  m.with('rubble', RUB, () => { for (const [a, b] of [[[36, 520], [40, 400]], [[40, 400], [96, 302]], [[96, 302], [150, 330]]]) { const [p, q] = P([a, b]), f = frame(q, p); m.sl(f, 0, 9, f.L, 18.6, -.8, 0, ''); } });
  // houses on the north-east side
  r = wing(m, [[399, 172], [487, 152], [505, 213], [445, 250]], 9, [25.4, 25.4, 25.4, 25.4], [[0, 3, 21.4, 1, 1.5], [0, 3, 17, .8, 1.2], [1, 2, 21.4, 1, 1.5]], 12.6); hipRoof(m, r, 25.4, ...P([[432, 212], [470, 190]]), 28.2);
  r = wing(m, [[462, 270], [528, 215], [566, 238], [582, 330], [492, 350]], 10, [22.6, 22.6, 22.6, 22.6, 22.6], [[3, 3, 19.2, .95, 1.4], [0, 3, 19.2, .95, 1.4]], 14); hipRoof(m, r, 22.6, ...P([[506, 282], [548, 285]]), 25.6);
  r = wing(m, [[530, 213], [628, 207], [668, 330], [592, 388], [566, 300]], 10, [25.6, 25.6, 25.6, 25.6, 25.6], [[0, 4, 21.4, 1, 1.5], [0, 4, 17.2, .8, 1.2], [1, 5, 21.4, 1, 1.5]], 13.4); hipRoof(m, r, 25.6, ...P([[590, 258], [622, 330]]), 29.2);
  // curtain wall up the rock to the round tower, with battlements
  const wall = (a, b, t0, t1, y0, th = 1.1, merl = true) => { const [p, q] = P([a, b]), f = frame(p, q), L = f.L, k = max(1, round(L / 6)); m.with('rubble', RUB, () => { for (let i = 0; i < k; i++) { const u = L * i / k, v = L * (i + 1) / k, y = t0 + (t1 - t0) * (i + .5) / k; m.sl(f, u, y0, v, y, -th, 0, ''); if (merl && !lod) for (let x = u + .5; x + .9 < v; x += 1.9) m.sl(f, x, y, x + .95, y + 1.05, -.45, 0, 'b'); } }); };
  wall([628, 207], [672, 330], 20.5, 23.5, 10); wall([672, 330], [716, 464], 23.5, 27.5, 13); wall([716, 464], [762, 476], 28, 33, 20); wall([640, 512], [752, 474], 31, 34.5, 22);
  const [t] = P([[792, 491]]); m.with('rubble', RUB, () => m.lathe(t[0], t[1], [[5.1, 22], [4.6, 29], [4.45, 35.4], [4.75, 35.9], [4.75, 37]], lod ? 10 : 26)); m.with('ashlar', '#bdb29d', () => m.lathe(t[0], t[1], [[4.75, 37], [4.0, 37.02], [4.0, 35.6], [.01, 35.6]], lod ? 10 : 26)); if (!lod) m.with('rubble', RUB, () => { for (let i = 0; i < 12; i++) m.at(t[0], 0, t[1], i * PI / 6, () => m.box(-.55, 37, -4.75, .55, 38, -4.2, { skip: 'b' })); }); if (!lod) m.with('plaster', '#1a1714', () => { for (let i = 0; i < 6; i++) m.at(t[0], 0, t[1], i * PI / 3 + .4, () => m.box(-.2, 31, -4.72, .2, 32.4, -4.5, { skip: 'bt' })); });
  // round bastion below the keep and the court wall
  r = P([[352, 392], [388, 380], [425, 384], [444, 440], [404, 548], [360, 542], [320, 520], [336, 450]]); m.with('rubble', RUB, () => m.prism(r, 14, 26.2, { top: false })); m.with('ashlar', '#a9a08a', () => m.poly(up(r.map(p => [p[0], 26.2, p[1]]))));
  // the keep on its boulder: tall block with three rows of windows, and the tower-like front
  r = wing(m, [[497, 452], [630, 472], [622, 560], [588, 594], [470, 662], [414, 650], [398, 556]], 22, seq(7, () => 43), [[1, 3, 38.4, 1.1, 1.8], [2, 2, 38.4, 1.1, 1.8], [3, 5, 38.4, 1.1, 1.8], [3, 5, 34, .9, 1.4], [4, 2, 38.4, 1.1, 1.8], [4, 2, 34, .9, 1.4], [5, 4, 38.4, 1.1, 1.8], [5, 4, 34, .9, 1.4], [5, 3, 29.4, .7, 1.1], [0, 5, 38.4, 1.1, 1.8], [0, 5, 34, .9, 1.4]], 27, ['plasterOld', '#c9bda5']); hipRoof(m, r, 43, ...P([[462, 602], [566, 520]]), 49.2);
  r = wing(m, [[418, 431], [500, 437], [496, 546], [404, 548]], 20, [44.4, 44.4, 44.4, 44.4], [[0, 3, 39.6, 1.1, 1.8], [0, 3, 35, .9, 1.4], [0, 2, 30, .7, 1.1], [3, 4, 39.6, 1.1, 1.8], [3, 4, 35, .9, 1.4], [3, 3, 30, .7, 1.1], [1, 3, 39.6, 1.1, 1.8]], 26.5, ['plasterOld', '#cdc1a9']); hipRoof(m, r, 44.4, ...P([[455, 468], [450, 512]]), 47.6);
  r = wing(m, [[326, 662], [398, 610], [414, 650], [440, 674], [374, 724], [338, 712]], 20, seq(6, () => 34.6), [[0, 3, 30.6, .95, 1.4], [5, 2, 30.6, .95, 1.4], [4, 1, 30.6, .95, 1.4], [3, 3, 30.6, .95, 1.4]], 26); hipRoof(m, r, 34.6, ...P([[362, 682], [398, 656]]), 37.4);
  for (const [a, b, y] of [[520, 560, 49.4], [452, 620, 48.6], [300, 236, 27.6], [130, 380, 30.6], [180, 580, 30.8]]) { const [c] = P([[a, b]]); m.chimney(c[0], c[1], y - 2.4, y + .5, .9, .7); }
  return m;
}
// Glass dome over the round court of the MART: 40 m across, 32 steel ribs, open eye in the middle
function dome(lod) {
  const m = new M(lod), X = -5878, Z = 18195, n = lod ? 16 : 32, prof = seq(lod ? 4 : 8, i => { const t = i / (lod ? 3 : 7); return [20.3 - 17.6 * t, 25.6 + 5.0 * sin(t * PI / 2)]; }), at = (r, y, a) => [X + sin(a) * r, y, Z - cos(a) * r];
  m.with('ashlar', '#d3c29b', () => m.lathe(X, Z, [[20.4, 7], [20.4, 25.2]], n)); m.with('metal', '#aab0b2', () => m.lathe(X, Z, [[20.9, 25.1], [20.9, 25.7], [20.2, 25.8]], n)); m.with('glass', '#5d7280', () => m.lathe(X, Z, prof, n));
  if (!lod) m.with('metal', '#c3c8ca', () => { for (let i = 0; i < n; i++) m.tube(prof.map(([r, y]) => at(r, y + .12, i * 2 * PI / n)), .09, 4, { cap: false }); for (const k of [1, 3, 5, 7]) m.tube(seq(n + 1, i => at(prof[k][0], prof[k][1] + .12, i * 2 * PI / n)), .07, 4, { cap: false }); });
  return m;
}
export function build({ lod = 0 } = {}) { const L = (D ?? []).map(({ name, g }) => ({ name, geometry: g, replaces: [42768961], extra: null })); for (const [name, fn, replaces] of [['Castel Pietra', pietra, [-6308877]], ['MART dome', dome, []]]) { const m = fn(lod); L.push({ name, geometry: m.build(), replaces, extra: null }); } return L; }
