// Torre Aquila: the race line runs through its gate (s 1244..1256). The passage follows the barriers, the tower is built around it.
import { M, seq, lerp, frame, shape } from './castello_kit.js';
const { PI, sin, cos, hypot } = Math;
const X0 = 24, X1 = 35.6, Z0 = -1524.4, Z1 = -1512.1, BASE = 18.2, TOP = 37.9, SPRING = 14.45, RISE = 2.35; // world metres; road surface y 9.8 (west) .. 10.3 (east)
const STONE = '#c3b6a2', TONES = [STONE, '#bfb09b', '#b89c8a', '#c8bca9', '#b7a893', '#bd9f8c'], PLASTER = '#d9ccb4', RUBBLE = '#a89c8b';
// passage walls [x, north z, south z], at least .25 m outside the barriers; the two mouths and the middle rib are .3 m narrower
const WALLS = [[24.8, -1523.03, -1514.7], [27, -1522.45, -1514.25], [29.4, -1521.82, -1513.9], [30.2, -1521.72, -1513.82], [32.5, -1521.5, -1513.6], [34.8, -1521.4, -1513.47]];
const WEST = [-1522.78, -1514.96], RIB = [-1521.57, -1514.06], EAST = [-1521.13, -1513.71], K = 16, BAYS = [[0, 1], [1, 2], [3, 4], [4, 5]];

const section = (x, n, s, b) => { const c = (n + s) / 2, a = (s - n) / 2; return [[n, 7], [n, 10.6], [n, SPRING], ...seq(K - 1, i => { const t = PI * (i + 1) / K; return [c - a * cos(t), SPRING + b * sin(t)]; }), [s, SPRING], [s, 10.6], [s, 7]].map(([z, y]) => { const e = y > SPRING ? [(z - c) / (a * a), (y - SPRING) / (b * b)] : [Math.sign(z - c), 0], l = hypot(...e); return { p: [x, y, z], n: [0, -e[1] / l, -e[0] / l] }; }); };
// skin between two sections, facing into the passage
const loft = (m, A, B, ao0, ao1, i0 = 0, i1 = A.length - 1) => { let v = 0; for (let i = 0; i < i1; i++) { const a = A[i], b = B[i], c = B[i + 1], d = A[i + 1], h = hypot(d.p[1] - a.p[1], d.p[2] - a.p[2]); if (i >= i0) m.smoothQuad([a.p, b.p, c.p, d.p], [a.n, b.n, c.n, d.n], [[a.p[0], v], [b.p[0], v], [b.p[0], v + h], [a.p[0], v + h]], [ao0, ao1, ao1, ao0]); v += h; } };
// flat step between the narrow section I and the wide one O; east = faces +x
const step = (m, I, O, east) => { for (let i = 0; i + 1 < I.length; i++) { const q = [I[i].p, O[i].p, O[i + 1].p, I[i + 1].p]; m.quad(...(east ? q : q.reverse()), { ao: .6 }); } };

