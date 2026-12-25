// Two buildings (or a tower and its podium) often share one outline in the map, so two walls lie in exactly the same place and flicker.
// Keeps the taller wall and cuts the hidden copy out of assets/city.bin + city.json. Open roofs (style 7) get posts instead of closed walls. Run after tools/build_city.py; running it twice changes nothing.
// node tools/fix_double_walls.mjs [in-dir] [out-dir]
import { readFileSync, writeFileSync } from 'node:fs';
const I = process.argv[2] || 'assets', O = process.argv[3] || I, raw = readFileSync(I + '/city.bin'), buf = raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.length), meta = JSON.parse(readFileSync(I + '/city.json')), W = [];
meta.chunks.forEach(([, , nw, o0], c) => { for (let k = 0; k < nw; k++) { const F = new Float32Array(buf, o0 + k * 48, 10), B = new Uint8Array(buf, o0 + k * 48 + 40, 8); W.push({ c, F: [...F], B: [...B] }); } });
const total = W.length;
const len = w => Math.hypot(w.F[2] - w.F[0], w.F[3] - w.F[1]), G = new Map(), key = (x, z) => Math.floor(x / 8) * 100003 + Math.floor(z / 8);
// open roofs: the roof slab has its own 35 cm edge, the walls below it become posts; where the ground reaches the roof the wall stays, but ends below the edge
const R = new Map(); for (const w of W) if (w.B[1] === 7 || w.B[1] === 8) { const k = [w.F[5], w.F[6], w.B[2], w.B[1]].join(); (R.get(k) || R.set(k, []).get(k)).push(w); } let open = 0, posts = 0;
for (const Q of R.values()) { if (Q.some(w => w.B[3] & 8)) continue; const he = Q[0].F[5], free = he - Math.max(...Q.map(w => w.F[8])), closed = Q[0].B[1] === 8 || free < 2.2; for (const w of Q) { w.B[3] |= 8; w.F[5] = w.F[7] = he - .35; if (closed) continue; open++; const L = len(w), ux = (w.F[2] - w.F[0]) / L, uz = (w.F[3] - w.F[1]) / L; w.dead = true; if (L < 1.5) continue;
  const n = Math.max(1, Math.round((L - .8) / 6)), r = .11; for (let i = 0; i < n; i++) { const s = .4 + (L - .8) * i / n, cx = w.F[0] + ux * s - uz * .4, cz = w.F[1] + uz * s + ux * .4, C = [[-r, r], [r, r], [r, -r], [-r, -r]].map(([a, b]) => [cx + ux * a + uz * b, cz + uz * a - ux * b]); posts++; for (let k = 0; k < 4; k++) { const [a, b] = [C[k], C[(k + 1) % 4]], F = [...w.F]; F[0] = a[0]; F[1] = a[1]; F[2] = b[0]; F[3] = b[1]; W.push({ c: w.c, F, B: [...w.B], post: true }); } } } }
{ let k = 0; for (const w of W) if (!w.dead) W[k++] = w; W.length = k; }
const cells = w => { const m = Math.ceil(w.L / 6) + 1, s = new Set(); for (let a = 0; a <= m; a++) for (const e of [-.6, .6]) { const x = w.F[0] + (w.F[2] - w.F[0]) * a / m, z = w.F[1] + (w.F[3] - w.F[1]) * a / m; s.add(key(x + e, z)); s.add(key(x, z + e)); } return s; };
for (const w of W) { w.L = len(w); w.u = [(w.F[2] - w.F[0]) / w.L, (w.F[3] - w.F[1]) / w.L]; w.cut = []; w.lift = 0; w.over = []; }
// F: ax az bx bz y0 y1 ref gable-tip ground blind   B: gable-position style seed flags(1 near, 2 hip, 4 stands on another building) r g b
const order = W.filter(w => len(w) > .3).sort((a, b) => b.F[5] - a.F[5] || b.L - a.L), st = { gone: 0, shortened: 0, split: 0, moved: 0, raised: 0 };
for (const v of order) {
  const C = cells(v), seen = new Set();
  for (const k of C) for (const u of G.get(k) || []) { if (seen.has(u)) continue; seen.add(u); if (u.u[0] * v.u[0] + u.u[1] * v.u[1] < .9986) continue; // taller wall u, facing the same way
    const pr = (x, z) => [(x - v.F[0]) * v.u[0] + (z - v.F[1]) * v.u[1], (x - v.F[0]) * v.u[1] - (z - v.F[1]) * v.u[0]], [s0, d0] = pr(u.F[0], u.F[1]), [s1, d1] = pr(u.F[2], u.F[3]), o0 = Math.max(0, s0), o1 = Math.min(v.L, s1); if (o1 - o0 < .05) continue;
    const at = s => d0 + (d1 - d0) * (s - s0) / (s1 - s0), e0 = at(o0), e1 = at(o1); if (Math.max(Math.abs(e0), Math.abs(e1)) > .06 && e0 * e1 > 0 && Math.min(Math.abs(e0), Math.abs(e1)) > .03) continue; if (Math.min(v.F[5], u.F[5]) - Math.max(v.F[4], u.F[4]) < .02) continue;
    if (Math.max(Math.abs(e0), Math.abs(e1)) > .25) continue; // crossing at an angle: one clean line, no flicker
    const same = Math.min(Math.abs(e0), Math.abs(e1)) < .012 || e0 * e1 < 0;
    if (u.F[4] - v.F[4] > 1.6) { // u stands on top of v: only a strip is common, let u begin where v ends, or stand 3 cm in front
      if ((o1 - o0) / u.L > .97) { u.F[4] = Math.max(u.F[4], v.F[5]); st.raised++; } else if (same) u.over.push(v); continue; }
    if (v.F[7] > v.F[5] + .05) { if (same) u.over.push(v); continue; } // v has a gable: keep it whole
    u.F[4] = Math.min(u.F[4], v.F[4]); v.cut.push([o0, o1]); }
  for (const k of C) (G.get(k) || G.set(k, []).get(k)).push(v);
}
for (const u of order.reverse()) if (u.over.length) { u.lift = Math.max(...u.over.map(v => v.lift)) + .03; st.moved++; } // lowest walls first, so three in one place get three depths
const out = meta.chunks.map(() => []);
for (const w of W) { let P = [[0, w.L]]; for (const [a, b] of w.cut) P = P.flatMap(([p, q]) => b <= p || a >= q ? [[p, q]] : [[p, a], [b, q]].filter(([x, y]) => y - x > .35)); const n = P.length; if (!n) { st.gone++; continue; } if (n > 1) st.split++; else if (P[0][1] - P[0][0] < w.L - .01) st.shortened++;
  for (const [p, q] of P) { const F = [...w.F], nx = w.u[1] * w.lift, nz = -w.u[0] * w.lift; F[0] = w.F[0] + w.u[0] * p + nx; F[1] = w.F[1] + w.u[1] * p + nz; F[2] = w.F[0] + w.u[0] * q + nx; F[3] = w.F[1] + w.u[1] * q + nz; out[w.c].push({ F, B: w.B }); } }
const parts = []; let o = 0; const add = b => { parts.push(b); const p = o; o += b.length; return p; };
meta.chunks = meta.chunks.map(([i, j, , , nv, o1, ni, o2, y0, y1], c) => { const L = out[c], b = Buffer.alloc(L.length * 48); L.forEach((w, k) => { w.F.forEach((v, q) => b.writeFloatLE(v, k * 48 + q * 4)); w.B.forEach((v, q) => b.writeUInt8(v, k * 48 + 40 + q)); }); const a = add(b), v = add(Buffer.from(buf, o1, nv * 20)), f = add(Buffer.from(buf, o2, ni * 4)); return [i, j, L.length, a, nv, v, ni, f, y0, y1]; });
writeFileSync(O + '/city.bin', Buffer.concat(parts)); writeFileSync(O + '/city.json', JSON.stringify(meta)); console.log('walls', total, '->', out.reduce((a, L) => a + L.length, 0), st, 'open roof walls', open, 'posts', posts);
