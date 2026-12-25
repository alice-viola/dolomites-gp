// Extras for the castle / riverside / hill set: a faster Mesher with left-to-right walls, gothic heads, stone arches, slab roofs and a level of detail.
import { Mesher, rect, cw, inset, outline } from '../kit.js';
export { rect, cw, inset };
const { hypot, PI, sin, cos, min, max, round, abs } = Math;
export const lerp = (a, b, t) => a + (b - a) * t;
export const seq = (n, f) => Array.from({ length: n }, (_, i) => f(i));
export const bays = (a, b, n) => seq(n, i => a + (b - a) * (i + .5) / n); // centres of n equal bays
export const along = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t)];
const clamp = x => min(1, max(0, x));
// local map frame: (u, v) -> [x, z], or [x, y, z] when a height is given; `deg` turns the u axis clockwise from east
export const local = (x, z, deg) => { const c = cos(deg * PI / 180), s = sin(deg * PI / 180); return (u, v, y) => { const X = x + c * u - s * v, Z = z + s * u + c * v; return y === undefined ? [X, Z] : [X, y, Z]; }; };
export const up = r => { let a = 0; r.forEach((p, i) => { const q = r[(i + 1) % r.length]; a += p[0] * q[2] - q[0] * p[2]; }); return a > 0 ? [...r].reverse() : r; }; // 3D ring turned to face the sky
// wall frame seen from outside, a = left end, b = right end: P(u to the right, y, d outwards) -> point, P.L = length
export const frame = (a, b) => { const L = hypot(b[0] - a[0], b[1] - a[1]), X = (b[0] - a[0]) / L, Z = (b[1] - a[1]) / L, P = (u, y, d = 0) => [a[0] + X * u - Z * d, y, a[1] + Z * u + X * d]; P.L = L; return P; };

// Trefoil head on a unit half width, springing at 0, tip at 1.56 (Venetian gothic)
const TREFOIL = (() => { const r = [[-1, 0], [-1, .3]], arc = (cx, cy, R, a, b, n) => { for (let i = 0; i <= n; i++) { const t = (a + (b - a) * i / n) * PI / 180; r.push([cx + R * cos(t), cy + R * sin(t)]); } }; arc(-.5, .3, .5, 165, 66, 4); arc(0, 1.0, .41, 216, 108, 5); return [...r, [0, 1.56], ...r.reverse().map(([x, y]) => [-x, y])]; })();
export const shape = o => { if (o.arch !== 'trefoil') return outline(o); const w = o.w / 2, ys = o.y + o.h - 1.56 * w; return [[o.x - w, o.y], ...TREFOIL.map(([x, y]) => [o.x + x * w, ys + y * w]), [o.x + w, o.y]]; };

