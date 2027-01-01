// Lap and sector times, best lap with ghost and running delta. Plain logic, no DOM: tested by tools/timing_test.mjs
// On an open road a "lap" is one run from the start line to the finish line; L is its length.
import { PHYSICS } from './drive.js';
export const fmt = (t, d = 3) => { if (t == null || !isFinite(t)) return '-:--.' + '-'.repeat(d); const k = 10 ** d, q = Math.round(t * k), m = Math.floor(q / k / 60), s = q / k - m * 60; return `${m}:${s.toFixed(d).padStart(3 + d, '0')}`; };
export const fmtD = t => (t < 0 ? '−' : '+') + (Math.abs(t) >= 60 ? fmt(Math.abs(t), 2) : Math.abs(t).toFixed(Math.abs(t) < 10 ? 3 : 2));
/** What the player reads after a hard hit (wall.js). */
export const BAD = 'Does not count: hard hit on the wall';
const HZ = 12, NF = 8, STEP = 10, enc = a => { const b = new Uint8Array(a.buffer, a.byteOffset, a.byteLength); let s = ''; for (let i = 0; i < b.length; i += 8192) s += String.fromCharCode(...b.subarray(i, i + 8192)); return btoa(s); }, dec = s => { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return new Float32Array(u.buffer); };
export class Timing {
  constructor(T, store = null, key = 'trento-v10', marks = [4613, 9270]) { this.T = T; this.start = T.start ?? 70; this.marks = marks; this.key = key; this.store = store; this.L = T.open ? T.finish - this.start : T.len; this.N = Math.ceil(this.L / STEP) + 1; this.best = null; this.rival = null; this.chase = 'me'; this.last = null; this.laps = 0; this.load(); this.reset(); }
  load() { try { const j = JSON.parse(this.store?.getItem(this.key + '.best') || 'null'); if (j && j.v === PHYSICS && j.len === Math.round(this.T.len) && j.time > 0) this.best = { time: j.time, splits: j.splits, date: j.date, car: j.car, grid: dec(j.grid), rec: dec(j.rec) }; } catch { this.best = null; } }
  save() { const b = this.best; try { this.store?.setItem(this.key + '.best', JSON.stringify({ v: PHYSICS, len: Math.round(this.T.len), time: b.time, splits: b.splits, date: b.date, car: b.car, grid: enc(b.grid), rec: enc(b.rec) })); } catch (e) { console.warn('Best lap not stored', e); } }
  clear() { this.best = null; this.last = null; this.store?.removeItem(this.key + '.best'); }
  reset() { this.on = this.bad = false; this.t = 0; this.sector = 0; this.splits = []; this.rec = []; this.grid = new Float32Array(this.N).fill(NaN); this.gi = 0; this.k = 0; this.prev = null; this.laps = 0; }
  u(s) { return this.T.open ? s - this.start : this.T.wrap(s - this.start); }
  // the run to beat. chase: 'next' the player just ahead in the ranking (this.next, from the server), 'auto' the autopilot, 'me' your best run (the autopilot until there is one), 'none' your best run without its ghost
  get ref() { return this.chase === 'next' && this.next ? this.next : this.chase === 'auto' || this.chase === 'next' ? this.rival || this.best : this.best || (this.chase === 'me' ? this.rival : null); }
  state(c) { return [c.x, c.y, c.z, c.yaw, c.pitch, c.roll, c.hands ?? c.steer, c.vx]; }
  begin(t0) { this.on = true; this.bad = false; this.t = t0; this.sector = 0; this.splits = []; this.rec = []; this.grid = new Float32Array(this.N).fill(NaN); this.grid[0] = 0; this.gi = 0; this.k = 0; }
  // call once per frame after the car moved; returns events
  update(dt, c) { const T = this.T, s1 = c.s, ev = [], s0 = this.prev ? this.prev.s : s1, d = T.delta(s0, s1), u0 = this.u(s0), u1 = this.u(s1), st = this.state(c); if (this.on) this.t += dt; if (this.on && c.hard && !this.bad) { this.bad = true; ev.push({ type: 'bad' }); } // the clock runs on, but this time does not count
    if (Math.abs(d) < 60) { const fw = d > 0;
      const end = T.open ? fw && this.on && u0 < this.L && u1 >= this.L : fw && u0 > T.len - 300 && u1 < 300; if (T.open && fw && !this.on && u0 < 0 && u1 >= 0) { const f = -u0 / d; this.begin(dt * (1 - f)); ev.push({ type: 'start' }); }
      else if (end) { const f = d ? (this.L - u0) / d : 0, tc = this.t - dt * (1 - f); if (this.on && this.sector === 2) { this.laps++; const time = tc, sp = [...this.splits, time], bad = this.bad, old = this.best, ref = this.ref; this.grid[this.N - 1] = time; const L = { time, splits: sp, date: Date.now(), car: c.id, grid: this.fill(this.grid, time), rec: Float32Array.from(this.rec) }; this.last = { time, splits: sp, bad }; const isBest = !bad && (!old || time < old.time); ev.push({ type: 'sector', i: 2, time: time - this.splits[1], delta: ref ? time - ref.time : null }, { type: 'lap', time, bad, run: L, ago: dt * (1 - f), best: isBest, delta: old ? time - old.time : null, rival: this.rival ? time - this.rival.time : null }); if (isBest) { this.best = L; this.save(); } } else if (!T.open) ev.push({ type: 'start' }); if (T.open) this.on = false; else this.begin(dt * (1 - f)); }
      else if (T.open ? !fw && this.on && u0 >= 0 && u1 < 0 : !fw && u0 < 300 && u1 > T.len - 300) { this.on = false; ev.push({ type: 'void' }); }
      else if (this.on && fw && this.sector < 2) { const m = this.marks[this.sector] - this.start; if (u0 < m && u1 >= m) { const t = this.t - dt * (1 - (m - u0) / d), r = this.ref, i = this.sector, a = i ? this.splits[i - 1] : 0; this.splits.push(t); this.sector++; ev.push({ type: 'sector', i, time: t - a, delta: r ? t - r.splits[i] : null, gain: r ? (t - a) - (r.splits[i] - (i ? r.splits[i - 1] : 0)) : null }); } }
      if (this.on) { const g = Math.floor(this.u(s1) / STEP); if (g > this.gi && g < this.N) { const a = this.gi; for (let i = a + 1; i <= g; i++) this.grid[i] = this.t; this.gi = g; } } }
    if (this.on) while (this.k / HZ <= this.t) { this.rec.push(...st); this.k++; } this.prev = { s: s1 }; return ev; }
  fill(g, end) { const o = Float32Array.from(g); let l = 0; for (let i = 0; i < o.length; i++) { if (isNaN(o[i])) o[i] = l; l = o[i]; } o[o.length - 1] = end; return o; }
  // seconds behind (+) or ahead (-) of the reference lap at this place
  delta(s) { const r = this.ref; if (!r || !this.on) return null; const q = Math.max(0, this.u(s)) / STEP, i = Math.min(this.N - 2, Math.floor(q)), f = q - i; return this.t - (r.grid[i] + (r.grid[i + 1] - r.grid[i]) * f); }
  // pose of the reference car at the current lap time
  ghost(t = this.t, r = this.ref) { if (!r || !this.on) return null; const q = t * HZ, i = Math.floor(q), n = r.rec.length / NF; if (i >= n - 1) return null; const a = i * NF, f = q - i, R = r.rec, L = k => R[a + k] + (R[a + NF + k] - R[a + k]) * f; let dy = R[a + NF + 3] - R[a + 3]; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); return { x: L(0), y: L(1), z: L(2), yaw: R[a + 3] + dy * f, pitch: L(4), roll: L(5), steer: L(6), v: L(7) }; }
  static pack(L) { const h = new Float32Array([L.time, L.splits[0], L.splits[1], L.splits[2], L.grid.length, L.rec.length]), o = new Float32Array(h.length + L.grid.length + L.rec.length); o.set(h); o.set(L.grid, 6); o.set(L.rec, 6 + L.grid.length); return o; }
  static unpack(o) { return { time: o[0], splits: [o[1], o[2], o[3]], grid: o.slice(6, 6 + o[4]), rec: o.slice(6 + o[4], 6 + o[4] + o[5]) }; }
}
