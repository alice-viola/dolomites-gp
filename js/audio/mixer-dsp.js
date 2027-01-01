// The whole game sound as one pure DSP object: control smoothing, engine, views (microphones), space, effects, ducking, compressor, limiter.
// The same code runs in the AudioWorklet and in node (tools/audio/render.mjs).
import { SINE, clamp, lerp, smooth, db, pole, fade, Rng, Biquad, Modes } from './dsp.js';
import { ENGINES } from './engines.js';
import { Engine } from './engine-dsp.js';
import { Voice, levelAt } from './voice-dsp.js';
import { Street, FlyBy } from './space-dsp.js';
import { Road, Wind, Ambience, Shots, Rain, Turbo, Cogs } from './fx-dsp.js';

// Packed state: one Float32Array per game frame.
export const FIELDS = ['rpm', 'throttle', 'torque', 'cut', 'clutch', 'speed', 'slipLong', 'slipLat', 'tyreLoad', 'roughness', 'wallL', 'wallR', 'height', 'tunnel', 'crowd', 'river', 'tsDist', 'tsRadial', 'tsPan', 'rain', 'boost', 'motor', 'limiter', 'shifting', 'gear', 'surface', 'track', 'dt'];
const F = Object.fromEntries(FIELDS.map((k, i) => [k, i])), SURF = ['asphalt', 'cobble', 'grass', 'kerb'], RAMPED = F.limiter;
// Lowest, highest and default value of the first 22 fields: whatever the game sends, the sound never breaks.
const LOW = [0, 0, -900, 0, 0, 0, 0, 0, 0, 0, .3, .3, 0, 0, 0, 0, 1, -200, -1, 0, 0, -1], HIGH = [21000, 1, 900, 1, 1, 140, 2, 2, 4, 1, 60, 60, 80, 1, 1, 1, 2000, 200, 1, 1, 1, 1], DEF = [0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 60, 60, 0, 0, 0, 0, 60, 0, 0, 0, 0, 0];
const num = (v, i) => typeof v === 'number' && v === v ? clamp(i === F.slipLong || i === F.slipLat ? Math.abs(v) : v, LOW[i], HIGH[i]) : DEF[i];
export function pack(s, out) {
  for (let i = 0; i < RAMPED; i++) out[i] = num(s[FIELDS[i]], i);
  const t = s.trackside; out[F.track] = t ? 1 : 0; if (t) { out[F.tsDist] = num(t.dist, F.tsDist); out[F.tsRadial] = num(t.radialSpeed, F.tsRadial); out[F.tsPan] = num(t.pan, F.tsPan); }
  out[F.limiter] = +!!s.limiter; out[F.shifting] = +!!s.shifting; out[F.gear] = clamp(s.gear | 0, 0, 7); out[F.surface] = Math.max(0, SURF.indexOf(s.surface)); out[F.dt] = s.dt > 0 && s.dt < 1 ? s.dt : 1 / 60; return out;
}

