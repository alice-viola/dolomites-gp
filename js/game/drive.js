// A drive, recorded as the keys of every tick. The physics always moves 60 times a second, whatever the screen does, and it calculates the same in every browser (exact.js):
// whoever has the starting place and the keys can drive it again and gets the same car at the same place. The server checks the times of the rankings that way. No three.js, no DOM: runs in Node.
// A vehicle with `fine` set (the simulation) has a fifth number: the steering 128 times finer, which a real steering wheel needs, and in bit 7 whether it is such a wheel. For a car with a handbrake (K.hand) the fifth number is how far that is pulled.
import { exact } from './exact.js';
export const TICK = 1 / 60, PHYSICS = 2; // PHYSICS counts up when a change of the driving makes old recordings useless (2: walls cost speed). The server has the same number in server/src/db.rs
const UP = 1, DOWN = 2, ANALOG = 4, AUTO = 32, BACK = 64, HOLD = 128, I = { throttle: 0, brake: 0, steer: 0, up: false, down: false, analog: false, hand: 0 }; // bits 3 and 4: traction control
/** Back on the road, two metres behind (key R). */
export const back = (c, T) => { const s = T.wrap(c.s - 2); c.reset(s, exact.max(-9, exact.min(9, T.line.d[exact.round(s) % T.n])), 0, true); }; // true: the simulation keeps its worn tyres and its fuel, the hybrid car its charge
/** One tick from its four or five numbers. The game and the check both move the vehicle only through here. */
export function tick(c, T, a, b, w, f, x = 0) { if (f & BACK) back(c, T); c.aids.tc = f >> 3 & 3; c.aids.auto = !!(f & AUTO); c.hold = !!(f & HOLD); if (c.K?.hand) { I.hand = x / 255; x = 0; } else I.hand = 0; I.throttle = a / 255; I.brake = b / 255; I.steer = (w - 128 + (x & 127) / 128) / 127; if (c.fine) c.wheel = x > 127; I.up = !!(f & UP); I.down = !!(f & DOWN); I.analog = !!(f & ANALOG); c.step(TICK, I); }
export class Drive {
  // where: { s, d } the place of the reset it starts with
  constructor(car, T, where, about = {}) { this.c = car; this.T = T; this.head = { ...about, v: PHYSICS, s: where.s, d: where.d, ...car.fine && { fine: 1 }, ...car.K?.hand && { hand: 1 } }; this.m = car.fine || car.K?.hand ? 5 : 4; this.k = new Uint8Array(this.m * 3600); this.n = 0; this.back = false; this.max = 60 * 3600; }
  get time() { return this.n * TICK; }
  /** Moves the vehicle with what the player presses now, and keeps it. */
  step(p, up, down) { const c = this.c, u = (v, m) => exact.round(exact.max(0, exact.min(1, v)) * m), a = u(p.throttle, 255), b = u(p.brake, 255), m = this.m, W = exact.max(-1, exact.min(1, p.steer)) * 127 + 128, W2 = exact.round(W * 128), w = c.fine ? W2 >> 7 : exact.round(W), x = c.fine ? W2 & 127 | (p.wheel ? 128 : 0) : m > 4 ? u(p.hand || 0, 255) : 0, f = (up ? UP : 0) | (down ? DOWN : 0) | (p.analog ? ANALOG : 0) | c.aids.tc << 3 | (c.aids.auto ? AUTO : 0) | (c.hold ? HOLD : 0);
    if (this.n < this.max) { const i = this.n * m; if (i === this.k.length) { const k = new Uint8Array(i * 2); k.set(this.k); this.k = k; } this.k[i] = a; this.k[i + 1] = b; this.k[i + 2] = w; this.k[i + 3] = f | (this.back ? BACK : 0); if (m > 4) this.k[i + 4] = x; this.n++; } else this.full = true; this.back = false; tick(c, this.T, a, b, w, f, x); }
  recover() { back(this.c, this.T); this.back = true; }
  /** The file: length of the head, the head as JSON, then the numbers of all ticks, one kind after the other because that packs better. */
  pack() { const h = new TextEncoder().encode(JSON.stringify({ ...this.head, n: this.n })), n = this.n, m = this.m, o = new Uint8Array(4 + h.length + n * m); new DataView(o.buffer).setUint32(0, h.length, true); o.set(h, 4); for (let i = 0, q = 4 + h.length; i < n; i++) for (let j = 0; j < m; j++) o[q + j * n + i] = this.k[i * m + j]; return o; }
  static unpack(o) { const h = new DataView(o.buffer, o.byteOffset).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(o.subarray(4, 4 + h))), n = head.n, q = 4 + h, m = head.fine || head.hand ? 5 : 4; if (!(n >= 0) || o.length !== q + n * m) throw Error('not a recording'); return { head, n, each: (c, T, after) => { c.reset(head.s, head.d, 0); for (let i = 0; i < n; i++) { tick(c, T, o[q + i], o[q + n + i], o[q + 2 * n + i], o[q + 3 * n + i], m > 4 ? o[q + 4 * n + i] : 0); if (after(i) === false) return; } } }; }
}
