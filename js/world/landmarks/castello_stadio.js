// Stadio Briamasco (two covered stands, open terrace, four floodlight masts) and the lower station of the Funivia Trento-Sardagna.
import { M, seq, bays, lerp, frame, local, up } from './castello_kit.js';
import { beam, rod, slab } from './castello_albere.js';
const { max, min, round, hypot, ceil, floor } = Math;
const CONC = '#aba79f', BLUE = '#2f5597', YELLOW = '#e0b93a', STEEL = '#8d9396';

// Painted capitals on a wall: strokes on a 4 x 6 grid, two digits per point; u = middle of the line, y = its foot, h = height
const GLYPH = { A: '002640 1232', B: '00063645443303 3342413000', C: '4536160501103041', D: '00062644422000', E: '40000646 0333', F: '000646 0333', G: '45361605011030414323', I: '2026', M: '0006234640', N: '00064046', O: '100105163645413010', R: '00063645443303 2340', S: '453616050413334241301001', T: '2026 0646', U: '060110304146', V: '062046', '-': '1333' };
function letters(m, P, text, u, y, h, hex) {
  if (m.lod) return; const k = h / 6, w = h * .085, W = c => c === ' ' ? 2.4 : c === 'I' ? 2.2 : 5.6; let x = u - ([...text].reduce((s, c) => s + W(c), 0) - 1.6) * k / 2;
  m.with('paint', hex, () => { for (const c of text) { for (const line of (GLYPH[c] ?? '').split(' ')) for (let i = 0; i + 3 < line.length; i += 2) { const o = c === 'I' ? -2 : 0, [a, b, d, e] = [0, 1, 2, 3].map(j => +line[i + j] * k), l = hypot(d - a, e - b), s = (d - a) / l * w, t = (e - b) / l * w, Q = (px, py) => P(x + o * k + px, y + py, .035); m.quad(Q(a - s + t, b - t - s), Q(d + s + t, e + t - s), Q(d + s - t, e + t + s), Q(a - s - t, b - t + s)); } x += W(c) * k; } });
}
// Raked rows in a stand frame q(a along, b towards the pitch): row k has its front edge at b0 - k d and tread height y0 + k r; from(b)..to(b) = extent
function rake(m, q, { b0, y0, d, r, n, from, to, sign = 1, seats = true, aisle = 9, yb = -1 }) {
  const V = (a, b, y) => q(a, b * sign, y), f = sign > 0 ? (a, b, c, e) => m.quad(a, b, c, e) : (a, b, c, e) => m.quad(b, a, e, c);
  for (let k = 0; k < n; k++) {
    const b = b0 - k * d, y = y0 + k * r, a0 = from(b), a1 = to(b), yl = k ? y - r : yb, e = b - d;
    m.with('concrete', CONC, () => { f(V(a0, b, yl), V(a1, b, yl), V(a1, b, y), V(a0, b, y)); f(V(a0, b, y), V(a1, b, y), V(a1, e, y), V(a0, e, y)); f(V(a0, e, yb), V(a0, b, yb), V(a0, b, y), V(a0, e, y)); f(V(a1, b, yb), V(a1, e, yb), V(a1, e, y), V(a1, b, y)); if (k === n - 1 || from(b - d) > a0 + .1 || to(b - d) < a1 - .1) f(V(a1, e, yb), V(a0, e, yb), V(a0, e, y), V(a1, e, y)); });
    if (!seats) continue; if (m.lod) { m.with('plaster', k % 5 === 2 ? YELLOW : BLUE, () => f(V(a0 + .5, e + .3, y + .05), V(a1 - .5, e + .3, y + .05), V(a1 - .5, e + .15, y + .42), V(a0 + .5, e + .15, y + .42))); continue; }
    for (let a = ceil((a0 + .3) / .52) * .52; a < a1 - .5; a += .52) { const c = ((a % aisle) + aisle) % aisle; if (c < 1.2) continue; const s = .22, z = e + .12, hx = (floor(a / aisle) + 40 + (k > n * .55 ? 1 : 0)) % 3 ? BLUE : YELLOW; m.mat('paint', hx); f(V(a - s, z + .42, y + .4), V(a + s, z + .42, y + .4), V(a + s, z + .06, y + .37), V(a - s, z + .06, y + .37)); f(V(a - s, z + .06, y + .37), V(a + s, z + .06, y + .37), V(a + s, z, y + .74), V(a - s, z, y + .74)); f(V(a + s, z - .03, y + .3), V(a - s, z - .03, y + .3), V(a - s, z, y + .74), V(a + s, z, y + .74)); f(V(a - s, z - .03, y + .3), V(a + s, z - .03, y + .3), V(a + s, z + .42, y + .4), V(a - s, z + .42, y + .4)); }
  }
}
// roof on steel cantilever trusses; b1 = pitch side edge, bb = back edge, heights there, posts at b = pb
function canopy(m, q, a0, a1, bb, b1, yb, y1, pb, n, hex, sign = 1, foot = -1) {
  const Y = b => lerp(yb, y1, (b - bb) / (b1 - bb)), V = (a, b, y) => q(a, b * sign, y);
  slab(m, [V(a0, b1, y1), V(a1, b1, y1), V(a1, bb, yb), V(a0, bb, yb)], { hex, th: .22, edge: BLUE, soffit: '#a4a9a9' }); if (m.lod) return;
  m.with('metal', BLUE, () => { const P = sign > 0 ? frame(V(a0, b1), V(a1, b1)) : frame(V(a1, b1), V(a0, b1)); m.sl(P, 0, y1 - .55, P.L, y1 + .06, -.02, .12, '+'); });
  for (let i = 0; i <= n; i++) { const a = lerp(a0 + .4, a1 - .4, i / n), top = b => V(a, b, Y(b) - .45), low = b => V(a, b, Y(b) - lerp(.62, 1.75, 1 - Math.abs(b - pb[0]) / max(b1 - pb[0], pb[0] - bb) * (b > pb[0] ? 1 : .4))), bs = seq(9, j => lerp(bb + .2, b1 - .3, j / 8));
    m.with('metal', STEEL, () => { beam(m, top(bs[0]), top(bs[8]), .16, .2, 2); for (let j = 0; j < 8; j++) { beam(m, low(bs[j]), low(bs[j + 1]), .13, .13, j % 7 ? true : 2); rod(m, j % 2 ? low(bs[j]) : top(bs[j]), j % 2 ? top(bs[j + 1]) : low(bs[j + 1]), .1); } }); m.with('concrete', CONC, () => { for (const b of pb) { const p = V(a, b, 0), h = Y(b) - .5; m.with('concrete', CONC, () => m.box(p[0] - .24, foot, p[2] - .24, p[0] + .24, h, p[2] + .24, { skip: 'tb' })); } }); }
  m.with('metal', STEEL, () => { for (let j = 1; j < 8; j++) { const b = lerp(bb, b1, j / 8); beam(m, V(a0, b, Y(b) - .38), V(a1, b, Y(b) - .38), .1, .14, true); } });
}
const rail = (m, a, b, h = 1.05, step = 2) => { if (m.lod) return; const L = hypot(b[0] - a[0], b[2] - a[2]), n = max(1, round(L / step)), at = (t, y) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t) + y, lerp(a[2], b[2], t)]; m.with('metal', STEEL, () => { for (const y of [h * .5, h]) beam(m, at(0, y), at(1, y), .05, .05, true); for (let i = 0; i <= n; i++) rod(m, at(i / n, 0), at(i / n, h), .06); }); };