// One virtual microphone per view, see voice-dsp.js. ex: exhaust, far: level of the far bank (1 = both equal: pure order 5, lower = more of the 2.5 / 7.5 howl), lag: its extra path (ms), width: stereo,
// corner/air: treble shelf (Hz, amount at full load), top: roll-off, form/pres: resonance of exhaust and airbox at 1480 and 3000 Hz (dB), weight: low shelf below 420 Hz (dB), refl: reflections of the bodywork, inn/inC: intake level and corner,
// mech, clat, body: gears, valve train, chassis, roar: rumble of the jet, drive: overload of the microphone, off: how much quieter with the throttle closed (dB), gain: dB,
// shell: ring of expansion chambers, cog: straight-cut gears against the engine (dB, only with cogs in engines.js), lf/hf: wind, wet: share of the street, along: distance to the car, car: tyres and impacts, out/pat: rain around the listener and its patter on helmet and bodywork.
export const VIEWS = {
  chase:     { ex: 1,  far: .26, lag: .10, width: .22, corner: 3400, air: 1.4, top: 17000, form: 1.5, pres: 6, weight: 2, refl: 0.34, inn: 0.2, inC: 4200, mech: 0.05, clat: 0.2, body: 0.1, roar: 0.1, drive: 8, off: 5, gain: 0, lf: .11, hf: .20, wet: 1,  along: 6,  car: 1,  out: 1, pat: 0, shell: .5, cog: 0 },
  tcam:      { ex: 1,  far: 0.12, lag: .06, width: .20, corner: 3400, air: 1.4, top: 17000, form: 0, pres: 6, weight: 2, refl: 0.45, inn: 0.32,  inC: 6500, mech: 0.12, clat: 0.25, body: 0.14, roar: 0.12, drive: 8, off: 5, gain: .4, lf: .42, hf: .40, wet: .7, along: 3,  car: .7, out: .8, pat: .75, shell: .5, cog: 1 },
  cockpit:   { ex: 1,  far: 0.15, lag: .05, width: .16, corner: 2300, air: 1.2, top: 12500, form: 0, pres: 5.5, weight: 2, refl: 0.45,  inn: .28,  inC: 5200, mech: 0.25, clat: 0.3, body: 0.18, roar: 0.08, drive: 7, off: 5, gain: -.6, lf: .80, hf: .30, wet: .45, along: 3, car: .8, out: .45, pat: 1, shell: .5, cog: 2.5 },
  trackside: { ex: 1,  far: 0.45, lag: .05, width: 0,   corner: 3600, air: 1.6, top: 16000, form: 1, pres: 5, weight: 0, refl: 0.35, inn: 0.15, inC: 4200, mech: .05, clat: .20, body: .10, roar: 0.08, drive: 6, off: 5, gain: 1, lf: .10, hf: .30, wet: .8, along: 10, car: .8, out: 1, pat: 0, shell: .5, cog: -4 },
  menu:      { ex: .8, far: 0.35,  lag: .10, width: .2,  corner: 1400, air: 0,  top: 4500,  form: 0, pres: 0, weight: 0, refl: 0.5, inn: .15, inC: 1200, mech: .03, clat: .20, body: .10, roar: 0.04, drive: 3, off: 4, gain: -3, lf: 0,  hf: 0,   wet: .9, along: 25, car: .4, out: 1, pat: 0, shell: .5, cog: -20 },
};
const VK = Object.keys(VIEWS.chase), V = Object.fromEntries(VK.map((k, i) => [k, i])), table = (name, spec) => Float64Array.from(VK, k => spec.views[name]?.[k] ?? VIEWS[name][k]), CH = 32;      // an engine may bring its own values for a view

