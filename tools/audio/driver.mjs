// A small make-believe driver that produces plausible game states for the sound: used by render.mjs (node) and dev/audio.html (browser).
export const VMAX = [0, 108, 146, 186, 224, 260, 295, 330].map(k => k / 3.6);       // m/s at 19,000 rpm in each gear
const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x, G = 9.81;
const torque = rpm => 365 * clamp(.52 + .48 * Math.sin(Math.PI / 2 * clamp((rpm - 3500) / 13500)) - Math.max(0, rpm - 18000) / 9000);
export const CAR = { vmax: VMAX, max: 19000, limit: [18950, 19100], up: 18650, down: [17600, 13500], idle: 4500, start: [9500, 4500], m: 640, r: .33, torque, eng: 75, shift: .035, grip: v => (1.75 + 2.6 * (v / 85) ** 2) * G, drag: v => 9.2 * (v / 92) ** 2 + .3, eb: 2.2, brake: 48 };
// the 600 cc motorbike: 119 hp at 14,250 rpm, 63 Nm at 11,500 rpm, 273 kg with rider, six gears; the front wheel lifts at 1 g
const NM = [[0, 0], [2000, 26], [4000, 37], [6000, 45], [8000, 53], [10000, 60.5], [11500, 63], [13000, 62], [14250, 59.5], [15200, 55], [16000, 48], [16500, 40]];
export const BIKE = { vmax: [0, 132, 173, 208, 240, 266, 287].map(k => k / 3.6), max: 16000, limit: [15950, 16050], up: 15600, down: [14300, 9500], idle: 2000, start: [7200, 2600], m: 273, r: .32, torque: r => { for (let i = 1; i < NM.length; i++) if (r <= NM[i][0]) return NM[i - 1][1] + (NM[i][1] - NM[i - 1][1]) * (r - NM[i - 1][0]) / (NM[i][0] - NM[i - 1][0]); return 35; }, eng: 14, shift: .05, drop: .075, grip: () => .98 * G, drag: v => 7.3e-4 * v * v + .15, eb: 1.6, brake: 10.4 };
// torque over the revs from a list of points
const curve = P => r => { for (let i = 1; i < P.length; i++) if (r <= P[i][0]) return P[i - 1][1] + (P[i][1] - P[i - 1][1]) * (r - P[i - 1][0]) / (P[i][0] - P[i - 1][0]); return P.at(-1)[1]; };
// the 500: 177 hp at 12,500 rpm, 216 kg with rider; the power comes at 9,000. The endurance car: four rotors, 690 hp at 9,000 rpm, 955 kg with driver, five gears changed by hand
export const GP = { vmax: [0, 112, 150, 188, 228, 270, 318].map(k => k / 3.6), max: 13300, limit: [13250, 13380], up: 13000, down: [11600, 8600], idle: 2700, start: [9300, 1200], m: 216, r: .31, torque: curve([[0, 12], [4000, 28], [6000, 45], [8000, 72], [9000, 90], [10000, 102], [11000, 108], [12000, 107], [12500, 105.4], [13000, 95], [13300, 82], [13900, 50]]), eng: 5, shift: .042, drop: .066, grip: () => 1.0 * G, drag: v => 6.6e-4 * v * v + .15, eb: .6, brake: 11 };
export const ROTARY = { vmax: [0, 112, 162, 217, 277, 345].map(k => k / 3.6), max: 9300, limit: [9280, 9360], up: 9080, down: [8300, 5000], idle: 1900, start: [5600, 700], m: 955, r: .35, torque: curve([[0, 250], [2000, 380], [3000, 450], [4000, 520], [5000, 570], [6000, 600], [6500, 608], [7000, 604], [8000, 580], [9000, 546], [9300, 520], [9600, 400]]), eng: 60, shift: .11, drop: .15, grip: v => (1.5 + 1.6 * (v / 85) ** 2) * G, drag: v => 1.05e-3 * v * v + .15, eb: 1.3, brake: 30 };

