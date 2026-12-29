// A steering wheel with pedals. The browser shows it as a gamepad without a known layout: a list of axes and buttons that differs from maker to maker.
// The first axis is the wheel. The pedals are found by use, because each one rests at the end of its axis: the first one that is pressed is the throttle, the second one the brake. The browser remembers them.
// It cannot push back: browsers have no force feedback for steering wheels. Runs in Node for tests.
const NAME = /wheel|racing|driving force|\bG(2[579]|9[0-9]{2})\b|thrustmaster|\bT(80|128|150|248|300|500|818)|fanatec|moza|simagic|simucube|cammus/i, KEY = 'trento-v10.wheel', clamp = (v, a, b) => v < a ? a : v > b ? b : v;
export const LOCK = 200; // degrees that the driver turns the wheel of the car from the middle to its end
export class Wheel {
  constructor(store) { this.store = store; this.ends = new Map(); this.id = null; this.on = false; this.last = 0; this.b = []; try { this.known = JSON.parse(store?.getItem(KEY)) || {}; } catch { this.known = {}; } }
  static is(g) { return g.mapping !== 'standard' && NAME.test(g.id); }
  save() { try { this.store?.setItem(KEY, JSON.stringify(this.known)); } catch { } }
  /** Throttle and brake that are found: 0, 1 or 2. */
  get found() { const p = this.known[this.id]; return p ? p.length : 0; }
  forget() { delete this.known[this.id]; this.ends.clear(); this.save(); }
  /** What wheel and pedals do now, null without a wheel. turn: degrees that this wheel turns from one end to the other. */
  read(list, turn = 900) { const g = list.find(Wheel.is); this.on = !!g; if (!g) return null; this.id = g.id; const P = this.known[g.id] ??= [], o = { steer: clamp(g.axes[0] * turn / 2 / LOCK, -1, 1), throttle: 0, brake: 0, used: false };
    for (const d of list) if (d.mapping !== 'standard') d.axes.forEach((v, i) => { if (d === g && !i) return; const k = d.id + ' ' + i;
      // an axis without news stands at 0. A pedal jumps from there to its end, a small stick moves slowly, a cross goes beyond 1
      if (!this.ends.has(k)) { if (v) this.ends.set(k, Math.abs(v) > .5 && Math.abs(v) < 1.01 ? Math.sign(v) : 0); return; } const end = this.ends.get(k); if (!end) return; const x = clamp((1 - v * end) / 2 * 1.04 - .02, 0, 1), n = P.indexOf(k); if (n < 0) { if (P.length < 2 && x > .35) { P.push(k); this.save(); } return; } o[n ? 'brake' : 'throttle'] = x; });
    const paddle = /thrustmaster|\bT\d{2,3}/i.test(g.id) ? [1, 0] : [4, 5], b = g.buttons.map(q => q.value), hit = i => b[i] > .5 && !(this.b[i] > .5); Object.assign(o, { up: hit(paddle[0]), down: hit(paddle[1]), hit, held: i => b[i] > .5 }); o.used = Math.abs(o.steer - this.last) > .01 || o.throttle > .05 || o.brake > .05 || b.some((v, i) => hit(i)); if (o.used) this.last = o.steer; o.after = () => { this.b = b; }; return o; }
}
