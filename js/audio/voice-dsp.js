// From the engine's stems to what an overloaded microphone on or near the car records.
// 1 Banks: every bank of a V10 fires evenly on its own, so it sings engine orders 2.5, 5, 7.5, 10 ... (a power chord). Added up equally, the two banks cancel 2.5 and 7.5 and only the thin order 5 is left.
//   A real listener is never exactly in the middle: `far` is the level of the far bank, and it wanders a little with the gas flow and the angle of the car.
//   The two pairs of the four sing orders 1, 2, 3, 4 ...; added up the odd ones almost cancel, and what is left of them is the rasp under the scream of 2, 4, 6.
// 2 Body: about ninety early reflections in 16 ms from floor, wing, side pods and road. They give the irregular colour of a real recording: each harmonic swells and fades on its own while the revs climb.
// 3 Microphone: a slow gain control, then hard saturation. A waveform that is pressed flat is what a very loud engine sounds like on tape; loudness itself is set by one curve over revs and load.
import { clamp, lerp, smooth, db, pole, fade, Rng, Biquad, Modes } from './dsp.js';
import { ENGINES } from './engines.js';

const HIST = 4096, LONG = 16384, MAX = 128;

// Adds a set of delayed copies of h, four at a time.
function four(h, w, s, o, n, m) { const { d, k } = s; for (let j = 0; j < s.n; j += 4) { const a = w - d[j], b = w - d[j + 1], c = w - d[j + 2], e = w - d[j + 3], p = k[j] * m, q = k[j + 1] * m, r = k[j + 2] * m, u = k[j + 3] * m; for (let i = 0; i < n; i++) o[i] += h[a + i] * p + h[b + i] * q + h[c + i] * r + h[e + i] * u; } }

// Early reflections of the bodywork: per ear a fixed set of taps and two sets that are slowly faded into each other (turbulence, moving air, a flexing wing).
export class Body {
  constructor(sr, seed = 23) {
    const rng = new Rng(seed), set = (n, a, b, g) => { const d = new Int32Array(n), k = new Float64Array(n); let e = 0; for (let i = 0; i < n; i++) { const t = a + (b - a) * ((i + rng.uni()) / n) ** 1.5; d[i] = Math.max(1, Math.round(t * sr / 1000)); k[i] = (rng.next() < 0 ? -1 : 1) * (.55 + .45 * rng.uni()) * Math.exp(-t / 5.5); e += k[i] * k[i]; } const q = g / Math.sqrt(e); for (let i = 0; i < n; i++) k[i] *= q; return { d, k, n }; };
    this.ears = [0, 1].map(() => ({ near: set(12, .22, 3.2, .62), late: set(12, 2.4, 16, .62), a: set(8, .5, 9, .42), b: set(8, .5, 9, .42), z: 0 }));
    this.h = new Float64Array(LONG); this.w = HIST; this.t = new Float64Array(MAX); this.x = .5; this.xt = .5; this.rng = rng; this.k = pole(4800, sr); this.sr = sr;
  }
  // x: mono input, L and R: reflections are added with gain g; v: m/s, faster air changes the colour faster
  run(x, L, R, n, g, v) {
    const { h, t, k } = this; let { w } = this; if (w + n > LONG) { h.copyWithin(0, w - HIST, w); w = HIST; } for (let i = 0; i < n; i++) h[w + i] = x[i];      // a straight buffer that jumps back now and then: no index wrapping in the loops below
    const s = n / this.sr; if (Math.abs(this.xt - this.x) < .06) this.xt = this.rng.uni(); this.x += (this.xt - this.x) * (1 - Math.exp(-s * (1.5 + v * .09))); const ga = Math.cos(this.x * Math.PI / 2), gb = Math.sin(this.x * Math.PI / 2);
    for (let e = 0; e < 2; e++) {
      const q = this.ears[e], out = e ? R : L;
      four(h, w, q.near, out, n, g); t.fill(0, 0, n); four(h, w, q.late, t, n, g); four(h, w, q.a, t, n, g * ga); four(h, w, q.b, t, n, g * gb); let z = q.z; for (let i = 0; i < n; i++) { z += k * (t[i] - z); out[i] += z; } q.z = Math.abs(z) < 1e-25 ? 0 : z;
    }
    this.w = w + n;
  }
}