// Lap in the spirit of the real one: metres, corner speed at the end (km/h), surroundings.
export const LAP = [
  { n: 'Piazza Duomo', len: 160, v: 92, surface: 'cobble', wallL: 26, wallR: 30, height: 18, crowd: .8, ev: ['bell', 'pigeons'] },
  { n: 'Via Belenzani', len: 290, v: 70, surface: 'cobble', wallL: 5, wallR: 6, height: 17, crowd: .35 },
  { n: 'Via Roma', len: 240, v: 85, surface: 'cobble', wallL: 3.6, wallR: 4, height: 16, crowd: .2, ev: ['caralarm'] },
  { n: 'Via Torre Verde', len: 420, v: 118, surface: 'asphalt', wallL: 7, wallR: 9, height: 14, crowd: .1 },
  { n: 'Via Brennero', len: 1150, v: 105, surface: 'asphalt', wallL: 14, wallR: 16, height: 11, crowd: 0 },
  { n: 'Underpass', len: 330, v: 200, surface: 'asphalt', wallL: 5, wallR: 5, height: 5, tunnel: 1, crowd: 0 },
  { n: 'Lungadige', len: 1700, v: 88, surface: 'asphalt', wallL: 55, wallR: 18, height: 6, crowd: 0, river: 1 },
  { n: 'Ponte San Lorenzo', len: 260, v: 80, surface: 'asphalt', wallL: 60, wallR: 60, height: 0, crowd: .1, river: 1, ev: ['kerbhit'] },
  { n: 'Via Verdi', len: 380, v: 78, surface: 'cobble', wallL: 6, wallR: 6.5, height: 15, crowd: .4 },
];

export class Driver {
  constructor({ v = 0, gear = 1, kind = CAR, rpm = kind.idle, seed = 1 } = {}) { Object.assign(this, { kind, v, gear, rpm, s: 0, thr: 0, brk: 0, shift: 0, cut: 0, lim: 0, t: 0, ev: [], slip: 0, hold: 0, seed }); this.last = -9; this.st = {}; }
  rnd() { this.seed = (this.seed * 16807) % 2147483647; return this.seed / 2147483647; }
  // want: throttle 0..1, brake 0..1; tc: traction control allowed
  step(dt, thr, brk, auto = true) {
    this.t += dt; const k = 1 - Math.exp(-dt / .025); this.thr += (thr - this.thr) * k; this.brk += (brk - this.brk) * k;
    const K = this.kind, { vmax: VMAX, max } = K, grip = K.grip(this.v) * (this.mu || 1), n = this.gear;
    let drive = this.shift > 0 ? 0 : K.torque(this.rpm) * this.thr / K.r * (max / 60 * 2 * Math.PI) / (VMAX[n] / K.r) / K.m;    // m/s2 at the wheels
    const want = drive; this.cut += ((drive > grip * .98 ? clamp(1 - grip * .98 / drive) : 0) - this.cut) * (1 - Math.exp(-dt / .03)); drive = Math.min(drive, grip * 1.02);
    this.slip += (clamp((want / grip - .9) * .8) - this.slip) * (1 - Math.exp(-dt / .05));
    const drag = K.drag(this.v), eb = (1 - this.thr) * K.eb * (this.rpm / max) * (this.v > 5 ? 1 : 0);
    this.v = Math.max(0, this.v + (drive - drag - eb - this.brk * Math.min(K.brake, grip * 1.05)) * dt); this.s += this.v * dt;
    const geared = this.v / VMAX[n] * max * (1 + .1 * this.slip); let target = n === 1 && this.thr > .1 ? Math.max(geared, K.start[0] + K.start[1] * this.thr * clamp(1 - this.v / 25)) : Math.max(geared, K.idle);
    if (this.shift > 0) this.shift -= dt;
    this.rpm += (target - this.rpm) * (1 - Math.exp(-dt / (this.shift > -.03 ? .011 : .02)));
    this.lim = this.rpm > K.limit[0] ? 1 : 0; if (this.rpm > K.limit[1]) this.rpm = K.limit[1];
    if (auto && this.t - this.last > .13) {
      if (this.rpm > K.up && n < VMAX.length - 1 && this.thr > .5 && this.shift <= 0) { this.gear++; this.shift = K.shift; this.last = this.t; this.ev.push('upshift'); }
      else if (this.brk > .3 && n > 1 && this.v / VMAX[n - 1] * max < K.down[0]) { this.gear--; this.last = this.t; if (K.drop) this.shift = K.drop; this.ev.push('downshift'); }
      else if (this.thr > .3 && n > 1 && this.v / VMAX[n - 1] * max < K.down[1]) { this.gear--; this.last = this.t; if (K.drop) this.shift = K.drop; this.ev.push('downshift'); }
    }
    return this;
  }
  state(dt, extra) { return Object.assign(this.st, { rpm: this.rpm, throttle: this.shift > 0 && !(this.kind.drop && this.brk > .3) ? 1 : this.thr, torque: this.shift > 0 ? 0 : this.kind.torque(this.rpm) * this.thr * (1 - this.cut) - this.kind.eng * (1 - this.thr) * this.rpm / this.kind.max, cut: this.kind.drop && this.shift > 0 ? 1 : this.cut, limiter: !!this.lim, shifting: this.shift > 0, gear: this.gear, clutch: 1, speed: this.v, slipLong: this.brk > .5 ? .25 * this.brk + .5 * clamp(1 - this.v / 40) : this.slip, slipLat: 0, tyreLoad: 1, surface: 'asphalt', roughness: .15, wallL: 60, wallR: 60, height: 0, tunnel: 0, crowd: 0, river: 0, trackside: null, dt }, extra); }
}

