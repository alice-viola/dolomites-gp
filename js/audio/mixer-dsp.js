// The whole game sound as one pure DSP object: control smoothing, V10, views (microphones), space, effects, ducking, compressor, limiter.
// The same code runs in the AudioWorklet and in node (tools/audio/render.mjs).
import { SINE, clamp, lerp, smooth, db, pole, fade, Rng, Biquad, Modes } from './dsp.js';
import { V10 } from './engine-dsp.js';
import { Street, FlyBy } from './space-dsp.js';
import { Road, Wind, Ambience, Shots, Rain } from './fx-dsp.js';

// Packed state: one Float32Array per game frame.
export const FIELDS = ['rpm', 'throttle', 'torque', 'cut', 'clutch', 'speed', 'slipLong', 'slipLat', 'tyreLoad', 'roughness', 'wallL', 'wallR', 'height', 'tunnel', 'crowd', 'river', 'tsDist', 'tsRadial', 'tsPan', 'rain', 'limiter', 'shifting', 'gear', 'surface', 'track', 'dt'];
const F = Object.fromEntries(FIELDS.map((k, i) => [k, i])), SURF = ['asphalt', 'cobble', 'grass', 'kerb'], RAMPED = F.limiter;
// Lowest, highest and default value of the first 20 fields: whatever the game sends, the sound never breaks.
const LOW = [0, 0, -900, 0, 0, 0, 0, 0, 0, 0, .3, .3, 0, 0, 0, 0, 1, -200, -1, 0], HIGH = [21000, 1, 900, 1, 1, 140, 2, 2, 4, 1, 60, 60, 80, 1, 1, 1, 2000, 200, 1, 1], DEF = [0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 60, 60, 0, 0, 0, 0, 60, 0, 0, 0];
const num = (v, i) => typeof v === 'number' && v === v ? clamp(i === F.slipLong || i === F.slipLat ? Math.abs(v) : v, LOW[i], HIGH[i]) : DEF[i];
export function pack(s, out) {
  for (let i = 0; i < RAMPED; i++) out[i] = num(s[FIELDS[i]], i);
  const t = s.trackside; out[F.track] = t ? 1 : 0; if (t) { out[F.tsDist] = num(t.dist, F.tsDist); out[F.tsRadial] = num(t.radialSpeed, F.tsRadial); out[F.tsPan] = num(t.pan, F.tsPan); }
  out[F.limiter] = +!!s.limiter; out[F.shifting] = +!!s.shifting; out[F.gear] = clamp(s.gear | 0, 0, 7); out[F.surface] = Math.max(0, SURF.indexOf(s.surface)); out[F.dt] = s.dt > 0 && s.dt < 1 ? s.dt : 1 / 60; return out;
}