function passage(m) {
  const L = K + 4, inner = WALLS.map(([x, n, s]) => section(x, n, s, RISE + .37)), dark = [.62, .5, .45, .45, .5, .62], narrow = [[WEST, 24, 24.8], [RIB, 29.4, 30.2], [EAST, 34.8, 35.6]].map(([z, a, b]) => [section(a, ...z, RISE), section(b, ...z, RISE)]);
  m.with('ashlar', STONE, () => { narrow.forEach((q, i) => loft(m, ...q, [.95, .55, .7][i], [.7, .55, .95][i])); step(m, narrow[0][1], inner[0], true); step(m, narrow[1][0], inner[2], false); step(m, narrow[1][1], inner[3], true); step(m, narrow[2][0], inner[5], false); });
  for (const [i, j] of BAYS) { const q = [m, inner[i], inner[j], dark[i], dark[j]]; m.with('rubble', RUBBLE, () => { loft(...q, 0, 2); loft(...q, L - 2, L); }); m.with('plasterOld', '#cbbda4', () => loft(...q, 2, L - 2)); }
  if (m.lod) return;
  const wallZ = (x, k) => { let i = 0; while (i < WALLS.length - 2 && x > WALLS[i + 1][0]) i++; const p = WALLS[i], q = WALLS[i + 1]; return lerp(p[k], q[k], (x - p[0]) / (q[0] - p[0])); };
  const side = (k, a, b) => k === 1 ? frame([a, wallZ(a, 1)], [b, wallZ(b, 1)]) : frame([b, wallZ(b, 2)], [a, wallZ(a, 2)]); // k 1 = north wall (faces south), 2 = south wall
  for (const k of [1, 2]) {
    m.with('stone', STONE, () => { for (const [i, j] of BAYS) { const P = side(k, WALLS[i][0], WALLS[j][0]); m.sl(P, 0, SPRING - .16, P.L, SPRING, 0, .09, 'lr'); } });
    const G = side(k, 24.95, 28.4), n = 7; // gate leaves folded back against the wall
    m.with('wood', '#5a3d27', () => { for (let i = 0; i < n; i++) m.sl(G, G.L * i / n + .008, 9.95, G.L * (i + 1) / n - .008, 14.1, .02, .1, 'b'); }); m.with('metal', '#34302c', () => { for (const y of [10.6, 12, 13.4]) m.sl(G, 0, y, G.L * .96, y + .11, .1, .118, 'lr'); });
    for (const x of [28.75, 31, 33.8]) { const P = side(k, x - .2, x + .2), l = P.L / 2; m.with('metal', '#2e2b28', () => { m.sl(P, l - .06, 12.7, l + .06, 13.75, 0, .025); m.sl(P, l - .13, 13.42, l + .13, 13.47, .02, .19); m.sl(P, l - .09, 13.47, l + .09, 13.53, .04, .17); m.sl(P, l - .11, 12.98, l + .11, 13.02, .02, .18); for (const u of [-.115, .095]) for (const d of [.03, .16]) m.sl(P, l + u, 13.02, l + u + .02, 13.42, d, d + .02, 'tb'); }); m.with('paint', '#ffedc4', () => m.sl(P, l - .085, 13.03, l + .085, 13.4, .045, .165, 'b')); }
  }
}

// wall with the gate cut out of its foot; u0..u1 = opening
function gate(m, P, u0, u1) {
  const cx = (u0 + u1) / 2, rx = (u1 - u0) / 2, w = P.L, y0 = 7.2, arc = seq(K + 1, i => { const t = PI * i / K; return [cx - rx * cos(t), SPRING + RISE * sin(t)]; }), poly = y => m.poly([[0, y], [u0, y], ...arc, [u1, y], [w, y], [w, BASE], [0, BASE]].map(q => P(...q)));
  m.with('ashlar', RUBBLE, () => { if (m.lod) return poly(y0); const ao = p => Math.min(1, .55 + (p[1] - 9.7) * .35), yf = 11; m.quad(P(0, y0), P(u0, y0), P(u0, yf), P(0, yf), { ao }); m.quad(P(u1, y0), P(w, y0), P(w, yf), P(u1, yf), { ao }); poly(yf); });
  if (m.lod) return;
  m.with('stone', STONE, () => { m.arch(P, cx, SPRING, rx, RISE, .66, -.02, .07, { n: 21, hexes: TONES, joint: .014 }); for (let i = 0; i < 13; i++) { const y = 7.3 + i * .55, l = i % 2 ? .95 : .62; m.mat('stone', TONES[i * 5 % 6]); m.sl(P, u0 - l, y + .01, u0, y + .54, 0, .06, 'b'); m.sl(P, u1, y + .01, u1 + 1.57 - l, y + .54, 0, .06, 'b'); } });
}

// two trefoil lights behind a pointed frame
function twin(m, P, o) { const G = (u, y, d = 0) => P(u, y, d - .12), w = o.w / 2, q = [-1, 1].map(s => ({ x: o.x + s * w * .49, y: o.y, w: w * .8, h: 2.2, arch: 'trefoil', depth: .2, fill: 'leaded' })); m.with('stone', STONE, () => { m.poly([...shape(o)].reverse().map(e => G(...e)), q.map(t => shape(t).map(e => G(...e)))); q.forEach(t => m.hole(t, G)); m.at(...P(o.x, 0, .01), 0, () => m.column(0, 0, o.y, 1.4, .07, { seg: 8 })); }); }