// Drives LAP: brakes for the slow end of each stretch. Returns { state, events, name }.
export class LapDemo {
  constructor(v = 0) { this.d = new Driver({ v, gear: 1 }); this.i = 0; this.at = 0; this.w = 0; }
  frame(dt) {
    const d = this.d, g = LAP[this.i], n = LAP[(this.i + 1) % LAP.length], left = g.len - (d.s - this.at), vc = g.v / 3.6, mu = g.surface === 'cobble' ? .8 : 1; d.mu = mu;
    const need = (d.v * d.v - vc * vc) / 2 / Math.max(left, 1), brake = need > Math.min(23, .85 * d.kind.brake) * mu ? 1 : 0, corner = left < 26; const ev = d.ev; ev.length = 0;
    if (left < 0) { this.at += g.len; this.i = (this.i + 1) % LAP.length; const e = LAP[this.i].ev; if (e) ev.push(...e); }
    for (let k = 0; k < 4; k++) d.step(dt / 4, brake ? 0 : corner ? .35 : clamp(1.25 - Math.max(0, 22 - (d.s - this.at)) / 22), brake);
    this.w += dt; const sway = Math.sin(this.w * .9) * 1.2, gap = Math.sin(d.s / 41) > .93;             // side streets open now and then
    const bl = clamp(1 - left / 30) * .5, mix = (a, b) => (a || 0) + ((b || 0) - (a || 0)) * bl;
    const state = d.state(dt, { slipLat: corner ? .55 : Math.max(0, .5 - (d.s - this.at) / 50), surface: corner && g.surface === 'asphalt' && left < 14 ? 'kerb' : g.surface, tyreLoad: 1 + (d.v / 80) ** 2 * .8, wallL: gap ? 45 : Math.max(1.5, mix(g.wallL, n.wallL) + sway), wallR: Math.max(1.5, mix(g.wallR, n.wallR) - sway), height: mix(g.height, n.height), tunnel: g.tunnel ? clamp((g.len - left) / 15) * clamp(left / 15) : 0, crowd: mix(g.crowd, n.crowd), river: mix(g.river, n.river) });
    return { state, events: ev, name: g.n };
  }
}