// One virtual microphone per view. ex: exhaust level, side: opposite bank, lag: its extra path (ms), skew: listener off the centre line (ms), corner/air/top: treble shelf (Hz, gain) and roll-off, weight: low body below engine order 2.5, inn/inC: intake level and corner,
// form/pres: the scream. Exhaust and airbox are tuned for about 18,000 rpm, so they ring at fixed 1480 and 2950 Hz (dB at full load) while the orders sweep through.
// The two banks fire in turn: what both exhausts have in common is order 5, 10, 15 ... (the scream), what differs is order 2.5, 7.5 ... (the hollow half). Seen from the centre line only a little of the second is left; next to the car the exhausts are heard one after the other and it comes out.
// mech, clat, body: gears, valve train, chassis, drive: overload of the microphone, dense: how hard the waveform is pressed at the same loudness, wide: intake width, lf/hf: wind, wet: share of the street, along: distance to the car, car: tyres and impacts, out/pat: rain around the listener and its patter on helmet and bodywork.
export const VIEWS = {
  chase:     { ex: 1,   side: .62, lag: 0.025, skew: 0.04, corner: 3800, air: 4.2, top: 18000, pres: 5, form: 4, weight: 1.1, inn: 0.45, inC: 4200, mech: .16, clat: .30, body: 0.17, drive: 1.0, dense: 45, wide: .5, lf: .11, hf: .20, wet: 1,   along: 6,  car: 1,   out: 1, pat: 0, gain: 0.95 },
  tcam:      { ex: 1,  side: .70, lag: 0.02, skew: 0.04, corner: 4200, air: 3.6, top: 18000, pres: 6, form: 4, weight: 2.0,  inn: 1.0, inC: 6500, mech: .55, clat: .35, body: 0.36, drive: 1.5, dense: 20, wide: 0.6, lf: .42, hf: .40, wet: .7,  along: 3,  car: .7,  out: 0.8, pat: 0.75, gain: 0.95 },
  cockpit:   { ex: 0.6, side: .80, lag: .02, skew: 0.04, corner: 2300, air: 1.8, top: 14000,  pres: 5, form: 3,  weight: 2.2, inn: 0.80, inC: 5200, mech: .80, clat: .45, body: 0.72, drive: 1.2, dense: 20, wide: 0.5, lf: .80, hf: .30, wet: .45, along: 3,  car: .8,  out: 0.45, pat: 1, gain: 1.05 },
  trackside: { ex: 1.1, side: 0.8, lag: 0.02, skew: 0.03, corner: 4600, air: 2.0, top: 16000, pres: 5, form: 4, weight: 1.0, inn: 0.45, inC: 4200, mech: .05, clat: .20, body: .10, drive: 1.0, dense: 3, wide: 0,  lf: .10, hf: .30, wet: .8,  along: 10, car: .8,  out: 1, pat: 0, gain: 0.93 },
  menu:      { ex: .8,  side: .8,  lag: .05, skew: .06, corner: 1000, air: .10, top: 3500,  pres: 0, form: 0, weight: 1.0, inn: .15, inC: 1200, mech: .03, clat: .20, body: .10, drive: .8, dense: 1,  wide: .2, lf: 0,   hf: 0,   wet: .9,  along: 25, car: .4,  out: 1, pat: 0, gain: 1.25 },
};
const VK = Object.keys(VIEWS.chase), V = Object.fromEntries(VK.map((k, i) => [k, i])), table = name => Float64Array.from(VK, k => VIEWS[name][k]), CH = 32, MESH = [15, 15, 17, 19, 21, 23, 24, 25];

// Soft clip x / sqrt(1 + x^2), times 1.818, without false tones: the mean of the curve over two half steps between samples (s1 to m to s2) instead of single points.
// q[o..o+2]: the last three samples, q[o+3]: sqrt(1 + s1^2)
const press = (q, o, x) => { const s0 = q[o], s1 = q[o + 1], s2 = q[o + 2], m = .5625 * (s1 + s2) - .0625 * (s0 + x), a = q[o + 3], b = Math.sqrt(1 + m * m), c = Math.sqrt(1 + s2 * s2); q[o] = s1; q[o + 1] = s2; q[o + 2] = x; q[o + 3] = c; return .909 * ((s1 + m) / (a + b) + (m + s2) / (b + c)); };