export function stadio(lod = 0) {
  const m = new M(lod), N = local(-1005.5, -894.875, -41.2), S = local(-936.375, -805.5, -41.2);
  // main stand (north-west of the pitch): rows run past the roof at both ends
  rake(m, N, { b0: 8.6, y0: .7, d: .8, r: .5, n: 13, from: b => max(-40, min(-26, -26 - (b + 4.5) * 1.72)), to: b => min(45.5, max(26, 26 + (b + 5) * 1.72)) });
  canopy(m, N, -25, 25, -10.2, 9.4, 10.75, 13.9, [-3.2, -9], 8, '#6d7172');
  { const a = N(25, -9.3), b = N(-25, -9.3), P = frame(a, b), L = P.L, ops = []; for (const [i, u] of bays(0, L, 8).entries()) { if (i !== 3 && i !== 4) ops.push({ x: u - 1.4, y: 3.9, w: 2.1, h: 1.2, depth: .15, bars: [2, 1], barHex: '#6a7074' }, { x: u + 1.4, y: 3.9, w: 2.1, h: 1.2, depth: .15, bars: [2, 1], barHex: '#6a7074' }); ops.push(i % 3 === 1 ? { x: u, y: .85, w: 2.2, h: 2.3, depth: .2, fill: 'door', fillHex: BLUE, foot: true } : { x: u, y: 2.1, w: 3.6, h: .8, depth: .15, bars: [4, 1], barHex: '#6a7074' }); }
    m.with('plaster', '#cfc8b8', () => m.W(a, b, -1.6, 7.6, ops, { yg: .85 })); m.with('concrete', '#8f8b84', () => m.sl(P, .03, 5.2, L - .03, 7.6, -.2, 0, 'ftb+')); for (const [hex, y0, y1] of [[BLUE, 5.75, 6.35], [YELLOW, 6.35, 6.6]]) m.with('paint', hex, () => lod ? m.quad(P(0, y0, .03), P(L, y0, .03), P(L, y1, .03), P(0, y1, .03)) : m.sl(P, 0, y0, L, y1, 0, .05)); if (!lod) { m.with('concrete', CONC, () => { for (let i = 0; i <= 8; i++) m.sl(P, L * i / 8 - .22, -1.6, L * i / 8 + .22, 10.2, -.23, .28, 'b+'); m.sl(P, 0, 3.3, L, 3.62, 0, .16); m.sl(P, 0, 7.4, L, 7.75, -.26, .2, '+'); }); rail(m, P(0, 7.75, 0), P(L, 7.75, 0), 1.05, 3); for (const i of [1, 5]) { letters(m, P, 'STADIO', L * (i + .5) / 8, 6.72, .6, BLUE); letters(m, P, 'BRIAMASCO', L * (i + 1.5) / 8, 6.72, .6, BLUE); } }
    for (const [u, v] of [[-25, 1], [25, 0]]) { const c = N(u, -9.3), d = N(u, -1.7), W = v ? [c, d] : [d, c]; m.with('plaster', '#cfc8b8', () => m.W(...W, -1.6, 6.75, [], { yg: .85 })); } m.with('concrete', CONC, () => m.quad(N(-25, -1.7, 6.75), N(25, -1.7, 6.75), N(25, -9.3, 6.75), N(-25, -9.3, 6.75)));
    const T = [N(2.9, -9), N(2.9, -14.5), N(-3.1, -14.5), N(-3.1, -9)]; m.with('concrete', '#b9b4aa', () => { for (let i = 0; i < 3; i++) m.W(T[i], T[i + 1], -1.6, 9.9, i === 1 ? [{ x: 3, y: .85, w: 1.8, h: 2.4, depth: .25, fill: 'door', fillHex: BLUE, foot: true }, { x: 3, y: 4.4, w: 1, h: 4.4, depth: .2, bars: [1, 5], barHex: '#6a7074' }] : [], { yg: .85 }); m.W(T[3], T[0], 6.8, 9.9); }); slab(m, [N(3.3, -8.9, 10.4), N(3.3, -14.9, 9.9), N(-3.5, -14.9, 9.9), N(-3.5, -8.9, 10.4)], { hex: '#6d7172', th: .25 }); }
  rail(m, N(-40, 8.75, .5), N(45.5, 8.75, .5), 1.1, 2.6);
  // smaller stand opposite, open metal terrace beside it
  rake(m, S, { b0: 6.8, y0: 1.2, d: 1, r: .5, n: 11, from: () => -18.6, to: () => 18.6, sign: -1 });
  canopy(m, S, -19.3, 19.3, -6.6, 6.9, 9.15, 11.4, [-5.2], 6, '#a3a7a5', -1);
  { const a = S(-19, 5.2), b = S(19, 5.2), P = frame(a, b), L = P.L; m.with('concrete', '#b9b4aa', () => { m.W(a, b, -2, 7.6, lod ? [] : bays(0, L, 6).map(x => ({ x, y: .3, w: 2.4, h: 2.4, depth: .3, fill: 'dark', foot: true })), { yg: .3 }); m.sl(P, 0, 5.8, L, 7.6, -.2, 0, 'fb+'); m.W(S(-18.6, -4.2), a, -2, 6.6, [], { top: [[0, 1.5], [9.41, 6.6]] }); m.W(b, S(18.6, -4.2), -2, 6.6, [], { top: [[0, 6.6], [9.41, 1.5]] }); }); if (!lod) m.with('paint', BLUE, () => m.sl(P, 0, 5.4, L, 6.1, 0, .05)); }
  rake(m, S, { b0: 7, y0: 1.1, d: 1, r: .55, n: 11, from: () => 24, to: () => 66, sign: -1, aisle: 7, yb: -1 }); rail(m, S(24, 4, 6.6), S(66, 4, 6.6), 1.1, 2.4); rail(m, S(24, -7.1, .9), S(66, -7.1, .9), 1.1, 2.6);
  { const c = [S(50.6, 4.6), S(53.6, 4.6), S(53.6, 7.6), S(50.6, 7.6)]; m.with('plaster', '#d2d4d0', () => { for (let i = 0; i < 4; i++) m.W(c[(i + 1) % 4], c[i], i ? 6 : 6.4, 9, i ? [] : [{ x: 1.5, y: 7.3, w: 2.3, h: 1.1, depth: .1 }]); }); slab(m, c.map(p => [p[0], 9.2, p[1]]), { hex: '#8a8e90', th: .2 }); if (!lod) m.with('metal', STEEL, () => { for (const p of c) beam(m, [p[0], -.5, p[1]], [p[0], 6.2, p[1]], .14, .14, true); }); }
  return m;
}

