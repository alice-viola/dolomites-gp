// The lap: 1 m samples of a closed line. (s, d) = distance along the lap, metres right of the centre line.
// The road from Rovereto to Trento is an open line: nothing goes round there, s stays between its two ends.
import { exact as Math } from '../game/exact.js';
const TAU = Math.PI * 2, F = ['x', 'y', 'z', 'yaw', 'curv', 'cross', 'wl', 'wr', 'bl', 'br'];
export class Track {
  constructor(buf, meta) { const A = new Float32Array(buf), n = this.n = meta.n, open = this.open = !!meta.open, w = meta.fields.length; this.len = meta.length; this.ds = this.len / (open ? n - 1 : n); this.meta = meta; F.forEach((k, j) => { const a = this[k] = new (open ? Float64Array : Float32Array)(n + 1); for (let i = 0; i < n; i++) a[i] = A[i * w + j]; a[n] = open ? a[n - 1] : a[0]; });
    if (open) { for (let i = 0; i < n; i++) { this.x[i] += A[i * w + 10]; this.z[i] += A[i * w + 11]; } for (const k of ['x', 'y', 'z', 'yaw']) this[k][n] = 2 * this[k][n - 1] - this[k][n - 2]; } // 18 km from the origin one number is too coarse: x and z come in two parts
    if (!open) { const turn = Math.round((this.yaw[n - 1] + this.curv[n - 1] - this.yaw[0]) / TAU) * TAU; this.yaw[n] = this.yaw[0] + turn; this.turn = turn; } this.slope = new Float32Array(n + 1); for (let i = 0; i <= n; i++) { const a = this.ix(i - 1), b = this.ix(i + 1); this.slope[i] = (this.y[b] - this.y[a]) / (open ? Math.max(1, b - a) : 2 * this.ds); }
    this.kind = new Uint8Array(n + 1); for (const [a, b, k] of meta.structures) this.kind.fill(k === 'bridge' ? 1 : 2, a, b + 1); this.ends = open ? [6, this.len - 6] : null; this.sett = new Uint8Array(n + 1); for (const [a, b] of meta.sett) this.sett.fill(1, a, b + 1); }
  ix(i) { const n = this.n; return this.open ? i < 0 ? 0 : i >= n ? n - 1 : i : (i % n + n) % n; } // number of a sample, also beyond the ends
  wrap(s) { if (this.open) return s < 0 ? 0 : s > this.len ? this.len : s; s %= this.len; return s < 0 ? s + this.len : s; }
  delta(a, b) { if (this.open) return b - a; let d = (b - a) % this.len; if (d > this.len / 2) d -= this.len; if (d < -this.len / 2) d += this.len; return d; } // shortest way from a to b
  f(k, s) { const q = this.wrap(s) / this.ds, i = Math.min(this.n - 1, Math.floor(q)), t = q - i, a = this[k]; return a[i] + (a[i + 1] - a[i]) * t; }
  // centre line with C1 continuity (Hermite on position and height)
  at(s, o = {}) { const q = this.wrap(s) / this.ds, i = Math.min(this.n - 1, Math.floor(q)), t = q - i, j = i + 1, h = this.ds, t2 = t * t, t3 = t2 * t, a = 2 * t3 - 3 * t2 + 1, b = t3 - 2 * t2 + t, c = 1 - a, d = t3 - t2, y0 = this.yaw[i], y1 = this.yaw[j];
    o.x = this.x[i] * a + this.x[j] * c + h * (Math.sin(y0) * b + Math.sin(y1) * d); o.z = this.z[i] * a + this.z[j] * c - h * (Math.cos(y0) * b + Math.cos(y1) * d); o.y = this.y[i] * a + this.y[j] * c + h * (this.slope[i] * b + this.slope[j] * d);
    o.yaw = y0 + (y1 - y0) * t; o.curv = this.curv[i] + (this.curv[j] - this.curv[i]) * t; o.cross = this.cross[i] + (this.cross[j] - this.cross[i]) * t; o.slope = (this.y[i] * (6 * t2 - 6 * t) + this.y[j] * (6 * t - 6 * t2)) / h + this.slope[i] * (3 * t2 - 4 * t + 1) + this.slope[j] * (3 * t2 - 2 * t); return o; }
  // world point of (s, d, height above the surface)
  pos(s, d, h = 0, o = {}) { this.at(s, o); const c = Math.cos(o.yaw), q = Math.sin(o.yaw); o.x += c * d; o.z += q * d; o.y += o.cross * d + h; return o; }
  // nearest point on the lap close to the hint s
  project(x, z, s, o = {}) { let d = 0; for (let k = 0; k < 6; k++) { this.at(s, o); const c = Math.cos(o.yaw), q = Math.sin(o.yaw), dx = x - o.x, dz = z - o.z, a = dx * q - dz * c; d = dx * c + dz * q; const e = a / Math.max(.25, 1 - o.curv * d); s += Math.max(-8, Math.min(8, e)); if (Math.abs(e) < 1e-4) break; } o.s = this.wrap(s); o.d = d; return o; }
  // global search, used for resets and free placement
  locate(x, z) { if (this.open) { const G = this.grid ??= this.cells(), a = Math.floor(x / 64), c = Math.floor(z / 64); let b = -1, m = 64 * 64; for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const k of G.get((a + i) * 8192 + c + j) || []) { const e = Math.pow(this.x[k] - x, 2) + Math.pow(this.z[k] - z, 2); if (e < m) { m = e; b = k; } } if (b >= 0) return this.project(x, z, b * this.ds); } let b = 0, m = 1e18; for (let i = 0; i < this.n; i += 4) { const e = Math.pow(this.x[i] - x, 2) + Math.pow(this.z[i] - z, 2); if (e < m) { m = e; b = i; } } return this.project(x, z, b * this.ds); }
  cells() { const G = new Map(); for (let i = 0; i < this.n; i += 4) { const k = Math.floor(this.x[i] / 64) * 8192 + Math.floor(this.z[i] / 64); G.has(k) ? G.get(k).push(i) : G.set(k, [i]); } return G; } // samples in squares of 64 m
  street(s) { s = this.wrap(s); for (const [a, b, k] of this.meta.sections) if (s >= a && s < b + 1) return k; return ''; }
}