export class GameSound {
  constructor(sr, seed = 7) {
    this.sr = sr; this.eng = new V10(sr, { seed }); this.street = new Street(sr); this.fly = new FlyBy(sr); this.road = new Road(sr); this.wind = new Wind(sr); this.amb = new Ambience(sr); this.rain = new Rain(sr); this.shots = new Shots(sr); this.rng = new Rng(seed + 90);
    const f = n => new Float64Array(n), b = () => new Float32Array(CH);
    this.cur = f(FIELDS.length); this.tgt = f(FIELDS.length); this.stp = f(FIELDS.length); this.left = 0; this.dt = 1 / 60; this.quiet = 1e9; this.live = 0;
    const idle = pack({ rpm: 0 }, new Float32Array(FIELDS.length)); this.cur.set(idle); this.tgt.set(idle);
    this.v = table('chase'); this.vt = table('chase'); this.view = 'chase'; this.vol = { master: 1, engine: 1, effects: 1, ambience: 1 }; this.vs = { ...this.vol };
    this.t = 0; this.tick = 3; this.tsD = 60; this.sgn = 1; this.cutTo = 0; this.rpm = 0; this.blip = 0; this.blipT = 0; this.shiftT = 0; this.sinceUp = 9; this.sinceDown = 9; this.lim = 0; this.osc = 0; this.oscP = 0; this.hunt = 0; this.surge = 0; this.jit = 0; this.tcP = 0; this.over = 0; this.pops = 0; this.tcJ_ = 0; this.limJ = 0; this.limD = 0; this.live_ = 0; this.wasShift = false; this.wasCut = 0;
    this.L = b(); this.R = b(); this.S = b(); this.eL = b(); this.eR = b(); this.fL = b(); this.fR = b(); this.aL = b(); this.aR = b(); this.nil = b(); this.X = b(); for (const k of ['l', 'r', 'il', 'ir', 'cx', 'cb', 'nz']) this[k] = f(CH);
    this.dl = [new Float32Array(1024), new Float32Array(1024)]; this.asp = 0; this.dw = 0; this.z = f(24); this.agc = 0; this.den = 1; this.lf = 0; this.q = f(8).fill(0); this.q[3] = this.q[7] = 1; this.lvl = 0; this.duck = 0; this.fl1 = f(3).fill(1);
    this.hp = [new Biquad(sr).hp(38), new Biquad(sr).hp(38)]; this.top = [new Biquad(sr).lp(16500, .6), new Biquad(sr).lp(16500, .6)]; this.pL = new Biquad(sr); this.pR = new Biquad(sr); this.qL = new Biquad(sr); this.qR = new Biquad(sr); this.tin = new Modes(sr, [[1850, 7, 1], [2900, 9, 1], [4150, 9, .9], [5700, 8, .7]]); this.cab = new Modes(sr, [[78, 2.5, 1], [138, 3, .9], [226, 3.5, .8], [352, 4, .6]]);
    this.ce = 0; this.cg = 1; this.m = f(6); this.LA = Math.round(.0016 * sr); this.la = [new Float32Array(512), new Float32Array(512)]; this.lw = 0; this.pk = 0; this.pm = 0; this.lg = 1; this.hold = 0; this.meter = f(4);
  }
  // ---- control side ----
  setState(p) {
    const { cur, tgt, stp, sr } = this, d = p[F.dt]; if (d > .001 && d < .2) this.dt += (d - this.dt) * .15; this.quiet = 0;
    const jump = !this.live; this.live = 1; const n = Math.max(1, Math.round(clamp(this.dt * 1.15, .006, .08) * sr / CH));
    if (p[F.track]) {                                                                       // trackside: positive radial speed = moving away (a game with the opposite sign is noticed and corrected)
      const go = p[F.tsDist] - this.tsD, vr = p[F.tsRadial]; this.tsD = p[F.tsDist];
      if (tgt[F.track] && Math.abs(vr) > 5 && Math.abs(go) > .05 && Math.abs(go) < 12) this.sgn += ((go * vr > 0 ? 1 : -1) - this.sgn) * .15;
      const flip = this.sgn < -.3 ? -1 : 1; p[F.tsRadial] = vr * flip;
      if (!tgt[F.track] || Math.abs(go - vr * flip * d) > 6) { this.cutTo = p[F.tsDist]; cur[F.tsDist] = p[F.tsDist]; cur[F.tsRadial] = p[F.tsRadial]; cur[F.tsPan] = p[F.tsPan]; }
    }
    for (let i = 0; i < RAMPED; i++) { tgt[i] = p[i]; if (jump && i !== F.rpm) cur[i] = p[i]; stp[i] = (tgt[i] - cur[i]) / n; } for (let i = RAMPED; i < FIELDS.length; i++) cur[i] = tgt[i] = p[i]; this.left = n;
  }
  setView(v, snap) { if (VIEWS[v]) { this.view = v; this.vt = table(v); if (snap) this.v.set(this.vt); } }
  setVolume(o) { for (const k in this.vol) if (Number.isFinite(o[k])) this.vol[k] = clamp(o[k], 0, 2); }
  // Half the oversampling: a little more grit at the very top, almost half the engine's cost.
  economy() { const a = this.eng; if (a.os < 3) return false; const b = this.eng = new V10(this.sr, { os: a.os / 2 }); Object.assign(b.k, a.k); for (const q of ['th', 'rpm', 'fill', 'load', 'thr', 'over', 'cg', 'drive', 'wheel', 'mesh']) b[q] = a[q]; return true; }
  tune({ k, view }) { if (k) Object.assign(this.eng.k, k); if (view) { Object.assign(VIEWS[this.view], view); this.setView(this.view); } }
  event(name, g = 1, pan = 0) {
    g = Number.isFinite(g) ? clamp(g, 0, 2) : 1; pan = Number.isFinite(pan) ? clamp(pan, -1, 1) : 0;
    const { shots: s, amb, eng, rng } = this, r = () => .85 + .3 * rng.uni();
    switch (name) {
      case 'upshift': this.shiftT = .034; this.sinceUp = 0; s.hit('clunk', .7 * g, 0); break;
      case 'downshift': this.sinceDown = 0; this.blipT = .1; s.hit('clunk', 1 * g, 0); this.pops = 2 + (rng.uni() * 3 | 0); break;
      case 'backfire': eng.bang(rng.uni() < .5 ? 0 : 1, 2.2 * g * r()); eng.bang(rng.uni() < .5 ? 0 : 1, 1.2 * g * r()); s.hit('boom', .55 * g, pan); break;
      case 'wall': s.hit('wall', g * r(), pan); if (g > .6) s.hit('scrape', g * .5, pan); break;
      case 'scrape': case 'bottom': case 'kerbhit': s.hit(name, g * r(), pan); break;
      case 'land': s.hit('land', g * r(), pan); if (g > .7) s.hit('bottom', g * .5, pan); break;
      case 'lightbeep': s.tone(740, .16 * g, .22, .03); break;
      case 'lightsout': s.tone(1480, .17 * g, .5, .09); s.tone(1484, .08 * g, .5, .09); break;
      case 'ui': s.tone(1900, .05 * g, .006, .018, 0, .5, .2, pan); s.tone(2850, .03 * g, .004, .012); break;
      case 'bestlap': [1318.5, 1661.2, 1975.5, 2637].forEach((f, i) => { s.tone(f, .09 * g, .01, .5 + i * .12, i * .095, .35, .22); }); break;
      case 'bell': amb.bell(1.5 * g, pan); break;
      case 'pigeons': amb.pigeons(g, pan); break;
      case 'caralarm': amb.alarm(g, pan); break;
      case 'crowdcheer': amb.cheer = Math.min(1.6, amb.cheer + 1.1 * g); break;
      case 'startermotor': s.starter(); break;
    }
  }