export class GameSound {
  constructor(sr, seed = 7) {
    this.sr = sr; this.seed = seed; this.name = 'v10'; this.spec = ENGINES.v10; this.eco = false; this.next = null; this.eg = 1; this.eng = new Engine(sr, { spec: this.spec, seed }); this.street = new Street(sr); this.fly = new FlyBy(sr); this.road = new Road(sr); this.wind = new Wind(sr); this.turbo = new Turbo(sr); this.cogs = new Cogs(sr); this.hot = 0; this.amb = new Ambience(sr); this.rain = new Rain(sr); this.shots = new Shots(sr); this.rng = new Rng(seed + 90); this.mic = new Voice(sr, seed + 90); this.vp = { ...VIEWS.chase };
    const f = n => new Float64Array(n), b = () => new Float32Array(CH);
    this.cur = f(FIELDS.length); this.tgt = f(FIELDS.length); this.stp = f(FIELDS.length); this.left = 0; this.dt = 1 / 60; this.quiet = 1e9; this.live = 0;
    const idle = pack({ rpm: 0 }, new Float32Array(FIELDS.length)); this.cur.set(idle); this.tgt.set(idle);
    this.v = table('chase', this.spec); this.vt = table('chase', this.spec); this.view = 'chase'; this.vol = { master: 1, engine: 1, effects: 1, ambience: 1 }; this.vs = { ...this.vol };
    this.t = 0; this.tick = 3; this.tsD = 60; this.sgn = 1; this.cutTo = 0; this.rpm = 0; this.blip = 0; this.blipT = 0; this.shiftT = 0; this.sinceUp = 9; this.sinceDown = 9; this.lim = 0; this.osc = 0; this.oscP = 0; this.hunt = 0; this.surge = 0; this.jit = 0; this.bump = 0; this.bumpV = 0; this.tcP = 0; this.over = 0; this.pops = 0; this.tcJ_ = 0; this.limJ = 0; this.limD = 0; this.live_ = 0; this.pedal = 1; this.held = null; this.wasShift = false; this.wasCut = 0; this.open = 0; this.slow = 0;
    this.L = b(); this.R = b(); this.S = b(); this.eL = b(); this.eR = b(); this.fL = b(); this.fR = b(); this.aL = b(); this.aR = b(); this.nil = b(); this.X = b(); for (const k of ['l', 'r', 'il', 'ir', 'cx', 'cb', 'nz']) this[k] = f(CH);
    this.asp = 0; this.z = f(24); this.duck = 0;
    this.hp = [new Biquad(sr).hp(38), new Biquad(sr).hp(38)]; this.top = [new Biquad(sr).lp(16500, .6), new Biquad(sr).lp(16500, .6)];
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
  setView(v, snap) { if (VIEWS[v]) { this.view = v; this.vt = table(v, this.spec); if (snap) this.v.set(this.vt); } }
  // another engine (a name in engines.js): the old one fades out within 30 ms, then the new one fades in. Before the first sound it is there at once.
  setEngine(name, now = this.t === 0) {
    if (!ENGINES[name] || name === (this.next?.name ?? this.name)) return; if (name === this.name) { this.next = null; return; } const { sr, seed } = this, spec = ENGINES[name];
    this.next = { name, spec, eng: new Engine(sr, { spec, seed, ...(this.eco ? { os: this.eng.os } : {}) }), mic: new Voice(sr, seed + 90, spec) }; if (now) this.change(true);
  }
  change(snap = false) { const { name, spec, eng, mic } = this.next, a = this.eng; this.next = null; for (const q of ['fill', 'load', 'thr', 'wheel']) eng[q] = a[q]; Object.assign(this, { name, spec, eng, mic, rpm: 0, shiftT: 0, blip: 0, blipT: 0, pops: 0, osc: 0, open: 0, wasCut: 0, wasShift: false, sinceUp: 9, sinceDown: 9, whistle: null, hum: null, hot: 0, turbo: new Turbo(this.sr), cogs: new Cogs(this.sr) }); this.setView(this.view, snap); }
  setVolume(o) { for (const k in this.vol) if (Number.isFinite(o[k])) this.vol[k] = clamp(o[k], 0, 2); }
  // Half the oversampling: a little more grit at the very top, almost half the engine's cost.
  economy() { const a = this.eng; if (a.os < 3) return false; const b = this.eng = new Engine(this.sr, { spec: this.spec, os: a.os / 2 }); this.eco = true; Object.assign(b.k, a.k); for (const q of ['th', 'rpm', 'fill', 'load', 'thr', 'over', 'cg', 'drive', 'wheel', 'mesh']) b[q] = a[q]; return true; }
  tune({ k, view }) { if (k) Object.assign(this.eng.k, k); if (view) { Object.assign(this.spec.views[this.view] ?? VIEWS[this.view], view); this.setView(this.view); } }
  event(name, g = 1, pan = 0) {
    g = Number.isFinite(g) ? clamp(g, 0, 2) : 1; pan = Number.isFinite(pan) ? clamp(pan, -1, 1) : 0;
    const { shots: s, amb, eng, rng } = this, r = () => .85 + .3 * rng.uni();
    switch (name) {
      case 'upshift': this.shiftT = this.spec.gap || .034; this.sinceUp = 0; s.hit('clunk', .7 * g, 0); break;
      case 'downshift': this.sinceDown = 0; this.blipT = .1; s.hit('clunk', 1 * g, 0); this.pops = (3 + (rng.uni() * 4 | 0)) * (this.spec.bangs ?? 1) + (this.spec.lag2 && rng.uni() < .3 ? 1 : 0); break;
      case 'handbrake': s.hit('clunk', .55 * g, 0); break;
      case 'backfire': if (this.spec.lag2 && this.tgt[F.throttle] < .3 && this.sinceDown > .05) { s.hit('lag', this.spec.lag2.gain * (.6 + .5 * rng.uni()) * (.6 + .4 * this.hot) * Math.min(1, .2 + 1.6 * g), pan); break; } /* anti-lag: with the throttle closed the fuel goes on burning in the manifold to keep the turbine turning, one bang with every flame, as strong as the flame */ if (this.spec.foot && this.shiftT > this.spec.gap - .02 && !this.held) { this.held = [g, pan]; break; } this.held = null; eng.bang(rng.uni() < .5 ? 0 : 1, 2.2 * g * r()); eng.bang(rng.uni() < .5 ? 0 : 1, 1.2 * g * r()); s.hit('boom', .55 * g * (this.spec.boom || 1), pan); break;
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
    this.controls(dt, spd, thr0, lost && menu ? this.spec.idle : lost ? 0 : cur[F.rpm], lost);
    this.live_ += ((lost && !menu ? 0 : 1) - this.live_) * (1 - Math.exp(-dt / .12));
    { const q = ts ? clamp(cur[F.tsRadial] / Math.max(12, spd), -1, 1) : 1; this.asp += (Math.sqrt(1 - q * q) - this.asp) * (1 - Math.exp(-dt / .03)); }
    eng.run(n, this.rpm); this.voice(n, spd); if (this.spec.lag2) this.turbo.run(eL, eR, n, lost ? 0 : cur[F.boost], thr0, dt, this.view === 'cockpit' ? .5 : 1); if (this.spec.cogs) this.cogs.run(eL, eR, n, this.spec.cogs, this.rpm, lost || cur[F.shifting] || cur[F.clutch] < .3 ? 0 : Math.min(cur[F.gear], 6) | 0, eng.load, 10 ** ((levelAt(this.rpm, this.spec.level) + v[V.cog]) / 20), dt); if (this.next || this.eg < 1) this.swap(n);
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
    this.wind.set(ts ? 10 : spd, v[V.lf] * vs.effects, v[V.hf] * vs.effects, ts ? 0 : 1); this.wind.run(L, R, n);
    this.master(n);
  }

  // Driver aids and driveline: turns game state into what each cylinder does.
  controls(dt, spd, thr0, rpm0, lost) {
    const { cur, eng, rng, spec } = this; this.sinceUp += dt; this.sinceDown += dt;
    if (spec.lag2) this.hot = clamp(this.hot + (thr0 > .3 ? dt * cur[F.boost] / spec.lag2.fill : -dt / spec.lag2.last));
    // auto-blip: rev match on a downshift even if the game keeps the throttle closed
    if (this.blipT > 0) this.blipT -= dt; this.blip += ((this.blipT > 0 ? spec.blip : 0) - this.blip) * (1 - Math.exp(-dt / (this.blipT > 0 ? .008 : .022)));
    const thr1 = clamp(Math.max(thr0, this.blip)); this.shiftT -= dt;
    const down = spec.quick && this.sinceDown < .25, pause = this.shiftT > 0 || (cur[F.shifting] && this.sinceUp > (spec.late || .12) && !down);      // quick: changes down without a pause, the throttle opens by itself and the ignition stays on
    // foot: gears changed by hand, without an ignition cut. The driver closes the throttle for the length of the pause and the engine burbles on while its revs fall
    const H = spec.foot; if (H && this.held && this.shiftT < spec.gap - H.crack) this.event('backfire', ...this.held); const lift = H && pause, shift = pause && !lift; if (H) this.pedal += ((lift ? 0 : 1) - this.pedal) * (1 - Math.exp(-dt / (lift ? H.close : H.open))); const thr = H ? thr1 * this.pedal : thr1; eng.foot = H ? 1 - this.pedal : 0;
    if (!pause && this.wasShift) { this.osc = 1; this.oscP = 0; } this.wasShift = pause;      // the drivetrain winds up when the torque comes back
    this.osc *= Math.exp(-dt / .075); this.oscP += dt * 17;
    // hard limiter: whole-engine cuts at about 19 Hz, never quite regular
    let cutAll = shift ? 1 : 0; if (cur[F.limiter] && !lost) { this.lim -= dt; if (this.lim < -.021 * (1 + .25 * this.limJ)) { this.limJ = rng.next(); this.lim = .03 * (1 + .25 * rng.next()); } } else { this.lim = .01; this.limJ = 0; }
    this.limD += ((cur[F.limiter] && this.lim < 0 ? 1 : 0) - this.limD) * (1 - Math.exp(-dt / .012));
    // traction control: whole cylinders are cut in patterns that hold for a few engine cycles, alternating between hard and soft about 20 times a second. That is the growling stutter.
    const cut = lost || down || lift ? 0 : cur[F.cut]; this.tcP += dt * (21 + 6 * this.tcJ_); if (this.tcP >= 1) { this.tcP -= 1; this.tcJ_ = rng.next(); } const limOn = cur[F.limiter] && !lost, tc = limOn ? (this.lim < 0 ? .5 : .1) : cut > .01 ? Math.round(spec.cuts * clamp(cut * (this.tcP < .5 ? 1.35 : .65) + .03)) / spec.cuts : 0; eng.soft = !!cur[F.limiter]; if (spec.dry) eng.dry = spec.dry * (cur[F.gear] < 1 || lost ? 1 : 1 - cur[F.clutch]);
    const over = thr < .035 && rpm0 > spec.over; this.over += ((over ? 1 : 0) - this.over) * (1 - Math.exp(-dt / .012));
    const idle = smooth(spec.low[0], spec.low[1], rpm0), ft = Math.max(thr ** .85, (spec.rest[0] + spec.rest[1] * this.hunt) * idle, over ? .06 : .1); eng.fill += (ft - eng.fill) * (1 - Math.exp(-dt * Math.max(rpm0, 1500) / 26));
    eng.thr = Math.max(thr, .06 * idle); eng.load += (eng.fill - eng.load) * (1 - Math.exp(-dt / (H && eng.fill > eng.load ? H.load : spec.lag))); eng.cut = tc; eng.cutAll = cutAll; eng.over = this.over;
    eng.drive = clamp(.18 + Math.abs(cur[F.torque]) / spec.torque * (.25 + .75 * cur[F.clutch]), .18, 1.1) * smooth(300, 3000, rpm0); eng.wheel = spd / spec.roll; eng.mesh = spec.mesh[clamp(cur[F.gear], 0, 7) | 0] || spec.mesh[0];
    if (spec.open) { this.slow += (thr0 - this.slow) * (1 - Math.exp(-dt / .16)); this.open = clamp((thr0 - this.slow) * 1.3) * spec.open; }      // the first gulps after the throttle opens are the loudest: the bark of the intake
    this.hunt += (rng.next() * 2.6 - this.hunt) * (1 - Math.exp(-dt / .1)); this.surge += (rng.next() * 9 - this.surge) * (1 - Math.exp(-dt / .4)); this.jit += (rng.next() * 3 - this.jit) * (1 - Math.exp(-dt / .008));
    // the road shakes the rear wheels, and through the locked driveline the crankshaft: about 11 Hz, stronger on rough ground
    { const w = 2 * Math.PI * 11, push = rng.next() * w * w * .017 * Math.min(1, spd / 45) * (1 + 2.5 * cur[F.roughness]); this.bumpV += (push - w * w * this.bump - .55 * w * this.bumpV) * dt; this.bump += this.bumpV * dt; }
    const wob = 1 + clamp(this.bump, -.006, .006) * cur[F.clutch] + (this.hunt * .02 + this.surge * .014) * idle + this.hunt * .0007 + this.jit * .00045 + this.osc * .011 * Math.sin(2 * Math.PI * this.oscP) - .014 * this.limD + spec.slip * (1 - cur[F.clutch]) * (this.hunt + .5 * this.jit), tgt = rpm0 * wob;
    this.rpm += (tgt - this.rpm) * (1 - Math.exp(-dt / .0045));
    if (this.pops > 0 && this.sinceDown > .09 && rng.uni() < dt * 28) { this.pops--; eng.bang(rng.uni() < .5 ? 0 : 1, .7 + 1.5 * rng.uni()); if (rng.uni() < .4) this.shots.hit('boom', .22, 0); }
    if (this.wasCut && !cutAll && this.sinceUp < .2 && rpm0 > spec.crack) this.shots.hit('boom', .3 + .25 * thr, 0); this.wasCut = cutAll;     // the crack of an upshift
  }

  // Engine stems through the microphone of the current view: eL, eR.
  voice(n, v) { const { v: t, vp } = this; for (let i = 0; i < VK.length; i++) vp[VK[i]] = t[i]; this.mic.run(n, this.eng, vp, this.rpm, v, this.asp, this.eL, this.eR, this.open); if (this.spec.turbo) this.turbine(n, vp); if (this.spec.motor) this.electric(n, vp, v); }
  // A turbo engine: the whistle of the turbine, which speeds up behind the throttle and runs down slowly, and the air that is let off when the throttle closes.
  turbine(n, vp) {
    const { eL, eR, eng, sr, rng } = this, q = this.spec.turbo, w = this.whistle ||= { x: 0, p: 0, a: 0, air: 0, was: 0, lo: 0, hi: 0, j: 0 }, dt = n / sr, on = this.live_, thr = eng.thr, to = smooth(q.rev[0], q.rev[1], this.rpm) * Math.max(Math.min(1, thr * 1.4), q.held * (this.over > .3 ? 1 : .35));
    w.x += (to - w.x) * (1 - Math.exp(-dt / (to > w.x ? q.up : q.down))); if (w.was > .55 && thr < .3 && w.x > .45) { w.air = w.x; w.was = 0; } else w.was += (thr - w.was) * (1 - Math.exp(-dt / .03)); w.air *= Math.exp(-dt / .085); w.j += (rng.next() - w.j) * .2;
    const near = .55 + 1.6 * vp.mech, a1 = q.level * near * w.x ** 2.2 * (1 + .12 * w.j), a0 = w.a, d = Math.PI * 2 * (q.tone[0] + (q.tone[1] - q.tone[0]) * w.x ** 1.5) * (1 + .002 * w.j) / sr, k0 = pole(900, sr), k1 = pole(5200, sr), g = q.dump * near * w.air; w.a = a1;
    for (let i = 0; i < n; i++) { w.p += d; if (w.p > 6.283185307179586) w.p -= 6.283185307179586; w.lo += k1 * (rng.next() - w.lo); w.hi += k0 * (w.lo - w.hi); const s = (Math.sin(w.p) * (a0 + (a1 - a0) * i / n) + (w.lo - w.hi) * g) * on; eL[i] += s; eR[i] += s; }
  }
  // The electric motor of a hybrid car turns with the wheels: a thin, rising tone and its octave while it pushes, a softer one while it charges.
  electric(n, vp, v) {
    const { eL, eR, sr, cur } = this, q = this.spec.motor, w = this.hum ||= { p: 0, a: 0, f: 0 }, m = cur[F.motor], to = (.55 + 1.6 * vp.mech) * (m > 0 ? q.push * m : q.charge * -m) * smooth(3, 14, v) * this.live_, a0 = w.a, a1 = w.a += (to - w.a) * (1 - Math.exp(-n / sr / .05)), f0 = w.f || v, f1 = w.f = f0 + (v - f0) * (1 - Math.exp(-n / sr / .03)); if (a1 < 1e-6 && a0 < 1e-6) return;
    for (let i = 0; i < n; i++) { const u = i / n; w.p += Math.PI * 2 * q.tone * (f0 + (f1 - f0) * u) / sr; if (w.p > 6.283185307179586) w.p -= 6.283185307179586; const s = (a0 + (a1 - a0) * u) * (Math.sin(w.p) + .45 * Math.sin(2 * w.p)); eL[i] += s; eR[i] += s; }
  }
  // the change of engines, see setEngine
  swap(n) { const { eL, eR, sr } = this, to = this.next ? 0 : 1, st = 1 / ((to ? .12 : .03) * sr); let g = this.eg; for (let i = 0; i < n; i++) { g = to ? Math.min(1, g + st) : Math.max(0, g - st); const q = g * g * (3 - 2 * g); eL[i] *= q; eR[i] *= q; } this.eg = g; if (!to && g === 0) this.change(); }

  // High-pass, gentle bus compressor, look-ahead limiter that also sees the peaks between the samples, soft clip as a safety net.
  master(n) {
    const { L, R, sr, LA, m } = this, l0 = this.la[0], r0 = this.la[1], out = this.vs.master * this.live_, rel = Math.exp(-1 / (.012 * sr)), ka = fade(.012, sr), kr = fade(.16, sr), kg = fade(.0004, sr), ks = fade(.03, sr), kt = fade(.2, sr); let { ce, lw, pk, pm, lg } = this;
    this.hp[0].run(L, n); this.hp[1].run(R, n); this.top[0].run(L, n); this.top[1].run(R, n);
    const c0 = this.cg, c1 = ce > .16 ? Math.exp(-.2 * Math.log(ce / .16)) : 1, dc = (c1 - c0) / n; let c = c0; this.cg = c1;
    for (let i = 0; i < n; i++) {
      let l = L[i], r = R[i]; const p2 = l * l + r * r; ce += (p2 > ce ? ka : kr) * (p2 - ce); c += dc; l *= c; r *= c; l = l > .7 ? .7 + (l - .7) / (1 + (l - .7) * 2) : l < -.7 ? -.7 + (l + .7) / (1 - (l + .7) * 2) : l; r = r > .7 ? .7 + (r - .7) / (1 + (r - .7) * 2) : r < -.7 ? -.7 + (r + .7) / (1 - (r + .7) * 2) : r;      // cracks and bangs saturate instead of ducking everything else
      const a = Math.abs(l), b = Math.abs(r), hl = Math.abs(.5625 * (m[1] + m[2]) - .0625 * (m[0] + l)), hr = Math.abs(.5625 * (m[4] + m[5]) - .0625 * (m[3] + r)), p = Math.max(a, b, hl, hr);
      m[0] = m[1]; m[1] = m[2]; m[2] = l; m[3] = m[4]; m[4] = m[5]; m[5] = r;
      pk = p > pk ? p : pk * rel; pm += (pk > pm ? ks : kt) * (pk - pm); const e = pk > pm ? pk : pm, tg = e > .86 ? .86 / e : 1; lg += kg * (tg - lg) * (tg < lg ? 1 : .3);
      l0[lw & 511] = l; r0[lw & 511] = r; const o = (lw - LA) & 511; l = l0[o] * lg; r = r0[o] * lg; lw = (lw + 1) & 511;
      l = l > .88 ? .88 + (l - .88) / (1 + (l - .88) * 12) : l < -.88 ? -.88 + (l + .88) / (1 - (l + .88) * 12) : l; r = r > .88 ? .88 + (r - .88) / (1 + (r - .88) * 12) : r < -.88 ? -.88 + (r + .88) / (1 - (r + .88) * 12) : r;
      L[i] = l * out; R[i] = r * out;
    }
    this.ce = ce; this.lw = lw; this.pk = pk; this.pm = pm; this.lg = lg;
  }
}
