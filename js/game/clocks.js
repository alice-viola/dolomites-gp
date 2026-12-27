// The clocks of the sectors of a race. Each one starts by itself at the first line of its sector and stops at the last. Plain logic: the game and the check on the server use the same.
import { Timing } from './timing.js'; import { SECTORS, board } from '../world/sectors.js';
export class Clocks {
  constructor(T, race) { this.list = SECTORS[race].map((q, i) => { const R = Object.create(T, { start: { value: q.a }, finish: { value: q.b }, open: { value: true } }), w = (q.b - q.a) / 3; return { ...q, i, board: board(race, i), time: new Timing(R, null, '', [q.a + w, q.b - w]) }; }); }
  reset() { for (const q of this.list) q.time.reset(); }
  get on() { return this.list.find(q => q.time.on); } // sectors do not overlap: at most one is running
  /** After every tick. Events: { type: 'start' | 'lap' | 'void' | 'bad', time, …, sector } */
  update(dt, c) { const out = []; for (const q of this.list) { const M = q.time; if (!M.on && (c.s < q.a - 90 || c.s > q.b + 9)) { M.prev = null; continue; } for (const e of M.update(dt, c)) if (e.type !== 'sector') out.push({ ...e, sector: q }); } return out; }
}
// A ghost as a small file: head and time every 10 m as they are, the places as whole numbers and only their changes, one kind after the other. Exact to 4 mm.
const U = [256, 256, 256, 4096, 4096, 4096, 4096, 64], NF = 8;
export function packGhost(L) { const n = L.rec.length / NF, h = new Float32Array([L.time, ...L.splits, L.grid.length, L.rec.length]), o = new Uint8Array((6 + L.grid.length + L.rec.length) * 4), q = new Int32Array(L.rec.length); for (let j = 0; j < NF; j++) for (let i = 0, a = 0; i < n; i++) { const v = Math.round(L.rec[i * NF + j] * U[j]); q[j * n + i] = v - a; a = v; } o.set(new Uint8Array(h.buffer)); o.set(new Uint8Array(Float32Array.from(L.grid).buffer), 24); o.set(new Uint8Array(q.buffer), 24 + L.grid.length * 4); return o; }
export function unpackGhost(b) { const h = new Float32Array(b, 0, 6), g = h[4], r = h[5], n = r / NF, q = new Int32Array(b, 24 + g * 4, r), rec = new Float32Array(r); for (let j = 0; j < NF; j++) for (let i = 0, a = 0; i < n; i++) rec[i * NF + j] = (a += q[j * n + i]) / U[j]; return { time: h[0], splits: [h[1], h[2], h[3]], grid: new Float32Array(b.slice(24, 24 + g * 4)), rec }; }