  process(outL, outR, n) { for (let i = 0; i < n; i += CH) { const m = Math.min(CH, n - i); this.chunk(m); outL.set(m === CH ? this.L : this.L.subarray(0, m), i); outR.set(m === CH ? this.R : this.R.subarray(0, m), i); } }

  chunk(n) {
    const { sr, cur, stp, tgt, eng, v, vs, vol, rng, L, R, S, eL, eR, fL, fR, aL, aR, z } = this, dt = n / sr; this.t += dt; this.quiet += dt;
    if (this.left > 0) { if (--this.left) for (let i = 0; i < RAMPED; i++) cur[i] += stp[i]; else for (let i = 0; i < RAMPED; i++) cur[i] = tgt[i]; }
    { const k = 1 - Math.exp(-dt / .07), vt = this.vt, kv = 1 - Math.exp(-dt / .03); for (let i = 0; i < vt.length; i++) v[i] += (vt[i] - v[i]) * k; vs.master += (vol.master - vs.master) * kv; vs.engine += (vol.engine - vs.engine) * kv; vs.effects += (vol.effects - vs.effects) * kv; vs.ambience += (vol.ambience - vs.ambience) * kv; }
    const menu = this.view === 'menu', lost = this.quiet > .5;                              // no updates: idle in the menu, silence elsewhere (tab hidden, loading)
    const spd = lost ? 0 : cur[F.speed], thr0 = lost ? 0 : cur[F.throttle], ts = cur[F.track] && this.view === 'trackside' && !lost;
    this.controls(dt, spd, thr0, lost && menu ? 4500 : lost ? 0 : cur[F.rpm], lost);
    this.live_ += ((lost && !menu ? 0 : 1) - this.live_) * (1 - Math.exp(-dt / .12));
    { const q = ts ? clamp(cur[F.tsRadial] / Math.max(12, spd), -1, 1) : 1; this.asp += (Math.sqrt(1 - q * q) - this.asp) * (1 - Math.exp(-dt / .03)); }
    eng.run(n, this.rpm); this.voice(n);
    L.fill(0); R.fill(0); fL.fill(0); fR.fill(0); aL.fill(0); aR.fill(0);

    // car effects
    const wet = cur[F.rain], open = wet * (1 - cur[F.tunnel]); this.road.dry = 1 - .6 * open; this.road.set(spd, cur[F.slipLong], cur[F.slipLat], cur[F.tyreLoad], cur[F.surface] | 0, cur[F.roughness], dt); const ex = this.X.fill(0);
    this.road.run(fL, fR, ex, n); this.shots.run(fL, fR, ex, n, this.rpm); const gx = vs.effects * v[V.car], ge = vs.engine;
    const { amb } = this; amb.crowd += (cur[F.crowd] - amb.crowd) * .02; amb.river = cur[F.river]; amb.v = spd; amb.run(aL, aR, S.fill(0), n);
    this.rain.set(wet, cur[F.tunnel], spd, v[V.pat], v[V.out], this.duck, dt); this.rain.run(aL, aR, fL, fR, ex, n);
    let e2 = 0; for (let i = 0; i < n; i++) { const a = eL[i], b = eR[i]; e2 += a * a + b * b; }
    { const loud = Math.min(1, Math.sqrt(e2 / n) * 6.5) * (.35 + .65 * eng.load); this.duck += (loud - this.duck) * (1 - Math.exp(-dt / (loud > this.duck ? .02 : .35))); }
    const dx = gx * .8 * (1 - .72 * this.duck), da = vs.ambience * (1 - .72 * this.duck);
    if (ts) {                                                                               // everything the car makes travels to the camera
      const send = this.nil, rec = clamp(cur[F.tsRadial] / Math.max(12, spd), -1, 1), dirE = .78 + .32 * rec;   // the exhausts point backwards: the scream opens up as the car passes
      const kd = pole(lerp(3600, 14000, smooth(-1, .3, rec)), sr); for (let i = 0; i < n; i++) { z[20] += kd * ((eL[i] + eR[i]) * .62 * dirE - z[20]); send[i] = z[20] * ge + (fL[i] + fR[i]) * .5 * dx; }
      if (this.cutTo) { this.fly.cut(this.cutTo, cur[F.tsRadial], spd); this.cutTo = 0; } this.fly.set(cur[F.tsDist], cur[F.tsRadial], cur[F.tsPan], spd, dt); this.fly.run(send, L, R, n); for (let i = 0; i < n; i++) S[i] = S[i] * da + send[i];
    } else { this.fly.feed(eL, eR, n); for (let i = 0; i < n; i++) { L[i] = eL[i] * ge + fL[i] * dx; R[i] = eR[i] * ge + fR[i] * dx; S[i] = (eL[i] + eR[i]) * .5 * ge + ex[i] * dx + S[i] * da; } }
    if ((this.tick = this.tick + 1 & 3) === 0) this.street.set(cur[F.wallL], cur[F.wallR], menu ? 12 : cur[F.height], cur[F.tunnel], v[V.along], spd, v[V.wet] * (1 + .15 * open), dt * 4); this.street.run(S, L, R, n);
    for (let i = 0; i < n; i++) { L[i] += aL[i] * da; R[i] += aR[i] * da; }
    this.wind.set(ts ? 10 : spd, v[V.lf] * vs.effects, v[V.hf] * vs.effects); this.wind.run(L, R, n);
    this.master(n);
  }