// four lattice masts, each with a tilted rack of lamps aimed at the pitch; w = rack width
export function fari(lod = 0) {
  const m = new M(lod), C = [-966, -856];
  for (const [x, z, h, w, g] of [[-1034.6, -858, 28.6, 4, .5], [-959.3, -922.3, 28.4, 4.4, .4], [-897, -853.2, 28.6, 6, .3], [-974, -785.9, 27.8, 6.6, .3]]) {
    const L = hypot(C[0] - x, C[1] - z), f = [(C[0] - x) / L, (C[1] - z) / L], s = [f[1], -f[0]], P = (a, y, d) => [x + s[0] * a + f[0] * d, y, z + s[1] * a + f[1] * d], r = y => lerp(.62, .34, (y - g) / h), K = [[-1, -1], [1, -1], [1, 1], [-1, 1]], n = lod ? 1 : 13;
    m.with('metal', '#9ba0a1', () => { for (const [i, j] of K) beam(m, P(i * r(g), g - 1.5, j * r(g)), P(i * r(h), h - .6, j * r(h)), .12, .12, true); if (!lod) for (let k = 0; k < n; k++) { const a = lerp(g, h - 1, k / n), b = lerp(g, h - 1, (k + 1) / n); for (let e = 0; e < 4; e++) { const c = K[e], d = K[(e + 1) % 4], u = k % 2 ? d : c, v = k % 2 ? c : d; rod(m, P(u[0] * r(a), a, u[1] * r(a)), P(v[0] * r(b), b, v[1] * r(b)), .075); rod(m, P(c[0] * r(b), b, c[1] * r(b)), P(d[0] * r(b), b, d[1] * r(b)), .065); } }
      for (const [y, d] of [[h - .9, -.1], [h, .3], [h + .9, .7]]) beam(m, P(-w / 2, y, d), P(w / 2, y, d), .1, .1, true); for (const a of [-w / 2, -w / 6, w / 6, w / 2]) beam(m, P(a, h - 1, -.15), P(a, h + 1, .75), .08, .08, true); });
    if (!lod) { m.with('metal', '#6b7072', () => { m.quad(P(-w / 2, h - 1.15, -.9), P(w / 2, h - 1.15, -.9), P(w / 2, h - 1.15, 0), P(-w / 2, h - 1.15, 0)); m.quad(P(-w / 2, h - 1.15, 0), P(w / 2, h - 1.15, 0), P(w / 2, h - 1.15, -.9), P(-w / 2, h - 1.15, -.9)); }); rail(m, P(-w / 2, h - 1.15, -.9), P(w / 2, h - 1.15, -.9), 1, 1.1); }
    const c = round(w / .82); for (let j = 0; j < 3; j++) for (let i = 0; i < c; i++) { const a = lerp(-w / 2 + .36, w / 2 - .36, c > 1 ? i / (c - 1) : .5), y = h - .85 + j * .9, d = -.05 + j * .4, q = .3, F = (u, v, e) => P(a + u * q, y + v * q * .94 - e * .3, d + .12 + v * q * .34 + e); m.with('glass', '#d9dfe2', () => m.quad(F(-1, -1, .3), F(1, -1, .3), F(1, 1, .3), F(-1, 1, .3))); if (lod) continue; m.with('metal', '#7c8284', () => { const o = [[-1, -1], [1, -1], [1, 1], [-1, 1]]; for (let e = 0; e < 4; e++) { const p = o[e], t = o[(e + 1) % 4]; m.quad(F(p[0] * .55, p[1] * .55, 0), F(t[0] * .55, t[1] * .55, 0), F(...t, .3), F(...p, .3)); } m.quad(F(.55, -.55, 0), F(-.55, -.55, 0), F(-.55, .55, 0), F(.55, .55, 0)); }); }
  }
  return m;
}