export class M extends Mesher {
  constructor(lod = 0) { super(); this.lod = lod; }
  // the simple model also casts the shadows: keep its coarse rings inside the detailed ones, or their corners draw dark streaks on them
  lathe(x, z, prof, seg, o) { return super.lathe(x, z, this.lod ? prof.map(([r, y], i) => { const e = min(.09, r * .04), inner = (prof[i + 1] ?? prof[i])[1] < (prof[i - 1] ?? prof[i])[1]; return [inner ? r + e : r - e, y]; }) : prof, seg, o); }
  v(p, n, u, w, ao = 1) { const e = this.M.elements, x = p[0], y = p[1], z = p[2], a = n[0], b = n[1], c = n[2], T = this.T; this.p.push(e[0] * x + e[4] * y + e[8] * z + e[12], e[1] * x + e[5] * y + e[9] * z + e[13], e[2] * x + e[6] * y + e[10] * z + e[14]); this.n.push(e[0] * a + e[4] * b + e[8] * c, e[1] * a + e[5] * b + e[9] * c, e[2] * a + e[6] * b + e[10] * c); this.u.push(u, w); this.t.push(T[0], T[1], T[2], round(T[3] * ao)); this.l.push(this.L); return this.p.length / 3 - 1; }
  // convex quad, counter-clockwise from outside; ao = number, one value per corner, or fn(point)
  quad(a, b, c, d, { ao = 1 } = {}) {
    const p = c[0] - a[0], q = c[1] - a[1], r = c[2] - a[2], s = d[0] - b[0], t = d[1] - b[1], u = d[2] - b[2]; let x = q * u - r * t, y = r * s - p * u, z = p * t - q * s; const l = hypot(x, y, z); if (l < 1e-9) return this; x /= l; y /= l; z /= l;
    const h = hypot(x, z), flat = abs(y) > .995, U = flat ? [1, 0, 0] : [z / h, 0, -x / h], W = flat ? [0, 0, -y] : [-x * y / h, h, -z * y / h], N = [x, y, z], up = abs(y) < .02, f = typeof ao === 'function' ? ao : null, k = this.p.length / 3; let i = 0;
    for (const e of [a, b, c, d]) this.v(e, N, e[0] * U[0] + e[2] * U[2], up ? e[1] : e[0] * W[0] + e[1] * W[1] + e[2] * W[2], f ? f(e) : ao.length ? ao[i++] : ao);
    this.i.push(k, k + 1, k + 2, k, k + 2, k + 3); return this;
  }
  // box in wall coordinates: u to the right, y up, d outwards. skip = faces left out; '+' in it adds the back face
  sl(P, u0, y0, u1, y1, d0, d1, skip = '') { const q = (k, ...a) => skip.includes(k) || this.quad(...a);
    q('f', P(u0, y0, d1), P(u1, y0, d1), P(u1, y1, d1), P(u0, y1, d1)); q('t', P(u0, y1, d1), P(u1, y1, d1), P(u1, y1, d0), P(u0, y1, d0)); q('b', P(u0, y0, d0), P(u1, y0, d0), P(u1, y0, d1), P(u0, y0, d1)); q('l', P(u0, y0, d0), P(u0, y0, d1), P(u0, y1, d1), P(u0, y1, d0)); q('r', P(u1, y0, d1), P(u1, y0, d0), P(u1, y1, d0), P(u1, y1, d1)); if (skip.includes('+')) this.quad(P(u1, y0, d0), P(u0, y0, d0), P(u0, y1, d0), P(u1, y1, d0)); return this; }
  // Wall seen from outside: a = left end, b = right end, openings measured from the left. yg = ground level (dirt and contact shadow at the foot), eave = shade under the roof, top = profile [[u,y]..] left to right for gables
  W(a, b, y0, y1, ops = [], { top = null, yg = null, eave = 0 } = {}) {
    const P = frame(a, b), L = P.L; if (!(L > 1e-3)) return this; const head = top ? [...top].reverse() : [[L, y1], [0, y1]];
    if (this.lod) { this.poly([P(0, y0), P(L, y0), ...head.map(q => P(...q))]); for (const o of ops) this.flat(o, P); return this; }
    let ys = y0; const cut = [];
    if (yg !== null) { ys = yg + 1.3; const ao = p => clamp(1 - (ys - p[1]) / 1.3 * .4); let u = 0; for (const o of [...ops].sort((p, q) => p.x - q.x)) if (o.y < ys) { if (o.y + o.h <= ys) throw Error('opening below the foot band'); cut.push(o); const l = o.x - o.w / 2, r = l + o.w; this.quad(P(u, y0), P(l, y0), P(l, ys), P(u, ys), { ao }); this.quad(P(l, y0), P(r, y0), P(r, o.y), P(l, o.y), { ao }); u = r; } this.quad(P(u, y0), P(L, y0), P(L, ys), P(u, ys), { ao }); }
    let yt = y1; if (eave && !top) { yt = y1 - eave; this.quad(P(0, yt), P(L, yt), P(L, y1), P(0, y1), { ao: [1, 1, .55, .55] }); }
    const ring = [[0, ys]]; for (const o of cut) { const q = shape(o); q[0] = [q[0][0], ys]; q[q.length - 1] = [q.at(-1)[0], ys]; ring.push(...q); } ring.push([L, ys], ...(top ? head : [[L, yt], [0, yt]]));
    const holes = ops.filter(o => !cut.includes(o)).map(o => shape(o).map(q => P(...q))); if (ring.length === 4 && !holes.length) this.quad(...ring.map(q => P(...q))); else this.poly(ring.map(q => P(...q)), holes);
    for (const o of ops) this.hole(o, P); return this;
  }
  flat(o, P) { if (o.fill === 'none') return; const w = o.w / 2; this.with(o.fill === 'door' ? 'wood' : 'glass', o.fill === 'door' ? '#4a2f1c' : '#2a3036', () => this.quad(P(o.x - w, o.y, .1), P(o.x + w, o.y, .1), P(o.x + w, o.y + o.h * (o.arch ? .9 : 1), .1), P(o.x - w, o.y + o.h * (o.arch ? .9 : 1), .1))); }
  // o = { x, y, w, h, arch: round|pointed|seg|trefoil, depth, fill: glass|leaded|door|dark|none, fillHex, bars: [cols, rows], frame: { w, d, layer, hex, full }, sill, hood, shutters, grille, rev: [layer, hex] }
  hole(o, P) {
    const q = shape(o), n = q.length, D = o.depth ?? .3, w = o.w / 2, y1 = o.y + o.h, fill = o.fill ?? 'glass', rev = () => { for (let i = 0; i < n; i++) { const a = q[i], b = q[(i + 1) % n]; this.quad(P(b[0], b[1]), P(a[0], a[1]), P(a[0], a[1], -D), P(b[0], b[1], -D), { ao: [.9, .9, .5, .5] }); } };
    if (o.rev) this.with(...o.rev, rev); else rev();
    if (fill !== 'none') this.with(fill === 'dark' ? 'plaster' : fill === 'door' ? 'wood' : fill, o.fillHex ?? { glass: '#20272c', leaded: '#3a4650', door: '#4a2f1c', dark: '#0f0e0d' }[fill], () => this.poly([...q].reverse().map(([u, y]) => P(u, y, -D)), [], { ao: fill === 'glass' || fill === 'leaded' ? 1 : .6 }));
    const strip = (u0, v0, u1, v1, d) => this.quad(P(u0, v0, d), P(u1, v0, d), P(u1, v1, d), P(u0, v1, d));
    if (o.bars) this.with('paint', o.barHex ?? '#d9d2c4', () => { const [nx, ny] = o.bars, t = .04, y2 = o.arch ? q[1][1] : y1, d = -D + .05; for (let i = 0; i <= nx; i++) { const u = o.x - w + t + (o.w - 2 * t) * i / nx; strip(u - t, o.y, u + t, y2, d); } for (let j = 0; j <= ny; j++) { const y = o.y + t + (y2 - o.y - 2 * t) * j / ny; strip(o.x - w, y - t, o.x + w, y + t, d + .01); } });
    if (o.grille) this.with('metal', '#2b2a28', () => { const k = max(2, round(o.w / .16)), m = max(2, round(o.h / .22)); for (let i = 1; i < k; i++) strip(o.x - w + o.w * i / k - .012, o.y, o.x - w + o.w * i / k + .012, y1 - (o.arch ? w * .3 : 0), -.05); for (let j = 1; j < m; j++) strip(o.x - w, o.y + o.h * j / m - .012, o.x + w, o.y + o.h * j / m + .012, -.045); });
    if (o.frame) { const f = o.frame, d = f.d ?? .06, open = !f.full && (o.sill || o.foot), g = shape({ ...o, arch: o.arch === 'trefoil' ? 'pointed' : o.arch, w: o.w + 2 * f.w, h: o.h + f.w * (open ? 1 : 2) + (o.arch === 'trefoil' ? f.w * .4 : 0), y: o.y - (open ? 0 : f.w) }), G = g.length;
      this.with(f.layer ?? 'stone', f.hex ?? '#cfc4b2', () => { if (open) this.poly([...q, ...[...g].reverse()].map(([u, y]) => P(u, y, d))); else this.poly([...g].reverse().map(([u, y]) => P(u, y, d)), [q.map(([u, y]) => P(u, y, d))]);
        for (let i = 0; i < G - (open ? 1 : 0); i++) { const a = g[i], b = g[(i + 1) % G]; this.quad(P(a[0], a[1]), P(a[0], a[1], d), P(b[0], b[1], d), P(b[0], b[1])); } for (let i = 0; i < n - (open ? 1 : 0); i++) { const a = q[i], b = q[(i + 1) % n]; this.quad(P(a[0], a[1], d), P(a[0], a[1]), P(b[0], b[1]), P(b[0], b[1], d)); } }); }
    const fw = o.frame?.w ?? 0;
    if (o.sill) { const s = o.sill === true ? {} : o.sill, e = w + fw + .06; this.with(s.layer ?? 'stone', s.hex ?? o.frame?.hex ?? '#cfc4b2', () => this.sl(P, o.x - e, o.y - (s.h ?? .12), o.x + e, o.y, 0, s.d ?? .15)); }
    if (o.hood) { const e = w + fw + .1, y = y1 + fw; this.with('stone', o.frame?.hex ?? '#cfc4b2', () => { this.sl(P, o.x - e + .08, y + .02, o.x + e - .08, y + .12, 0, .1, 'tb'); this.sl(P, o.x - e, y + .12, o.x + e, y + .2, 0, .2); if (o.hood === 'ped') { const c = y + .2; this.poly([P(o.x - e, c, .16), P(o.x + e, c, .16), P(o.x, c + e * .42, .16)]); this.quad(P(o.x, c + e * .42, .16), P(o.x, c + e * .42, 0), P(o.x - e, c, 0), P(o.x - e, c, .16)); this.quad(P(o.x + e, c, .16), P(o.x + e, c, 0), P(o.x, c + e * .42, 0), P(o.x, c + e * .42, .16)); } }); }
    if (o.shutters) { const h = q[1][1] - o.y; this.with('wood', o.shutters, () => { this.sl(P, o.x - w - fw - w, o.y, o.x - w - fw, o.y + h, .02, .07); this.sl(P, o.x + w + fw, o.y, o.x + w + fw + w, o.y + h, .02, .07); }); }
  }
  // all four (or n) sides of a cw ring at once; ops(i, length) -> openings of side i
  ringWalls(ring, y0, y1, ops, opt) { const r = cw(ring), n = r.length; for (let i = 0; i < n; i++) { const a = r[(i + 1) % n], b = r[i]; this.W(a, b, y0, y1, ops?.(i, hypot(b[0] - a[0], b[1] - a[1])) ?? [], typeof opt === 'function' ? opt(i) : opt); } return this; }
  // stone arch: n voussoirs on an ellipse centred (cx, cy) in wall coordinates, ring width w, from depth d0 (inside) to d1 (proud of the wall)
  arch(P, cx, cy, rx, ry, w, d0, d1, { n = 15, hexes = null, a0 = 0, a1 = PI, joint = .012, soffit = true } = {}) { const E = (t, k) => [cx - cos(t) * (rx + k), cy + sin(t) * (ry + k)], T = this.T; for (let i = 0; i < n; i++) { const j = joint / rx, t0 = a0 + (a1 - a0) * i / n + j, t1 = a0 + (a1 - a0) * (i + 1) / n - j, k = i === (n - 1) / 2 ? w * 1.18 : w, e = k > w ? d1 + .04 : d1, a = E(t0, 0), b = E(t1, 0), c = E(t1, k), d = E(t0, k); if (hexes) this.mat(this.L, hexes[(i * 7) % hexes.length]);
    this.quad(P(...a, e), P(...b, e), P(...c, e), P(...d, e)); if (soffit) this.quad(P(...a, d0), P(...b, d0), P(...b, e), P(...a, e), { ao: [.7, .7, 1, 1] }); this.quad(P(...d, e), P(...c, e), P(...c, 0), P(...d, 0)); this.quad(P(...a, 0), P(...a, e), P(...d, e), P(...d, 0)); this.quad(P(...b, e), P(...b, 0), P(...c, 0), P(...c, e)); } this.T = T; return this; }
  // corner stones: c = corner, p and q = unit directions of the two walls leaving it (p to the left, q to the right, seen from outside)
  quoins(c, p, q, y0, y1, { h = .42, l = .85, s = .5, d = .05, layer = 'stone', hex = '#c9bda9', hexes = null } = {}) { if (this.lod) return this; const n = round((y1 - y0) / h); h = (y1 - y0) / n; const np = [p[1] * d, -p[0] * d], nq = [-q[1] * d, q[0] * d], f = 1 + (np[0] * nq[0] + np[1] * nq[1]) / d / d, o = [(np[0] + nq[0]) / f, (np[1] + nq[1]) / f], at = (e, k, y, corner) => { const s = corner ? o : e === p ? np : nq; return [c[0] + e[0] * k + s[0], y, c[1] + e[1] * k + s[1]]; }, w0 = (e, k, y) => [c[0] + e[0] * k, y, c[1] + e[1] * k];
    for (let i = 0; i < n; i++) { const y = y0 + i * h + .01, z = y0 + (i + 1) * h - .01, a = i % 2 ? l : s, b = i % 2 ? s : l; this.with(layer, hexes ? hexes[(i * 5) % hexes.length] : hex, () => { this.quad(at(p, a, y), at(p, 0, y, 1), at(p, 0, z, 1), at(p, a, z)); this.quad(at(q, 0, y, 1), at(q, b, y), at(q, b, z), at(q, 0, z, 1)); this.quad(w0(p, a, y), at(p, a, y), at(p, a, z), w0(p, a, z)); this.quad(at(q, b, y), w0(q, b, y), w0(q, b, z), at(q, b, z)); }); } return this; }
  // roof slab from points counter-clockwise seen from above: tiles on top, boards below, fascia all around
  roof(pts, { th = .2, layer = 'coppi', hex = '#a07a5c', soffit = '#5a4231', under = true, edges = true } = {}) { const k = this.p.length / 3, j = this.i.length; this.with(layer, hex, () => this.poly(pts)); if (this.lod) return this; const T = this.i.slice(j).map(e => e - k); this.with('wood', soffit, () => { const n = pts.length, low = pts.map(p => [p[0], p[1] - th, p[2]]); if (edges) for (let i = 0; i < n; i++) if (edges === true || edges.includes(i)) this.quad(low[i], low[(i + 1) % n], pts[(i + 1) % n], pts[i]); if (under) for (let i = 0; i < T.length; i += 3) this.poly([low[T[i + 2]], low[T[i + 1]], low[T[i]]], [], { ao: .55 }); }); return this; } // the underside keeps the triangles of the top: roofs are not always flat
  // ridge tiles
  cap(a, b, r = .13, hex = '#a5785a') { if (!this.lod) this.with('plasterOld', hex, () => this.tube([a, b], r, 6, { cap: false })); return this; }
  // plastered chimney with a small tiled hood
  chimney(x, z, y0, y1, w = .7, d = .7, { hex = '#c9bba4', yaw = 0, tile = '#a07a5c' } = {}) { return this.at(x, 0, z, yaw, () => { this.with('plasterOld', hex, () => this.box(-w / 2, y0, -d / 2, w / 2, y1, d / 2, { skip: 'b' })); if (this.lod) return; this.with('plaster', '#1b1815', () => this.box(-w * .42, y1, -d * .42, w * .42, y1 + .28, d * .42, { skip: 'tb' })); this.with('plasterOld', hex, () => { for (const [i, j] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) this.box(i * w * .42 - .07, y1, j * d * .42 - .07, i * w * .42 + .07, y1 + .28, j * d * .42 + .07, { skip: 'tb' }); }); this.with('coppi', tile, () => { const e = .14, X = w / 2 + e, Z = d / 2 + e, a = y1 + .26, c = y1 + .26 + w * .32; this.quad([-X, a, Z], [X, a, Z], [X, c, 0], [-X, c, 0]); this.quad([X, a, -Z], [-X, a, -Z], [-X, c, 0], [X, c, 0]); this.poly([[X, a, Z], [X, a, -Z], [X, c, 0]]); this.poly([[-X, a, -Z], [-X, a, Z], [-X, c, 0]]); this.quad([-X, a, -Z], [X, a, -Z], [X, a, Z], [-X, a, Z], { ao: .5 }); }); }); }
}
export const unit = (a, b) => { const l = hypot(b[0] - a[0], b[1] - a[1]); return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; };