  // Driver aids and driveline: turns game state into what each cylinder does.
  controls(dt, spd, thr0, rpm0, lost) {
    const { cur, eng, rng } = this; this.sinceUp += dt; this.sinceDown += dt;
    // auto-blip: rev match on a downshift even if the game keeps the throttle closed
    if (this.blipT > 0) this.blipT -= dt; this.blip += ((this.blipT > 0 ? .8 : 0) - this.blip) * (1 - Math.exp(-dt / (this.blipT > 0 ? .008 : .022)));
    const thr = clamp(Math.max(thr0, this.blip)); this.shiftT -= dt;
    const shift = this.shiftT > 0 || (cur[F.shifting] && this.sinceUp > .12);
    if (!shift && this.wasShift) { this.osc = 1; this.oscP = 0; } this.wasShift = shift;      // the drivetrain winds up when the torque comes back
    this.osc *= Math.exp(-dt / .075); this.oscP += dt * 17;
    // hard limiter: whole-engine cuts at about 19 Hz, never quite regular
    let cutAll = shift ? 1 : 0; if (cur[F.limiter] && !lost) { this.lim -= dt; if (this.lim < -.021 * (1 + .25 * this.limJ)) { this.limJ = rng.next(); this.lim = .03 * (1 + .25 * rng.next()); } } else { this.lim = .01; this.limJ = 0; }
    this.limD += ((cur[F.limiter] && this.lim < 0 ? 1 : 0) - this.limD) * (1 - Math.exp(-dt / .012));
    // traction control: whole cylinders are cut in patterns that hold for a few engine cycles, alternating between hard and soft about 20 times a second. That is the growling stutter.
    const cut = lost ? 0 : cur[F.cut]; this.tcP += dt * (21 + 6 * this.tcJ_); if (this.tcP >= 1) { this.tcP -= 1; this.tcJ_ = rng.next(); } const limOn = cur[F.limiter] && !lost, tc = limOn ? (this.lim < 0 ? .5 : .1) : cut > .01 ? Math.round(10 * clamp(cut * (this.tcP < .5 ? 1.35 : .65) + .03)) / 10 : 0; eng.soft = !!cur[F.limiter];
    const over = thr < .035 && rpm0 > 6200; this.over += ((over ? 1 : 0) - this.over) * (1 - Math.exp(-dt / .012));
    const idle = smooth(7000, 5200, rpm0), ft = Math.max(thr ** .85, (.15 + .06 * this.hunt) * idle, over ? .06 : .1); eng.fill += (ft - eng.fill) * (1 - Math.exp(-dt * Math.max(rpm0, 1500) / 26));
    eng.thr = Math.max(thr, .06 * idle); eng.load += (eng.fill - eng.load) * (1 - Math.exp(-dt / .05)); eng.cut = tc; eng.cutAll = cutAll; eng.over = this.over;
    eng.drive = clamp(.18 + Math.abs(cur[F.torque]) / 330 * (.25 + .75 * cur[F.clutch]), .18, 1.1) * smooth(300, 3000, rpm0); eng.wheel = spd / 2.073; eng.mesh = MESH[clamp(cur[F.gear], 0, 7) | 0] || 15;
    this.hunt += (rng.next() * 2.6 - this.hunt) * (1 - Math.exp(-dt / .1)); this.surge += (rng.next() * 9 - this.surge) * (1 - Math.exp(-dt / .4)); this.jit += (rng.next() * 3 - this.jit) * (1 - Math.exp(-dt / .008));
    const wob = 1 + (this.hunt * .02 + this.surge * .014) * idle + this.hunt * .0007 + this.jit * .00045 + this.osc * .011 * Math.sin(2 * Math.PI * this.oscP) - .014 * this.limD, tgt = rpm0 * wob;
    this.rpm += (tgt - this.rpm) * (1 - Math.exp(-dt / .0045));
    if (this.pops > 0 && this.sinceDown > .09 && rng.uni() < dt * 28) { this.pops--; eng.bang(rng.uni() < .5 ? 0 : 1, .5 + 1.1 * rng.uni()); if (rng.uni() < .4) this.shots.hit('boom', .22, 0); }
    if (this.wasCut && !cutAll && this.sinceUp < .2 && rpm0 > 9000) this.shots.hit('boom', .3 + .25 * thr, 0); this.wasCut = cutAll;     // the crack of an upshift
  }