// Soft clip x / sqrt(1 + x^2) without false tones: its mean over the step between two samples, taken in two halves.
const press = (q, o, x) => { const s0 = q[o], s1 = q[o + 1], s2 = q[o + 2], m = .5625 * (s1 + s2) - .0625 * (s0 + x), a = q[o + 3], b = Math.sqrt(1 + m * m), c = Math.sqrt(1 + s2 * s2); q[o] = s1; q[o + 1] = s2; q[o + 2] = x; q[o + 3] = c; return .5 * ((s1 + m) / (a + b) + (m + s2) / (b + c)); };

// Level in dBFS (RMS) at full throttle over the revs: the engine always gets louder, all the way to the limiter.
export const levelAt = (r, LEVEL = ENGINES.v10.level) => { for (let i = 1; i < LEVEL.length; i++) if (r <= LEVEL[i][0]) { const [a, b] = [LEVEL[i - 1], LEVEL[i]]; return lerp(a[1], b[1], (r - a[0]) / (b[0] - a[0])); } return LEVEL.at(-1)[1]; };

export class Voice {
  constructor(sr, seed = 90, spec = ENGINES.v10) {
    const f = n => new Float64Array(n); this.spec = spec; this.sr = sr; this.rng = new Rng(seed); this.body = new Body(sr);
    this.da = f(1024); this.db = f(1024); this.dw = 0; this.F = f(3).fill(1); this.far = .4; this.asp = 0; this.sway = 0;
    this.m = f(MAX); this.s = f(MAX); this.l = f(MAX); this.r = f(MAX); this.cx = f(MAX); this.cb = f(MAX); this.nz = f(MAX); this.z = f(24); this.q = f(8); this.q[3] = this.q[7] = 1;
    this.lv = 1e-4; this.gate = 1; this.g = 0; this.o = 0; this.kick = 0; this.wasCut = 0; this.pw = .5; this.lf = 1e-4;
    this.eq = Array.from({ length: 6 }, () => new Biquad(sr)); this.tin = new Modes(sr, spec.tin); this.cab = new Modes(sr, spec.cab); this.shell = spec.ring ? new Modes(sr, spec.ring) : null; const two = fn => [0, 1].map(() => fn(new Biquad(sr))); this.pipe = (spec.pipe || []).map(q => two(b => b.peak(...q))); this.lid = spec.lid ? two(b => b.lp(...spec.lid)) : null;      // shell: the thin sheet of expansion chambers rings with every pulse, most of all when the throttle is closed
  }
  // p: values of the view (names in VIEWS), asp: 0 = seen from the front or back, 1 = from the side, bark: 0..1 the throttle has just opened
  run(n, eng, p, rpm, v, asp, eL, eR, bark = 0) {
    const { spec, sr, rng, da, db: db_, F, z, m, s, l, r, cx, cb, nz, q, tin, cab } = this, { exA, exB, inM, inS, mech, clat, body } = eng, load = eng.load, R = rpm * spec.scale, dt = n / sr; let w = this.dw;
    // on: an engine with a wake range comes to life there (a two-stroke when its chambers begin to help): from dull to sharp. The others have no such step
    const W = spec.wake, on = W ? smooth(W.rpm[0], W.rpm[1], rpm) * load : 0, wAir = W ? lerp(W.air[0], W.air[1], on) : 1, wPres = W ? lerp(W.pres[0], W.pres[1], on) : 0, wTop = W ? lerp(W.top[0], W.top[1], Math.max(on, .45 * (1 - load))) : spec.shut ? lerp(spec.shut, 1, load) : 1;
    // calm: at idle the gain control nearly stands still, so that a rough idle stays rough, but it is never more than 3 dB away from a second, fast one (lf), so after a blip it opens again at once. head: share of the overload that is left with the throttle closed; little of it leaves room for bangs
    const Q = spec.calm ? smooth(spec.calm[1], spec.calm[0], rpm) * (1 - load) : 0, held = !!spec.calm, push = spec.head === undefined ? .3 + .7 * load : lerp(spec.head, 1, smooth(.2, .9, load));
    // banks
    const kf = 1 - Math.exp(-dt / .035); F[0] += (1 + rng.next() * .5 - F[0]) * kf; F[1] += (1 + rng.next() * .5 - F[1]) * kf; F[2] += (1 + rng.next() * .5 - F[2]) * kf; this.sway += (rng.next() * 7 - this.sway) * (1 - Math.exp(-dt / .45));
    const far = clamp(p.far * (1 + spec.sway[0] * this.sway) * (1 - spec.sway[1] * asp), 0, 1), f0 = this.far, df = (far - f0) / n; this.far = far;
    const t1 = clamp(p.lag * (1 + .25 * this.sway) + .5 * asp, 0, 4) * sr / 1000 + 1, i1 = t1 | 0, f1 = t1 - i1, fa = F[0], fb = F[1], wd = p.width, ks = pole(p.corner, sr), air = spec.mute * (1 + p.air * (.25 + .75 * load) * wAir), ki = pole(p.inC, sr), gi = p.inn * 1.15 * F[2] * (.15 + .85 * smooth(.03, .75, eng.thr)) * (1 - spec.thin * smooth(15500, 18000, R)) * (1 + bark), iw = p.width * .7;
    // raw exhaust pressure climbs about 20 dB from 6,000 to 18,000 rpm and the intake only 8: bring them to one scale first, so the blend of the view stays the same at all revs
    const lift = db(clamp(14 - (R - 6000) * .00135, -4, 14) * (.25 + .75 * load)) * 2.6 * p.ex * (spec.raise ? db((spec.foot ? lerp(spec.raise, spec.foot.raise, eng.foot) : spec.raise) * (1 - load)) : 1);      // raise: dB more for the exhaust when the throttle is closed: on an open racing exhaust it covers the clatter of the engine even at idle
    for (let i = 0; i < n; i++) {
      const a = exA[i] * fa; da[w] = a; db_[w] = exB[i] * fb; const j = w - i1, b0 = db_[j & 1023], b = b0 + f1 * (db_[(j - 1) & 1023] - b0); w = (w + 1) & 1023;
      const g = f0 + df * i, x = (a + b * g) * lift, y = (a - b) * lift * wd; z[0] += ks * (x - z[0]); z[1] += ks * (y - z[1]);
      z[2] += ki * (inM[i] * gi - z[2]); z[3] += ki * (inS[i] * gi * iw - z[3]); m[i] = z[0] + air * (x - z[0]) + z[2]; s[i] = z[1] + air * (y - z[1]) + z[3];
    }
    this.dw = w;
    // bodywork
    for (let i = 0; i < n; i++) { l[i] = m[i] + s[i]; r[i] = m[i] - s[i]; } this.body.run(m, l, r, n, p.refl, v);
    // what the chassis carries: torque pulses, gears, valve train; and the roar of the jet, a low rumble without pitch
    const gb = p.body * .5, gm = p.mech * .5, gr = p.clat * .22 * (1 + 1.5 * smooth(8500, 4800, R) * (1 - load)), kr = pole(240, sr), kr2 = pole(70, sr), rum = p.roar * eng.flow * eng.flow * 9; for (let i = 0; i < n; i++) { cx[i] = body[i] * gb; cb[i] = mech[i] * gm + clat[i] * .35 * gr; }
    cab.mix(cx, cb, n, 1.6); tin.mix(clat, cb, n, gr); if (this.shell) this.shell.mix(m, cb, n, p.shell * lerp(1.5, .8, load)); rng.fill(nz, n);
    const sc = .35 + .65 * Math.sqrt(load), [e0, e1, e2, e3, e4, e5] = this.eq; const ff = lerp(spec.form[0], spec.form[2], smooth(11500, 17500, R)); e0.peak(ff, spec.form[1], p.form * sc).run(l, n); e1.peak(ff, spec.form[1], p.form * sc).run(r, n); e2.peak(...spec.pres, p.pres * sc + wPres).run(l, n); e3.peak(...spec.pres, p.pres * sc + wPres).run(r, n); const deep = p.weight + spec.deep * load * smooth(14500, 10500, R) + spec.firm * load * smooth(12000, 16500, R); e4.low(620, deep).run(l, n); e5.low(620, deep).run(r, n); for (const [a, b] of this.pipe) { a.run(l, n); b.run(r, n); }      // more throat in the middle of the range, more scream at the top
    // microphone: gain control that holds still while the ignition is cut, so the pause of a gear change stays a pause; the torque comes back with a kick
    const off = eng.cutAll > .5 ? 1 : 0, cut = off || eng.foot > .5 ? 1 : 0; if (this.wasCut && !cut) this.kick = spec.foot ? spec.foot.kick : 1; this.wasCut = cut; this.kick *= Math.exp(-dt / .075);
    const ka = cut ? 0 : fade(.035 + .6 * Q, sr), kq = cut ? 0 : fade((spec.ease || .3) + Q, sr), D = p.drive * push * (1 + .5 * this.kick), g1 = D / Math.sqrt(this.lv * .5 + 2e-7), g0 = this.g || g1, dg = (g1 - g0) / n;
    // level after the clip: what the curve asks for, whatever the drive is
    // part: dB more at part throttle, where the overload sets in and flattens the peaks; without it a closed throttle would be louder than one a third open
    const half = spec.part ? spec.part[0] * Math.exp(-(((load - spec.part[1]) / spec.part[2]) ** 2)) * smooth(spec.low[1], spec.low[0], rpm) * (1 - eng.foot) : 0;
    const lev = levelAt(rpm, spec.level) + half + p.gain - (1 - load) * lerp(3, p.off, smooth(6000, 13000, R)) + 3.6 * this.kick + 3.5 * bark, o1 = db(lev) * Math.sqrt(1 + .8 * D * D) / D * (1 + .12 * D) , c0 = this.o || o1, dO = (o1 - c0) / n; let g = g0, o = c0, lv = this.lv; this.g = g1; this.o = o1;
    const kh = pole(55, sr), kt = pole(p.top * wTop, sr), gt = off ? .05 : spec.foot ? lerp(1, spec.foot.gate, eng.foot) : 1, kg = fade(off ? .0025 : .0012, sr); let ga = this.gate, lf = this.lf; const kf0 = cut ? 0 : fade(.035, sr), kf1 = cut ? 0 : fade(.05, sr);      // no ignition, no overload: the pause of a gear change is really quiet
    for (let i = 0; i < n; i++) {
      z[4] += kr * (nz[i] - z[4]); z[5] += kr2 * (z[4] - z[5]); const low = (z[4] - z[5]) * rum + cb[i]; let x = l[i] + low, y = r[i] + low; z[6] += kh * (x - z[6]); z[7] += kh * (y - z[7]); x -= z[6]; y -= z[7];
      let e = x * x + y * y; const cap = 9 * lv + 2e-6; if (e > cap) e = cap; lv += (e > lv ? ka : kq) * (e - lv); if (held) { lf += (e > lf ? kf0 : kf1) * (e - lf); if (lv > 2.2 * lf) lv = 2.2 * lf; else if (lf > 2.2 * lv) lv = lf / 2.2; } g += dg; o += dO; ga += kg * (gt - ga);
      x = press(q, 0, x * g * ga) * o; y = press(q, 4, y * g * ga) * o; z[8] += kt * (x - z[8]); z[9] += kt * (y - z[9]); eL[i] = z[8]; eR[i] = z[9];
    }
    this.lv = lv; this.gate = ga; this.lf = lf;
    if (this.lid) { this.lid[0].run(eL, n); this.lid[1].run(eR, n); }
  }
}
