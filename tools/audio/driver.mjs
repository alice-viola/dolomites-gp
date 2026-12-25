// A small make-believe driver that produces plausible game states for the sound: used by render.mjs (node) and dev/audio.html (browser).
export const VMAX = [0, 108, 146, 186, 224, 260, 295, 330].map(k => k / 3.6);       // m/s at 19,000 rpm in each gear
const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x, G = 9.81;
const torque = rpm => 365 * clamp(.52 + .48 * Math.sin(Math.PI / 2 * clamp((rpm - 3500) / 13500)) - Math.max(0, rpm - 18000) / 9000);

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
  constructor({ v = 0, gear = 1, rpm = 4500, seed = 1 } = {}) { Object.assign(this, { v, gear, rpm, s: 0, thr: 0, brk: 0, shift: 0, cut: 0, lim: 0, t: 0, ev: [], slip: 0, hold: 0, seed }); this.last = -9; this.st = {}; }
  rnd() { this.seed = (this.seed * 16807) % 2147483647; return this.seed / 2147483647; }
  // want: throttle 0..1, brake 0..1; tc: traction control allowed
  step(dt, thr, brk, auto = true) {
    this.t += dt; const k = 1 - Math.exp(-dt / .025); this.thr += (thr - this.thr) * k; this.brk += (brk - this.brk) * k;
    const grip = (1.75 + 2.6 * (this.v / 85) ** 2) * G * (this.mu || 1), n = this.gear;
    let drive = this.shift > 0 ? 0 : torque(this.rpm) * this.thr / .33 * (19000 / 60 * 2 * Math.PI) / (VMAX[n] / .33) / 640;    // m/s2 at the wheels
    const want = drive; this.cut += ((drive > grip * .98 ? clamp(1 - grip * .98 / drive) : 0) - this.cut) * (1 - Math.exp(-dt / .03)); drive = Math.min(drive, grip * 1.02);
    this.slip += (clamp((want / grip - .9) * .8) - this.slip) * (1 - Math.exp(-dt / .05));
    const drag = 9.2 * (this.v / 92) ** 2 + .3, eb = (1 - this.thr) * 2.2 * (this.rpm / 19000) * (this.v > 5 ? 1 : 0);
    this.v = Math.max(0, this.v + (drive - drag - eb - this.brk * Math.min(48, grip * 1.05)) * dt); this.s += this.v * dt;
    const geared = this.v / VMAX[n] * 19000 * (1 + .1 * this.slip); let target = n === 1 && this.thr > .1 ? Math.max(geared, 9500 + 4500 * this.thr * clamp(1 - this.v / 25)) : Math.max(geared, 4500);
    if (this.shift > 0) this.shift -= dt;
    this.rpm += (target - this.rpm) * (1 - Math.exp(-dt / (this.shift > -.03 ? .011 : .02)));
    this.lim = this.rpm > 18950 ? 1 : 0; if (this.rpm > 19100) this.rpm = 19100;
    if (auto && this.t - this.last > .13) {
      if (this.rpm > 18650 && n < 7 && this.thr > .5 && this.shift <= 0) { this.gear++; this.shift = .035; this.last = this.t; this.ev.push('upshift'); }
      else if (this.brk > .3 && n > 1 && this.v / VMAX[n - 1] * 19000 < 17600) { this.gear--; this.last = this.t; this.ev.push('downshift'); }
      else if (this.thr > .3 && n > 1 && this.v / VMAX[n - 1] * 19000 < 13500) { this.gear--; this.last = this.t; this.ev.push('downshift'); }
    }
    return this;
  }
  state(dt, extra) { return Object.assign(this.st, { rpm: this.rpm, throttle: this.shift > 0 ? 1 : this.thr, torque: this.shift > 0 ? 0 : torque(this.rpm) * this.thr * (1 - this.cut) - 75 * (1 - this.thr) * this.rpm / 19000, cut: this.cut, limiter: !!this.lim, shifting: this.shift > 0, gear: this.gear, clutch: 1, speed: this.v, slipLong: this.brk > .5 ? .25 * this.brk + .5 * clamp(1 - this.v / 40) : this.slip, slipLat: 0, tyreLoad: 1, surface: 'asphalt', roughness: .15, wallL: 60, wallR: 60, height: 0, tunnel: 0, crowd: 0, river: 0, trackside: null, dt }, extra); }
}

// Drives LAP: brakes for the slow end of each stretch. Returns { state, events, name }.
export class LapDemo {
  constructor(v = 0) { this.d = new Driver({ v, gear: 1 }); this.i = 0; this.at = 0; this.w = 0; }
  frame(dt) {
    const d = this.d, g = LAP[this.i], n = LAP[(this.i + 1) % LAP.length], left = g.len - (d.s - this.at), vc = g.v / 3.6, mu = g.surface === 'cobble' ? .8 : 1; d.mu = mu;
    const need = (d.v * d.v - vc * vc) / 2 / Math.max(left, 1), brake = need > 23 * mu ? 1 : 0, corner = left < 26; const ev = d.ev; ev.length = 0;
    if (left < 0) { this.at += g.len; this.i = (this.i + 1) % LAP.length; const e = LAP[this.i].ev; if (e) ev.push(...e); }
    for (let k = 0; k < 4; k++) d.step(dt / 4, brake ? 0 : corner ? .35 : clamp(1.25 - Math.max(0, 22 - (d.s - this.at)) / 22), brake);
    this.w += dt; const sway = Math.sin(this.w * .9) * 1.2, gap = Math.sin(d.s / 41) > .93;             // side streets open now and then
    const bl = clamp(1 - left / 30) * .5, mix = (a, b) => (a || 0) + ((b || 0) - (a || 0)) * bl;
    const state = d.state(dt, { slipLat: corner ? .55 : Math.max(0, .5 - (d.s - this.at) / 50), surface: corner && g.surface === 'asphalt' && left < 14 ? 'kerb' : g.surface, tyreLoad: 1 + (d.v / 80) ** 2 * .8, wallL: gap ? 45 : Math.max(1.5, mix(g.wallL, n.wallL) + sway), wallR: Math.max(1.5, mix(g.wallR, n.wallR) - sway), height: mix(g.height, n.height), tunnel: g.tunnel ? clamp((g.len - left) / 15) * clamp(left / 15) : 0, crowd: mix(g.crowd, n.crowd), river: mix(g.river, n.river) });
    return { state, events: ev, name: g.n };
  }
}