  // Engine stems through the microphone of the current view: eL, eR.
  voice(n) {
    const { eng, v, sr, z, eL, eR, rng, cab, tin, l, r, il, ir, cx, cb, nz } = this, da = this.dl[0], db_ = this.dl[1], F1 = this.fl1, { exA, exB, inM, inS, mech, clat, body } = eng; let w = this.dw;
    const sway = 1 + .22 * this.surge, t1 = v[V.lag] * sway * sr / 1000 + 1, i1 = t1 | 0, f1 = t1 - i1, t2 = (v[V.skew] * (2 - sway) + 1.5 * this.asp) * sr / 1000 + 1, i2 = t2 | 0, f2 = t2 - i2, t3 = t1 + t2 - 1, i3 = t3 | 0, f3 = t3 - i3;       // opposite bank, off-axis listener
    const kc = pole(v[V.corner], sr), kt = pole(v[V.top], sr), kw = pole(clamp(this.rpm * 2.4 / 60, 220, 760), sr), ki = pole(v[V.inC], sr), kr = pole(190, sr), kfl = 1 - Math.exp(-n / sr / .03), fl = eng.flow;
    F1[0] += (1 + rng.next() * .8 - F1[0]) * kfl; F1[1] += (1 + rng.next() * .8 - F1[1]) * kfl; F1[2] += (1 + rng.next() * .6 - F1[2]) * kfl; const fA = F1[0], fB = F1[1];
    // the exhaust gets louder steadily from idle to the limiter, without the dip at 12,000 rpm that the pipes would give
    const air = 1 + (v[V.air] - 1) * (v[V.air] > 1 ? smooth(6500, 13000, this.rpm) * (.1 + .9 * eng.load) : 1), 
      even = 1.35 * Math.max(0, air - 1) + (2.7 + 4.1 * smooth(15800, 11600, this.rpm) - 5 * smooth(10000, 6500, this.rpm)) * (.2 + .8 * Math.sqrt(eng.load)), gx = v[V.ex] * 4.6 * db(-even) * (1 - .2 * this.over), gi = v[V.inn] * .5 * F1[2] * (.2 + .8 * smooth(.03, .75, eng.thr)), gm = v[V.mech] * .5, gr = v[V.clat] * .22 * (1 + 1.5 * smooth(8500, 4800, this.rpm) * (1 - eng.load)), gb = v[V.body] * 1.1, gb2 = .07 * v[V.body], wd = v[V.wide], side = v[V.side] * (.55 + .45 * Math.sqrt(eng.load)), wt = v[V.weight] * 1.1, rum = fl * fl * v[V.weight] * 5, dr = v[V.drive] * (.78 + .22 * eng.load), dd = dr * (this.den += ((eng.cutAll > .5 ? 1 : lerp(Math.min(8, v[V.dense]), v[V.dense], eng.load * eng.load)) - this.den) * (1 - Math.exp(-n / sr / .003)));      // the pause of a gear change stays a pause
    for (let i = 0; i < n; i++) {
      da[w] = exA[i] * fA; db_[w] = exB[i] * fB;
      const a = da[w], p1 = w - i1, a1 = da[p1 & 1023], ad = a1 + f1 * (da[(p1 - 1) & 1023] - a1), p2 = w - i2, b2 = db_[p2 & 1023], b = b2 + f2 * (db_[(p2 - 1) & 1023] - b2), p3 = w - i3, b3 = db_[p3 & 1023], bd = b3 + f3 * (db_[(p3 - 1) & 1023] - b3); w = (w + 1) & 1023;
      const x = (a + bd * side) * gx, y = (b + ad * side) * gx; z[0] += kc * (x - z[0]); z[1] += kc * (y - z[1]);
      z[2] += kt * (z[0] + air * (x - z[0]) - z[2]); z[3] += kt * (z[1] + air * (y - z[1]) - z[3]); z[12] += kt * (z[2] - z[12]); z[13] += kt * (z[3] - z[13]); l[i] = z[12]; r[i] = z[13];
      const im = inM[i] * gi, is = inS[i] * wd * gi; z[8] += ki * (im + is - z[8]); z[9] += ki * (im - is - z[9]); il[i] = z[8]; ir[i] = z[9]; cx[i] = body[i] * gb + (z[8] + z[9]) * gb2; cb[i] = mech[i] * gm + clat[i] * .35 * gr;
    }
    this.dw = w; const sc = .3 + .7 * Math.sqrt(eng.load); this.pL.peak(2950, 1.3, v[V.pres] * sc).run(l, n); this.pR.peak(2950, 1.3, v[V.pres] * sc).run(r, n); this.qL.peak(1480, 1.8, v[V.form] * sc).run(l, n); this.qR.peak(1480, 1.8, v[V.form] * sc).run(r, n);
    cab.mix(cx, cb, n, 1.6); tin.mix(clat, cb, n, gr); rng.fill(nz, n);
    // slow gain control like a camera microphone; it ignores single bangs, and the scream above 13,000 rpm is allowed to win
    const ka = fade(.05, sr), kq = fade(.45, sr), scream = 1 + (.22 * smooth(9500, 12000, this.rpm) + .28 * smooth(13000, 17500, this.rpm)) * eng.load + (.52 * (1 - eng.load) + 1.66 * smooth(7500, 5000, this.rpm)) * (1 - eng.load), g1 = .28 * Math.exp(-.17 * Math.log(this.lvl * .5 + 3e-5)) * v[V.gain] * scream, g0 = this.agc || g1, dg = (g1 - g0) / n; let g = g0, lv = this.lvl; this.agc = g1;
    // pressing the waveform harder must not lift the quiet parts: the level after the soft clip is set to what the plain microphone would give
    const X = g1 * Math.sqrt(this.lf * .5), o1 = v[V.drive] ** -.6 * dr / dd * Math.sqrt(1 + (.5 * X * dd) ** 2) / (1 + .5 * X * dr) * db(-2.6 * Math.log(Math.max(1, v[V.dense] / 8)) * eng.load * eng.load * smooth(6500, 10500, this.rpm)), kh = pole(45, sr), k1 = fade(.006, sr), k2 = fade(.05, sr), o0 = this.od || o1, dO = (o1 - o0) / n; const q = this.q; let od = o0, lf = this.lf; this.od = o1;
    for (let i = 0; i < n; i++) {
      let x = l[i], y = r[i]; z[4] += kw * (x - z[4]); z[5] += kw * (y - z[5]); z[6] += kr * (nz[i] - z[6]); z[7] += kr * (z[6] - z[7]); const low = z[7] * rum + cb[i]; z[14] += kw * (z[4] - z[14]); z[15] += kw * (z[5] - z[15]); x += z[14] * wt + low + il[i]; y += z[15] * wt + low + ir[i];
      let e = x * x + y * y; const cap = 7 * lv + 2e-5; if (e > cap) e = cap; lv += (e > lv ? ka : kq) * (e - lv); g += dg; od += dO; z[16] += kh * (x - z[16]); z[17] += kh * (y - z[17]); x -= z[16]; y -= z[17]; const e1 = x * x + y * y; lf += (e1 > lf ? k1 : k2) * (e1 - lf); eL[i] = press(q, 0, x * g * dd * .55) * od; eR[i] = press(q, 4, y * g * dd * .55) * od;
    }
    this.lvl = lv; this.lf = lf;
  }