// ---- Funivia Trento-Sardagna, lower station: cabins dock through two openings in the river front ----
const FU = local(-880, -1460, -21), LINE = { o: [-880.06, -1457.59], d: [-.9185, .3954] }; // axis of the cable from OSM, both ropes 3 m either side of it (LiDAR)
export const ropeY = s => 11 + .1413 * s + .000303 * s * s; // height of a rope s metres from the station, fitted to LiDAR up to s = 483
// ropes: [station end ... upper end] in world metres. Beyond s = 483 the points are single LiDAR returns or, at the upper station, the ground height + 7 m
export const CABLE = { station: [-880.06, 11, -1457.59], direction: [-.9185, .3954], length: 1087, spacing: 6, ropes: [-3, 3].map(k => [...[7, 60, 120, 180, 240, 300, 360, 420, 483].map(s => [s, ropeY(s)]), [626, 201.6], [1087, 408]].map(([s, y]) => [LINE.o[0] + LINE.d[0] * s - LINE.d[1] * k, y, LINE.o[1] + LINE.d[1] * s + LINE.d[0] * k])) };
export function funivia(lod = 0) {
  const m = new M(lod), q = FU, WALL = '#c9bfa9', G = 4.2, Y0 = 1.4, F = { w: .14, d: .06, hex: '#8d8f8c' };
  // hall: mono-pitch roof falling towards the street, lower bay in front
  const H = [[-11.7, -3.4], [.6, -3.4], [.6, 5.6], [-11.7, 5.6]], wn = [{ x: 3.4, y: 7.6, w: 2.4, h: 1.3 }, { x: 8.6, y: 7.6, w: 2.4, h: 1.3 }].map(o => ({ ...o, depth: .2, bars: [3, 1], barHex: '#6a7074', frame: F }));
  m.with('plaster', WALL, () => { m.W(q(.6, -3.4), q(-11.7, -3.4), Y0, 0, wn, { top: [[0, 11.7], [12.3, 13.5]], yg: G }); m.W(q(-11.7, 5.6), q(.6, 5.6), Y0, 0, wn, { top: [[0, 13.5], [12.3, 11.7]], yg: G }); m.W(q(.6, 5.6), q(.6, -3.4), 9.5, 11.9); m.W(q(.6, 5.6), q(.6, 4.9), Y0, 9.6); m.W(q(.6, -4.3), q(.6, -3.4), Y0, 10.4); m.W(q(-11.7, -3.4), q(-11.7, 5.6), Y0, 13.5, lod ? [] : [2.35, 6.65].map(x => ({ x, y: 5.6, w: 3.7, h: 6.9, depth: 3.2, fill: 'dark', fillHex: '#7d776c', rev: ['concrete', '#8b877f'], frame: { w: .2, d: .1, hex: '#a9a59c', layer: 'concrete', full: true } })), { yg: G - .6 }); });
  slab(m, [q(-12.4, -4, 14.05), q(1.1, -4, 12.1), q(1.1, 6.2, 12.1), q(-12.4, 6.2, 14.05)], { hex: '#8e938f', th: .35, edge: '#5f6668' });
  const E = [[.6, -4.3], [4.2, -4.3], [4.2, 4.9], [.6, 4.9]]; m.with('plaster', WALL, () => { m.W(q(4.2, -4.3), q(.6, -4.3), Y0, 10.3, [], { yg: G }); m.W(q(.6, 4.9), q(4.2, 4.9), Y0, 10.3, [{ x: 1.8, y: G + .25, w: 1.2, h: 2.2, depth: .2, fill: 'door', fillHex: '#4d6b7c', frame: F }], { yg: G }); m.W(q(4.2, 4.9), q(4.2, -4.3), Y0, 9.9, [{ x: 2.6, y: G + .05, w: 3.6, h: 2.75, depth: .25, bars: [4, 2], barHex: '#5a6266', frame: F, foot: true }, { x: 6.8, y: G + .9, w: 2.4, h: 1.9, depth: .2, bars: [2, 1], barHex: '#5a6266', frame: F }], { yg: G, eave: .5 }); });
  slab(m, [q(.6, -4.7, 10.75), q(4.7, -4.7, 10.2), q(4.7, 5.3, 10.2), q(.6, 5.3, 10.75)], { hex: '#8e938f', th: .3, edge: '#5f6668' });
  // flat-roofed bar and offices on the north side
  const B = [[-4.9, -9.6], [6.9, -9.2], [9, 1.6], [4.2, 1.6], [4.2, -4.3], [-4.9, -3.4]].map(([u, v], i) => i === 1 ? [-876.86, -1471.4] : i === 0 ? [-884.85, -1468.69] : i === 2 ? [-872.95, -1461] : i === 3 ? q(4.2, .3) : q(u, v)), bw = L => bays(.6, L - .6, max(1, round(L / 2.6))).map((x, i) => i % 3 === 1 ? { x, y: G + .1, w: 1.5, h: 2.5, depth: .2, bars: [2, 2], barHex: '#5a6266', frame: F, foot: true } : { x, y: G + .95, w: 1.6, h: 1.65, depth: .2, bars: [2, 1], barHex: '#5a6266', frame: F });
  m.with('plaster', '#d3cbb9', () => { m.W(B[1], B[0], Y0, 8.16, bw(8.4), { yg: G }); m.W(B[2], B[1], Y0, 8.16, bw(11.1), { yg: G }); m.W(B[0], B[5], Y0, 8.16, [], { yg: G - .6 }); m.W(B[3], B[2], Y0, 8.16, [], { yg: G }); }); m.with('roofFlat', '#8c8a84', () => m.poly(up(B.map(([x, z]) => [x, 8.15, z])))); if (!lod) { m.with('metal', '#5f6668', () => { for (const [a, b] of [[B[1], B[0]], [B[2], B[1]]]) m.sl(frame(a, b), -.1, 8.1, hypot(a[0] - b[0], a[1] - b[1]) + .1, 8.5, -.3, .18, '+'); });
    { const P = frame(q(-11.7, 5.6), q(.6, 5.6)); letters(m, P, 'FUNIVIA', 7.2, 10.35, .85, '#8a3128'); letters(m, P, 'TRENTO - SARDAGNA', 7.2, 9.45, .5, '#3d4447'); }
    // ropes, buffers and a waiting cabin behind the southern opening
    m.with('metal', '#3d4144', () => { for (const r of CABLE.ropes) m.tube(r.slice(0, 1).concat([[r[0][0] - LINE.d[0] * 5, r[0][1] - .5, r[0][2] - LINE.d[1] * 5]]), .05, 5); }); m.with('paint', '#c94f3c', () => { const P = frame(q(-11.75, 4.7), q(-11.75, 8)), w = frame(q(-11.72, -2.7), q(-11.72, .4)); m.sl(w, .1, 6, 2.7, 8.6, -2.4, -.5); }); m.with('glass', '#22292e', () => { const w = frame(q(-11.72, -2.7), q(-11.72, .4)); m.sl(w, .25, 7.1, 2.55, 8.35, -2.4, -.47, 'tb'); });
    m.with('metal', '#5f6668', () => m.sl(frame(q(4.2, 4.9), q(4.2, -4.3)), .4, 7.35, 8.8, 7.55, 0, 1.25)); }
  return m;
}
