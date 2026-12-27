// A drive, recorded as the keys of every tick. The physics always moves 60 times a second, whatever the screen does, and it calculates the same in every browser (exact.js):
// whoever has the starting place and the keys can drive it again and gets the same car at the same place. The server checks the times of the rankings that way. No three.js, no DOM: runs in Node.
import { exact } from './exact.js';
export const TICK = 1 / 60, PHYSICS = 2; // PHYSICS counts up when a change of the driving makes old recordings useless (2: walls cost speed). The server has the same number in server/src/db.rs
const UP = 1, DOWN = 2, ANALOG = 4, AUTO = 32, BACK = 64, HOLD = 128, I = { throttle: 0, brake: 0, steer: 0, up: false, down: false, analog: false }; // bits 3 and 4: traction control
/** Back on the road, two metres behind (key R). */
export const back = (c, T) => { const s = T.wrap(c.s - 2); c.reset(s, exact.max(-9, exact.min(9, T.line.d[exact.round(s) % T.n])), 0); };
/** One tick from its four numbers. The game and the check both move the vehicle only through here. */
export function tick(c, T, a, b, w, f) { if (f & BACK) back(c, T); c.aids.tc = f >> 3 & 3; c.aids.auto = !!(f & AUTO); c.hold = !!(f & HOLD); I.throttle = a / 255; I.brake = b / 255; I.steer = (w - 128) / 127; I.up = !!(f & UP); I.down = !!(f & DOWN); I.analog = !!(f & ANALOG); c.step(TICK, I); }
export class Drive {
  // where: { s, d } the place of the reset it starts with
  constructor(car, T, where, about = {}) { this.c = car; this.T = T; this.head = { ...about, v: PHYSICS, s: where.s, d: where.d }; this.k = new Uint8Array(4 * 3600); this.n = 0; this.back = false; this.max = 60 * 3600; }
  get time() { return this.n * TICK; }
  /** Moves the vehicle with what the player presses now, and keeps it. */
  step(p, up, down) { const c = this.c, u = (v, m) => exact.round(exact.max(0, exact.min(1, v)) * m), a = u(p.throttle, 255), b = u(p.brake, 255), w = exact.round(exact.max(-1, exact.min(1, p.steer)) * 127) + 128, f = (up ? UP : 0) | (down ? DOWN : 0) | (p.analog ? ANALOG : 0) | c.aids.tc << 3 | (c.aids.auto ? AUTO : 0) | (c.hold ? HOLD : 0);
    if (this.n < this.max) { const i = this.n * 4; if (i === this.k.length) { const k = new Uint8Array(i * 2); k.set(this.k); this.k = k; } this.k[i] = a; this.k[i + 1] = b; this.k[i + 2] = w; this.k[i + 3] = f | (this.back ? BACK : 0); this.n++; } else this.full = true; this.back = false; tick(c, this.T, a, b, w, f); }
  recover() { back(this.c, this.T); this.back = true; }
  /** The file: length of the head, the head as JSON, then the four numbers of all ticks, one kind after the other because that packs better. */
  pack() { const h = new TextEncoder().encode(JSON.stringify({ ...this.head, n: this.n })), n = this.n, o = new Uint8Array(4 + h.length + n * 4); new DataView(o.buffer).setUint32(0, h.length, true); o.set(h, 4); for (let i = 0, q = 4 + h.length; i < n; i++) for (let j = 0; j < 4; j++) o[q + j * n + i] = this.k[i * 4 + j]; return o; }
  static unpack(o) { const h = new DataView(o.buffer, o.byteOffset).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(o.subarray(4, 4 + h))), n = head.n, q = 4 + h; if (!(n >= 0) || o.length !== q + n * 4) throw Error('not a recording'); return { head, n, each: (c, T, after) => { c.reset(head.s, head.d, 0); for (let i = 0; i < n; i++) { tick(c, T, o[q + i], o[q + n + i], o[q + 2 * n + i], o[q + 3 * n + i]); if (after(i) === false) return; } } }; }
}