  // High-pass, gentle bus compressor, look-ahead limiter that also sees the peaks between the samples, soft clip as a safety net.
  master(n) {
    const { L, R, sr, LA, m } = this, l0 = this.la[0], r0 = this.la[1], out = this.vs.master * this.live_, rel = Math.exp(-1 / (.012 * sr)), ka = fade(.012, sr), kr = fade(.16, sr), kg = fade(.0004, sr), ks = fade(.03, sr), kt = fade(.2, sr); let { ce, lw, pk, pm, lg } = this;
    this.hp[0].run(L, n); this.hp[1].run(R, n); this.top[0].run(L, n); this.top[1].run(R, n);
    const c0 = this.cg, c1 = ce > .06 ? Math.exp(-.2 * Math.log(ce / .06)) : 1, dc = (c1 - c0) / n; let c = c0; this.cg = c1;
    for (let i = 0; i < n; i++) {
      let l = L[i], r = R[i]; const p2 = l * l + r * r; ce += (p2 > ce ? ka : kr) * (p2 - ce); c += dc; l *= c; r *= c; l = l > .7 ? .7 + (l - .7) / (1 + (l - .7) * 2) : l < -.7 ? -.7 + (l + .7) / (1 - (l + .7) * 2) : l; r = r > .7 ? .7 + (r - .7) / (1 + (r - .7) * 2) : r < -.7 ? -.7 + (r + .7) / (1 - (r + .7) * 2) : r;      // cracks and bangs saturate instead of ducking everything else
      const a = Math.abs(l), b = Math.abs(r), hl = Math.abs(.5625 * (m[1] + m[2]) - .0625 * (m[0] + l)), hr = Math.abs(.5625 * (m[4] + m[5]) - .0625 * (m[3] + r)), p = Math.max(a, b, hl, hr);
      m[0] = m[1]; m[1] = m[2]; m[2] = l; m[3] = m[4]; m[4] = m[5]; m[5] = r;
      pk = p > pk ? p : pk * rel; pm += (pk > pm ? ks : kt) * (pk - pm); const e = pk > pm ? pk : pm, tg = e > .75 ? .75 / e : 1; lg += kg * (tg - lg) * (tg < lg ? 1 : .3);
      l0[lw & 511] = l; r0[lw & 511] = r; const o = (lw - LA) & 511; l = l0[o] * lg; r = r0[o] * lg; lw = (lw + 1) & 511;
      l = l > .8 ? .8 + (l - .8) / (1 + (l - .8) * 9) : l < -.8 ? -.8 + (l + .8) / (1 - (l + .8) * 9) : l; r = r > .8 ? .8 + (r - .8) / (1 + (r - .8) * 9) : r < -.8 ? -.8 + (r + .8) / (1 - (r + .8) * 9) : r;
      L[i] = l * out; R[i] = r * out;
    }
    this.ce = ce; this.lw = lw; this.pk = pk; this.pm = pm; this.lg = lg;
  }
}