export function aquila(lod = 0) {
  const m = new M(lod), nw = [X0, Z0], ne = [X1, Z0], se = [X1, Z1], sw = [X0, Z1], ring = [nw, ne, se, sw];
  passage(m); gate(m, frame(nw, sw), WEST[0] - Z0, WEST[1] - Z0); gate(m, frame(se, ne), Z1 - EAST[1], Z1 - EAST[0]);
  m.with('ashlar', RUBBLE, () => { m.W(ne, nw, 7.2, BASE, [], { yg: 11 }); m.W(sw, se, 7.2, BASE); });
  m.with('plasterOld', '#c3b496', () => { m.box(24.5, 7.2, Z1, 29.6, 16.9, -1511.2, { skip: 'bn' }); m.box(29.6, 7.2, Z1, 35.1, 20.8, -1511.2, { skip: 'bn' }); }); // closes the slit to the house built against the south side
  // upper storeys: plaster with corner stones, small grated windows, a gothic twin window, an open loggia under the roof
  const f = { w: .2, d: .06, hex: STONE }, small = (x, y = 20.3, w = .75, h = 1.15) => ({ x, y, w, h, depth: .45, grille: true, fill: 'dark', frame: f, sill: true }), gothic = x => ({ x, y: 25.1, w: 2.1, h: 3, arch: 'pointed', depth: .12, fill: 'none', frame: { w: .3, d: .08, hex: STONE, full: true } });
  const loggia = L => [-1, 0, 1].map(i => ({ x: L / 2 + i * 3.25, y: 33.1, w: 2.35, h: 3.25, arch: 'round', depth: .75, fill: 'dark', fillHex: '#2a2320', frame: { w: .26, d: .07, hex: STONE }, sill: { h: .2, d: .16, hex: STONE } }));
  for (const [a, b, ops] of [[nw, sw, L => [small(2.7), small(L - 2.7), gothic(L / 2)]], [se, ne, L => [small(2.7), small(L - 2.7), gothic(L / 2)]], [ne, nw, () => [small(7.4), small(8.1, 26, .9, 1.6)]], [sw, se, L => [small(3.4, 26, .9, 1.6), small(L - 3.4, 26, .9, 1.6)]]]) {
    const P = frame(a, b), o = [...ops(P.L), ...loggia(P.L)]; m.with('plasterOld', PLASTER, () => m.W(a, b, BASE, TOP, o, { eave: .8 })); if (lod) continue;
    o.filter(t => t.arch === 'pointed').forEach(t => twin(m, P, t));
  }
  const e = 1.05, ye = 37.72, ya = 41.05, ax = (X0 + X1) / 2, az = (Z0 + Z1) / 2, o = [[X0 - e, ye, Z0 - e], [X1 + e, ye, Z0 - e], [X1 + e, ye, Z1 + e], [X0 - e, ye, Z1 + e]], n = [ax, ya, az - .5], s = [ax, ya, az + .5], tile = '#a4785a', low = o.map(q => [q[0], q[1] - .2, q[2]]);
  m.with('coppi', tile, () => { m.poly([o[1], o[0], n]); m.poly([o[2], o[1], n, s]); m.poly([o[3], o[2], s]); m.poly([o[0], o[3], s, n]); });
  m.with('wood', '#4c3827', () => { for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; m.quad(low[j], low[i], o[i], o[j]); } m.poly(low, [], { ao: .55 }); });
  if (lod) return m;
  [[0, 1, 1, 0], [-1, 0, 0, 1], [0, -1, -1, 0], [1, 0, 0, -1]].forEach(([a, b, c, d], i) => m.quoins(ring[i], [c, d], [a, b], 7.3, TOP - .4, { h: .5, l: .95, s: .55, hexes: [STONE, '#bfb09b', '#c8bca9', '#b7a893'] }));
  m.with('stone', STONE, () => { for (const [y, k] of [[18.05, .16], [31.7, .2], [37.1, .24]]) m.sweep(ring, [[0, y], [k * .6, y + .07], [k * .6, y + .18], [k, y + .26], [k, y + .38], [0, y + .46]]); });
  for (const [a, b] of [[o[0], n], [o[1], n], [o[2], s], [o[3], s], [n, s]]) m.cap(a, b, .15);
  m.with('wood', '#54402e', () => { for (let i = 0; i < 4; i++) { const P = frame(ring[(i + 1) % 4], ring[i]), k = Math.round(P.L / .75); for (let j = 0; j <= k; j++) m.sl(P, P.L * j / k - .07, 37.34, P.L * j / k + .07, 37.52, 0, .95, 't'); } });
  m.with('metal', '#6d6a62', () => { m.lathe(ax, az, [[.09, ya - .1], [.07, ya + .5], [.2, ya + .62], [.24, ya + .78], [.16, ya + .95], [.035, ya + 1.05], [.03, ya + 2.6], [0, ya + 2.7]], 8); const v = [[ax, ya + 1.9, az], [ax + .9, ya + 2, az], [ax + .75, ya + 2.35, az], [ax, ya + 2.45, az]]; m.quad(...v); m.quad(...v.reverse()); });
  return m;
}
