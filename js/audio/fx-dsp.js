// Everything that is not the engine: tyres, road surfaces, wind, impacts, crowd, river, bells, pigeons, car alarm, beeps. All synthesised.
// Continuous sources have set(...) at control rate and run(L, R, S, n) which adds to left, right and the mono reverb send. Blocks of up to 128 samples.
import { SINE, clamp, lerp, smooth, pole, fade, Rng, Biquad, Modes } from './dsp.js';

const buf = () => new Float64Array(128), f64 = n => new Float64Array(n);
const STONE = f64(4096); new Rng(77).fill(STONE, 4096);

// Adds a smooth random profile with one random height every `pitch` metres, seen from a wheel moving dx metres per sample.
function profile(out, n, p, dx, pitch, seed, g) { const k = 1 / pitch; for (let i = 0; i < n; i++) { p += dx; const x = p * k, j = Math.floor(x), f = x - j, a = STONE[j + seed & 4095]; out[i] += (a + (STONE[j + 1 + seed & 4095] - a) * f * f * (3 - 2 * f)) * g; } }
// Joints between porphyry cubes of about 10 cm. Every stone sits a little off its place: the road hums at a pitch but never becomes a clean tone.
function joints(out, n, p, dx, seed, g) {
  for (let i = 0; i < n; i++) {
    p += dx; const x = p / .102, j = Math.floor(x), f = x - j, a = Math.abs(f - .3 * STONE[j + seed & 4095]), b = Math.abs(1 + .3 * STONE[j + 1 + seed & 4095] - f), near = a < b, d = near ? a : b;
    if (d < .13) { const u = 1 - d / .13; out[i] -= u * u * (.8 + .5 * STONE[(near ? j : j + 1) + seed + 2000 & 4095]) * g; }
  }
}

// Tyres on the road: rolling noise, stick-slip squeal, scrub, porphyry cubes, kerb serration, grass.
export class Road {
  constructor(sr) {
    this.sr = sr; this.rng = new Rng(3); this.pos = 0;
    this.w = f64(4); this.wt = f64(4); this.v = 0; this.long = 0; this.lat = 0; this.load = 1; this.rough = 0; this.spin = 0; this.dry = 1;
    const body = k => new Modes(sr, [[46 + k * 3, 2.2, 1.1], [88 - k * 4, 3, 1], [152 + k * 7, 4, .8], [232 - k * 9, 6, .7], [395 + k * 15, 4, .42], [640 - k * 20, 3, .26], [1150 + k * 40, 2.5, .14]]); this.bodyL = body(0); this.bodyR = body(1);
    this.sq = [[655, .9], [835, .55], [1010, .35]].map(([f0, g], i) => ({ f0, g, p: i * .3, j: .001, bp: new Biquad(sr), bp2: new Biquad(sr) }));
    this.scrubL = new Biquad(sr).bp(420, .7); this.scrubR = new Biquad(sr).bp(470, .7); this.hissL = new Biquad(sr).bp(3200, .6); this.hissR = new Biquad(sr).bp(3700, .6); this.rat = new Modes(sr, [[880, 7, .8], [1730, 9, .6], [2950, 10, .5]]); this.re = 0; this.rk = Math.exp(-1 / (sr * .004)); this.lk = 0; this.z = f64(3);
    this.a = buf(); this.b = buf(); this.xl = buf(); this.xr = buf(); this.l = buf(); this.r = buf(); this.o = buf();
  }
  set(v, long, lat, load, surface, rough, dt) {
    const { w, wt } = this; wt.fill(0); wt[surface] = 1; const k = 1 - Math.exp(-dt / .025); for (let i = 0; i < 4; i++) w[i] += (wt[i] - w[i]) * k;      // surface: 0 asphalt, 1 cobble, 2 grass, 3 kerb
    this.v = v; this.rough += (rough - this.rough) * k; this.load += (load - this.load) * k;
    const grip = 1 - .8 * w[2]; this.long += (smooth(.1, .95, long) * grip - this.long) * k; this.lat += (smooth(.13, .95, lat) * grip - this.lat) * k; this.spin = Math.max(v, 14 * this.long);
  }
  run(L, R, S, n) {
    const { sr, w, rng, z, sq, a, b, xl, xr, l, r, o, v } = this, dx = v / sr, V = Math.min(1.2, v / 85), ld = .5 + .5 * this.load, slip = Math.max(this.long, this.lat), sg = slip * smooth(.5, 9, this.spin) * (.45 + .55 * Math.min(1.6, this.load)) * lerp(1, .55, w[1]) * this.dry;
    if (v < .05 && sg < .001) return;
    const roll = .05 * V * V * ld * (1 + this.rough), cob = w[1] * Math.min(1, v / 9) * (.4 + .6 * V) * ld * .34, kb = w[3] * Math.min(1, v / 5) * (.4 + .6 * V) * ld, gr = w[2] * Math.min(1, v / 8) * (.3 + .7 * V), rg = (.05 + this.rough) * (w[0] + w[3]) * V * ld * .8, p0 = this.pos;
    rng.fill(a, n); rng.fill(b, n); xl.fill(0); xr.fill(0); l.fill(0); r.fill(0); this.pos = (p0 + dx * n) % 5000;
    if (cob > .001) for (let k = 0; k < 2; k++) { const p = p0 + k * 3.05; profile(xl, n, p, dx, .102, 0, .8 * cob); joints(xl, n, p, dx, 0, cob); profile(xr, n, p + .044, dx, .102, 900, .8 * cob); joints(xr, n, p + .044, dx, 900, cob); }      // front and rear axle
    if (rg > .001) { profile(xl, n, p0, dx, .42, 300, rg); profile(xr, n, p0, dx, .42, 1500, rg); }
    if (gr > .001) { profile(xl, n, p0, dx, .55, 600, gr * 1.6); profile(xr, n, p0, dx, .55, 1800, gr * 1.6); }
    if (kb > .001 || this.re > 1e-4) {                                                       // red and white serration every 30 cm, and the loose bits of the car
      let p = p0, { re, lk } = this; const { rk } = this;
      for (let i = 0; i < n; i++) { p += dx; const q = p / .3, j = Math.floor(q), c = 1 - q + j, s = c * c * c * kb * 2.2; xl[i] += s; xr[i] += s * .7; if (j !== lk) { lk = j; re = kb * (.6 + .4 * STONE[j & 4095]); } re *= rk; o[i] = a[i] * re; }
      this.re = re; this.lk = lk; this.rat.mix(o, l, n, 1.5); for (let i = 0; i < n; i++) r[i] += l[i];
    }
    this.bodyL.mix(xl, l, n, 1); this.bodyR.mix(xr, r, n, 1);
    const h = gr * .16 + cob * .05; if (h > .001) { this.hissL.mix(a, l, n, h); this.hissR.mix(b, r, n, h); }
    let z0 = z[0], z1 = z[1]; for (let i = 0; i < n; i++) { z0 += .11 * (a[i] - z0); z1 += .11 * (b[i] - z1); l[i] += z0 * roll; r[i] += z1 * roll; } z[0] = z0; z[1] = z1;
    if (sg > .001) {                                                                         // squeal: jittery stick-slip tones inside narrow-band noise
      const f = 1 + .1 * V + .16 * (slip - .5) - .05 * (ld - 1), s = sg * (.4 + .6 * V) * .5; o.fill(0);
      for (let k = 0; k < 3; k++) {
        const q = sq[k], f0 = q.f0 * f, inc = f0 / sr, gk = q.g * (k ? this.lat + this.long * .4 : 1), sn = k & 1 ? 1 : -1; let { p, j } = q; q.bp.bp(clamp(f0, 200, 4000), 4).mix(a, o, n, 2.6 * gk); q.bp2.bp(clamp(f0 * 2.13, 200, 8000), 5).mix(b, o, n, 1.3 * gk);
        for (let i = 0; i < n; i++) { j += .012 * (b[i] * sn - j); p += inc * (1 + j * .55); if (p >= 1) p -= 1; const x = p * 4096; o[i] += (SINE[x & 4095] + .5 * SINE[x * 2 & 4095] + .3 * SINE[x * 3 & 4095] + .16 * SINE[x * 4 & 4095]) * .3 * gk; } q.p = p; q.j = j;
      }
      let m = z[2]; for (let i = 0; i < n; i++) { m += .004 * (a[i] - m); const e = .75 + m * 9, y = o[i] * sg * .2 * (e < .25 ? .25 : e > 1.4 ? 1.4 : e); l[i] += y; r[i] += y; } z[2] = m;
      this.scrubL.mix(a, l, n, s); this.scrubR.mix(b, r, n, s);
    }
    for (let i = 0; i < n; i++) { const x = l[i], y = r[i]; L[i] += x; R[i] += y; S[i] += (x + y) * .35; }
  }
}

// The turbine of a turbo: a whistle that climbs with the boost, and the sneeze of the valve when the throttle closes on a full pipe. The wheel keeps turning long after that.
export class Turbo {
  constructor(sr) { this.sr = sr; this.rng = new Rng(21); this.b = this.w = this.p = this.q = this.j = this.puff = this.t = this.last = 0; this.bp = new Biquad(sr); this.a = buf(); this.o = buf(); }
  /** boost 0..1, thr: throttle */
  run(L, R, n, boost, thr, dt) {
    const { a, o, rng, sr } = this; this.b += (boost - this.b) * Math.min(1, dt * 9); if (thr < .25 && this.last > .45 && this.b > .35 && this.puff < .1) { this.puff = Math.min(1, this.b * 1.1); this.t = 0; } this.last += (thr - this.last) * Math.min(1, dt * 22);
    const w = this.w = Math.max(this.b, this.w * Math.exp(-dt / 3)); if (w < .05 && this.puff < .004) return; rng.fill(a, n); o.fill(0);
    if (this.puff > .004) { this.t += dt; const fl = .55 + .45 * Math.cos(this.t * 2 * Math.PI * 23); this.bp.bp(1500 + 2300 * this.puff, .8).mix(a, o, n, .16 * this.puff * fl); this.puff *= Math.exp(-dt / .11); }
    const f = (1500 + 1950 * w) / sr, g = .011 * w * w * (.45 + .55 * thr); let { p, q, j } = this;
    for (let i = 0; i < n; i++) { j += .004 * (a[i] - j); p += f * (1 + j * .12); q += f * 2 * (1 + j * .12); if (p >= 1) p -= 1; if (q >= 1) q -= 1; const x = o[i] + (SINE[p * 4096 & 4095] + .4 * SINE[q * 4096 & 4095]) * g; L[i] += x; R[i] += x * .92; }
    this.p = p; this.q = q; this.j = j;
  }
}
// Straight-cut gears: every tooth meets the next one over its whole width at once, and that sings. The note follows the turning shafts, not the firing of the engine, so it jumps with every gear and climbs with the speed of the car.
export class Cogs {
  constructor(sr) { this.sr = sr; this.rng = new Rng(77); this.p = this.q = this.w = 0; this.f = 0; this.g = 0; this.h = 0; this.j = 0; this.a = buf(); }
  /** C: cogs of the engine, lev: level of the engine (amplitude), load 0..1, gear 0 = none */
  run(L, R, n, C, rpm, gear, load, lev, dt) {
    const { sr, a } = this, fc = rpm / 60, tgt = fc * (C.order[gear] || 0), x = Math.min(1, Math.max(0, (rpm - C.on[0]) / (C.on[1] - C.on[0]))), sing = x * x * (3 - 2 * x), pull = load * (2 - load);
    this.f += ((tgt || this.f) - this.f) * (1 - Math.exp(-dt / .018)); const want = gear ? lev * 1.414 * 10 ** ((C.db[gear] + C.low * (1 - sing) + C.coast * (1 - pull)) / 20) : 0; this.g += (want - this.g) * (1 - Math.exp(-dt / (want > this.g ? .05 : .03)));
    this.h += (this.g * (gear > 2 ? .16 : .09) - this.h) * (1 - Math.exp(-dt / .05)); if (this.g < 1e-5) return; this.rng.fill(a, n); const i0 = this.f / sr, i1 = fc * C.fix / sr, iw = this.f / 17 / sr; let { p, q, w, j } = this; const { g, h } = this;
    // no tooth is like the other: the note trembles with every turn of the shaft
    for (let i = 0; i < n; i++) { j += .003 * (a[i] - j); p += i0 * (1 + j * .10); q += i1 * (1 + j * .08); w += iw; if (p >= 1) p -= 1; if (q >= 1) q -= 1; if (w >= 1) w -= 1; const t = SINE[w * 4096 & 4095], b = (p + .035 * t + 1) * 4096, y = (SINE[b & 4095] + .13 * SINE[b * 2 & 4095] + .05 * SINE[b * 3 & 4095]) * g * (1 + .22 * t + j * 2) + SINE[q * 4096 & 4095] * h * (1 + .3 * t); L[i] += y; R[i] += y * .96; }
    this.p = p; this.q = q; this.w = w; this.j = j;
  }
}

export class Wind {
  constructor(sr) { this.sr = sr; this.rng = new Rng(5); this.z = f64(12); this.a = 0; this.b = 0; this.k = .01; this.kh = .1; this.p = buf(); this.q = buf(); this.c = buf(); }
  /** near: 1 = the listener drives along. Then one hears the wind from 30 km/h on; from 220 only the speed counts. */
  set(v, low, high, near = 0) { const V = v / 85, s = (a, b) => { const x = Math.min(1, Math.max(0, (v - a) / (b - a))); return x * x * (3 - 2 * x); }, up = near * s(4, 9) * (1 - s(14, 62)); this.a = low * (V * V + .21 * up) * .9; this.b = high * (V ** 2.6 + .17 * up) * .22; this.k = pole(55 + 1.5 * v, this.sr); this.kh = pole(1200 + 28 * v, this.sr); }
  run(L, R, n) {
    if (this.a + this.b < 1e-4) return; const { z, rng, a, b, k, kh, sr, p, q, c } = this, kg = pole(5, sr), k2 = pole(700, sr); rng.fill(p, n); rng.fill(q, n); rng.fill(c, n);
    for (let i = 0; i < n; i++) {
      const x = p[i], y = q[i], s = c[i] * .6; z[8] += kg * (x - z[8]); z[9] += kg * (y - z[9]); const gl = Math.min(2.6, Math.max(.15, 1 + z[8] * 55)), gr = Math.min(2.6, Math.max(.15, 1 + z[9] * 55));      // gusts
      z[0] += k * (x * .8 + s - z[0]); z[1] += k * (z[0] - z[1]); z[2] += k * (y * .8 + s - z[2]); z[3] += k * (z[2] - z[3]);
      z[4] += kh * (x - z[4]); z[5] += k2 * (z[4] - z[5]); z[6] += kh * (y - z[6]); z[7] += k2 * (z[6] - z[7]);
      L[i] += z[1] * a * gl * 6 + (z[4] - z[5]) * b * (.7 + .3 * gl); R[i] += z[3] * a * gr * 6 + (z[6] - z[7]) * b * (.7 + .3 * gr);
    }
  }
}

// Impacts. noise: level, decay s, low-pass Hz | thump: Hz start, Hz end, decay s, level | grains: per second, decay s, level | modes: Hz, ring s, level
const HITS = {
  wall: { noise: [1.1, .055, 7500], thump: [118, 44, .16, 1.5], grains: [420, .22, 1.5], modes: [[310, .06, .5], [740, .05, .5], [1650, .04, .5], [3300, .03, .5]], len: 1.1, send: .7 },
  scrape: { noise: [.42, .3, 6500], thump: [90, 60, .1, .25], grains: [900, .28, .7], modes: [[1180, .05, .8], [2240, .06, .8], [3650, .05, .6], [5200, .04, .4]], len: .8, send: .5, attack: .02, rough: 1 },
  bottom: { noise: [.5, .1, 9000], thump: [78, 52, .07, .7], grains: [1300, .16, .8], modes: [[2350, .07, .8], [3720, .09, .9], [5900, .06, .6], [7600, .04, .4]], len: .6, send: .35, rough: 1 },
  land: { noise: [.4, .035, 2600], thump: [82, 38, .17, 1.7], grains: [130, .16, .7], modes: [[165, .12, .6], [420, .06, .35], [980, .04, .25]], len: .8, send: .4 },
  kerbhit: { noise: [.45, .03, 4200], thump: [95, 58, .07, .9], grains: [160, .08, .6], modes: [[260, .05, .5], [880, .04, .4], [1900, .03, .3]], len: .4, send: .3 },
  boom: { noise: [.5, .022, 5200], thump: [105, 52, .075, .9], grains: [60, .05, .3], modes: [[210, .04, .4], [520, .03, .3]], len: .4, send: 1 },
  lag: { noise: [2.2, .017, 5600], thump: [112, 66, .026, 1.5], grains: [420, .024, 1.3], modes: [[230, .02, .5], [560, .014, .8], [1150, .010, .8]], len: .16, send: .6, attack: .001 },
  clunk: { noise: [.12, .006, 3500], thump: [170, 120, .02, .28], grains: [0, .01, 0], modes: [[620, .02, .25], [1480, .016, .2], [2700, .01, .12]], len: .12, send: .1 },
};
class Hit {
  constructor(sr, seed) { this.sr = sr; this.rng = new Rng(seed); this.on = 0; this.m = new Modes(sr, [[300, 2, 0], [300, 2, 0], [300, 2, 0], [300, 2, 0]]); this.s = f64(9); this.c = f64(14); this.x = buf(); this.y = buf(); this.u = buf(); }
  start(d, g, pan) {
    const { sr, rng, m, s, c } = this, r = () => 1 + rng.next() * .09; this.on = d.len * sr | 0;
    s.set([0, d.noise[0], d.thump[3], d.grains[2], 0, 1, 0, d.thump[0] * r(), 0]);          // attack, noise, thump, grain level, grain, roughness, low-pass, thump Hz, phase
    c.set([fade(d.attack || .0004, sr), Math.exp(-1 / (sr * d.noise[1] * r())), Math.exp(-1 / (sr * d.thump[2])), Math.exp(-1 / (sr * d.grains[1])), d.grains[0] / sr, pole(d.noise[2] * (.55 + .45 * Math.min(1.2, g)), sr), d.thump[1], d.rough ? pole(90, sr) : 0, fade(.03, sr), Math.cos((pan + 1) * Math.PI / 4) * 1.3 * g, Math.sin((pan + 1) * Math.PI / 4) * 1.3 * g, d.send * g]);
    for (let i = 0; i < 4; i++) { const q = d.modes[i]; if (q) m.set(i, q[0] * r(), Math.PI * q[0] * q[1], q[2] * 3); else m.b[i] = 0; }
  }
  run(L, R, S, n) {
    const { sr, s, c, x, y, u } = this, len = Math.min(n, this.on), kz = c[7]; this.on -= len; this.rng.fill(x, len); this.rng.fill(y, len); this.rng.fill(u, len);
    for (let i = 0; i < len; i++) {
      s[0] += c[0] * (1 - s[0]); s[1] *= c[1]; s[2] *= c[2]; s[3] *= c[3]; s[4] *= .9; if (Math.abs(u[i]) < c[4]) s[4] += y[i] * s[3]; if (kz) s[5] += kz * (y[i] * 9 + 1 - s[5]);
      s[6] += c[5] * ((x[i] * s[1] * (s[5] < 0 ? 0 : s[5] > 2.5 ? 2.5 : s[5]) + s[4]) * s[0] - s[6]); s[7] += c[8] * (c[6] - s[7]); s[8] += s[7] / sr; if (s[8] >= 1) s[8] -= 1; x[i] = s[6]; y[i] = s[6] + SINE[s[8] * 4096 | 0] * s[2];
    }
    this.m.mix(x, y, len, 1); for (let i = 0; i < len; i++) { L[i] += y[i] * c[9]; R[i] += y[i] * c[10]; S[i] += y[i] * c[11]; }
  }
}

// Tones for beeps and chimes: three partials with attack, hold, decay and a start delay.
class Tone {
  constructor(sr) { this.sr = sr; this.on = 0; this.wait = 0; this.hold = 0; this.e = .5; this.p = .5; this.f = .5; this.g = .5; this.h2 = .5; this.h3 = .5; this.k = .5; this.pl = .5; this.pr = .5; }
  start(f, g, hold, decay, delay = 0, h2 = .2, h3 = .08, pan = 0) { const { sr } = this; this.f = f / sr * 4096; this.g = g; this.h2 = h2; this.h3 = h3; this.wait = delay * sr | 0; this.hold = hold * sr | 0; this.k = Math.exp(-1 / (decay * sr)); this.on = (hold + decay * 7 + delay) * sr | 0; this.e = 0; this.p = 0; this.pl = 1 - Math.max(0, pan); this.pr = 1 + Math.min(0, pan); }
  run(L, R, S, n) {
    const { f, g, h2, h3, k, pl, pr } = this, at = 1 / (.004 * this.sr), len = Math.min(n, this.on); let { wait, hold, e, p } = this; this.on -= len;
    for (let i = 0; i < len; i++) { if (wait > 0) { wait--; continue; } if (hold > 0) { hold--; e = Math.min(1, e + at); } else e *= k; p += f; if (p >= 4096) p -= 4096; const j = p | 0, y = (SINE[j] + (p - j) * (SINE[j + 1] - SINE[j]) + h2 * SINE[p * 2 & 4095] + h3 * SINE[p * 3 & 4095]) * e * g; L[i] += y * pl; R[i] += y * pr; S[i] += y * .15; }
    this.wait = wait; this.hold = hold; this.e = e; this.p = p;
  }
}

// Cathedral bells: struck modes (hum, prime, minor third, fifth, nominal and above), each split into a slowly beating pair, swung with their own periods.
const PARTIALS = [[.5, 11, .55], [1, 6.5, .8], [1.189, 5, 1], [1.504, 2.6, .35], [2, 3.4, 1.1], [2.51, 1.6, .5], [3.01, 1.2, .42], [4.02, .7, .32]];
class Bell {
  constructor(sr, f) { this.m = new Modes(sr, PARTIALS.flatMap(([r, t, g]) => [[f * r, Math.PI * f * r * t * .45, g], [f * r + .35 + r * .22, Math.PI * f * r * t * .45, g * .6]])); this.kz = pole(1900, sr); this.z = f64(1); this.e = 0; this.hit = sr * .0012 | 0; this.left = 0; this.next = 0; this.gap = 1; this.x = buf(); }
  run(out, n, g) {
    const { x, z, kz } = this; if (this.next > 0) { this.next -= n; if (this.next <= 0 && this.left > 0) { this.left--; this.e = this.hit; this.next += this.gap; } }
    for (let i = 0; i < n; i++) { z[0] += kz * ((this.e > 0 ? 95 : 0) - z[0]); if (this.e > 0) this.e--; x[i] = z[0]; } this.m.mix(x, out, n, g);
  }
}

const TALK = [[[690, 5], [1150, 7], [2600, 8]], [[480, 5], [1720, 8], [2500, 8]], [[420, 5], [860, 6], [2350, 8]]];
export class Ambience {
  constructor(sr) {
    this.sr = sr; this.rng = new Rng(9); this.crowd = 0; this.cheer = 0; this.river = 0; this.z = f64(12); this.a = buf(); this.b = buf(); this.l = buf(); this.r = buf(); this.o = buf(); this.s = [buf(), buf(), buf()];
    this.men = Array.from({ length: 12 }, (_, i) => ({ f: 120.5 + 22 * i, p: i / 12 + .01, e: 1e-9, t: 1e-9, n: 0, gl: 1e-9, s: i % 3 })); this.form = TALK.map(b => b.map(([q, w]) => new Biquad(sr).bp(q, w))); this.airL = new Biquad(sr).bp(900, .5); this.airR = new Biquad(sr).bp(1100, .5);
    this.wh = [0, 1].map(() => ({ on: 0, len: 1, p: .5, f: 2500.5, f1: 2500.5, d: .5, e: 1e-9, l: .5 })); this.bub = Array.from({ length: 4 }, () => ({ p: .5, f: 600.5, e: 1e-9, k: .999 })); this.rivL = new Biquad(sr).bp(620, .4); this.rivR = new Biquad(sr).bp(760, .4);
    this.birds = Array.from({ length: 14 }, () => ({ p: .5, r: 9.5, a: .5, e: 1e-9, l: .5, t: .5, w: .5 })); this.fl = 0; this.fbL = new Biquad(sr).bp(1700, .7); this.fbR = new Biquad(sr).bp(2100, .7);
    this.bells = [220, 261.6, 293.7, 349.2].map(q => new Bell(sr, q)); this.ring = 0; this.bg = .5; this.bp = .5; this.al = 0; this.at = .5; this.ap = .5; this.ag = .5; this.apan = .5; this.alp = .5; this.kind = 0; this.v = .5;
  }
  bell(g, pan) { this.bg = g; this.bp = pan; const { sr } = this; this.bells.forEach((b, i) => { b.gap = [2.31, 1.97, 1.73, 1.49][i] * sr | 0; b.left = 7 + i; if (!(b.next > 0)) b.next = 1 + (i * .53 + .02) * sr | 0; }); this.ring = 24 * sr; }
  pigeons(g, pan) { const { rng } = this; for (const b of this.birds) { b.r = rng.range(8, 12.5); b.a = g * rng.range(.35, 1); b.p = rng.uni(); b.l = clamp(.5 + pan * .4 + rng.next() * .4); b.t = rng.range(.6, 1.9); b.w = rng.uni() * .35; } this.fl = 2.6 * this.sr; }
  alarm(g, pan) { this.al = 7.5 * this.sr; this.at = 0; this.ag = g; this.apan = pan; this.kind = this.rng.uni() < .5 ? 0 : 1; }
  run(L, R, S, n) {
    const { sr, rng, z, a, b, l, r, s } = this, c = this.crowd, ch = this.cheer; this.cheer *= Math.exp(-n / sr / 1.7); if (this.cheer < 1e-6) this.cheer = 0;
    if (c + ch > .004) {                                                                    // people: voices with pitch glides through vowel formants, on a bed of breath
      const lvl = Math.min(1.5, c * .55 + ch), hot = clamp(c * .5 + ch * 1.2), kg = pole(3, sr), { men, wh } = this; rng.fill(a, n); rng.fill(b, n); l.fill(0); r.fill(0); for (let k = 0; k < 3; k++) s[k].fill(0);
      for (let k = 0; k < 12; k++) {
        const m = men[k]; if (--m.n <= 0) { m.n = rng.range(.12, lerp(.45, .9, hot)) * sr / n | 0; m.t = rng.uni() < .35 + .5 * hot ? rng.range(.4, 1) : 1e-9; m.gl = rng.range(-.1, .5) * hot; m.f = rng.range(125, 300) * (1 + .5 * hot); m.s = rng.uni() * 3 | 0; }
        const o = s[m.s], up = 1 + m.gl / sr, t = m.t; let { e, f, p } = m; for (let i = 0; i < n; i++) { e += .0006 * (t - e); f *= up; p += f / sr; if (p >= 1) p -= 1; o[i] += (p * 2 - 1) * e; } m.e = e; m.f = f; m.p = p;
      }
      for (let k = 0; k < 3; k++) { const F = this.form[k], gl = (k === 0 ? .9 : k === 1 ? .5 : .75) * .16, gr = (k === 0 ? .6 : k === 1 ? .95 : .7) * .16, o = this.o; o.fill(0); F[0].mix(s[k], o, n, 1.3); F[1].mix(s[k], o, n, .8); F[2].mix(s[k], o, n, .35); for (let i = 0; i < n; i++) { l[i] += o[i] * gl; r[i] += o[i] * gr; } }
      z[0] += (1 - (1 - kg) ** n) * (a[0] * .3 - z[0]); z[1] += (1 - (1 - kg) ** n) * (b[0] * .3 - z[1]); this.airL.mix(a, l, n, .22 * (1 + clamp(z[0] * 9, -.7, 1))); this.airR.mix(b, r, n, .22 * (1 + clamp(z[1] * 9, -.7, 1)));
      for (let k = 0; k < 2; k++) {                                                         // whistles
        const q = wh[k]; if (q.on <= 0) { if (hot > .35 && rng.uni() < .9 * n / sr) { q.len = q.on = rng.range(.25, .7) * sr | 0; q.f = rng.range(1900, 2700); q.f1 = q.f * rng.range(1, 1.45); q.d = 0; q.l = rng.uni(); } continue; }
        let { p, d, e, on } = q; const st = (q.f1 - q.f) / q.len, off = sr * .03, gl = .05 * hot * q.l, gr = .05 * hot * (1 - q.l); for (let i = 0; i < n; i++) { on--; d += st; p += (q.f + d + 40 * SINE[on * 7 / sr * 4096 & 4095]) / sr; if (p >= 1) p -= 1; e += .002 * ((on > off ? 1 : 0) - e); const y = SINE[p * 4096 | 0] * e; l[i] += y * gl; r[i] += y * gr; } q.p = p; q.d = d; q.e = e; q.on = on;
      }
      for (let i = 0; i < n; i++) { L[i] += l[i] * lvl; R[i] += r[i] * lvl; S[i] += (l[i] + r[i]) * .5 * lvl; }
    }
    if (this.river > .003) {
      const g = this.river * .3, kg = 1 - Math.exp(-2 * Math.PI * 1.3 * n / sr); rng.fill(a, n); rng.fill(b, n); z[2] += kg * (a[0] - z[2]); z[3] += kg * (b[0] - z[3]); this.rivL.mix(a, L, n, g * (.8 + clamp(z[2] * 1.2, -.5, .6))); this.rivR.mix(b, R, n, g * (.8 + clamp(z[3] * 1.2, -.5, .6)));
      for (let k = 0; k < 4; k++) { const u = this.bub[k]; if (u.e < .003) { if (rng.uni() < 7 * n / sr) { u.e = rng.range(.2, 1); u.f = rng.range(380, 1300); u.k = Math.exp(-1 / (sr * rng.range(.008, .025))); u.p = 0; } continue; } let { e, f, p } = u; const up = 1 + 3 / sr; for (let i = 0; i < n; i++) { e *= u.k; f *= up; p += f / sr; if (p >= 1) p -= 1; const y = SINE[p * 4096 | 0] * e * g; L[i] += y * .1; R[i] += y * .07; } u.e = e; u.f = f; u.p = p; }
    }
    if (this.fl > 0) {                                                                      // wing beats: bursts of air at 8 to 12 Hz per bird
      const dt = n / sr, { birds } = this; l.fill(0); r.fill(0); rng.fill(a, n); rng.fill(b, n); this.fl -= n;
      for (let k = 0; k < 14; k++) { const q = birds[k]; if (q.w > 0) { q.w -= dt; continue; } q.t -= dt; if (q.t < 0) q.a *= .9; let { p, e } = q; const inc = q.r / sr; for (let i = 0; i < n; i++) { p += inc; if (p >= 1) { p -= 1; e = q.a * (.8 + .2 * a[i]); } e *= .9988; l[i] += e * (1 - q.l); r[i] += e * q.l; } q.p = p; q.e = e; }
      for (let i = 0; i < n; i++) { a[i] *= l[i]; b[i] *= r[i]; } l.fill(0); r.fill(0); this.fbL.mix(a, l, n, .34); this.fbR.mix(b, r, n, .34); for (let i = 0; i < n; i++) { L[i] += l[i]; R[i] += r[i]; S[i] += (l[i] + r[i]) * .5; }
    }
    if (this.ring > 0) { const pl = this.bg * (1 - Math.max(0, this.bp) * .7), pr = this.bg * (1 + Math.min(0, this.bp) * .7), sd = this.bg * .7; this.ring -= n; l.fill(0); for (let k = 0; k < 4; k++) this.bells[k].run(l, n, .16); for (let i = 0; i < n; i++) { L[i] += l[i] * pl; R[i] += l[i] * pr; S[i] += l[i] * sd; } }
    if (this.al > 0) {
      let { at, ap, alp, al } = this; const kind = this.kind, pl = 1 - Math.max(0, this.apan) * .7, pr = 1 + Math.min(0, this.apan) * .7, g = .1 * this.ag, far = this.v * .02;
      for (let i = 0; i < n; i++, al--) {
        at += 1 / sr; const k = at % 6, f = kind ? (k < 3 ? 760 + 1500 * Math.abs((at * 2.2) % 1 * 2 - 1) : at * 4 % 1 < .5 ? 960 : 1320) : (k < 3.2 ? (at * 5.5 % 1 < .5 ? 1450 : 880) : 700 + 1700 * (at * 3.4 % 1)); ap += f / sr; if (ap >= 1) ap -= 1;
        const x = Math.max(-1, Math.min(1, SINE[ap * 4096 | 0] * 2.4)); alp += .3 * (x - alp); const y = alp * g * Math.min(1, at * 30) * Math.min(1, Math.max(0, al) / sr / 2) / (1 + at * far); L[i] += y * pl; R[i] += y * pr; S[i] += y * .9;
      }
      this.at = at; this.ap = ap; this.alp = alp; this.al = al;
    }
  }
}

// One-shot dispatcher (impacts, tones, starter motor).
export class Shots {
  constructor(sr) { this.sr = sr; this.rng = new Rng(21); this.hits = Array.from({ length: 8 }, (_, i) => new Hit(sr, 31 + i)); this.tones = Array.from({ length: 8 }, () => new Tone(sr)); this.st = 0; this.sp = .5; this.sf = 90.5; this.sz = 1e-9; this.a = buf(); }
  hit(name, g, pan) { let h = this.hits[0]; for (const x of this.hits) if (x.on < h.on) h = x; h.start(HITS[name], g, clamp(pan, -1, 1)); }
  tone(...a) { let h = this.tones[0]; for (const x of this.tones) if (x.on < h.on) h = x; h.start(...a); }
  starter() { this.st = 1.7 * this.sr | 0; this.sf = 90.5; }
  run(L, R, S, n, rpm) {
    for (let i = 0; i < 8; i++) { const h = this.hits[i], t = this.tones[i]; if (h.on > 0) h.run(L, R, S, n); if (t.on > 0) t.run(L, R, S, n); }
    if (this.st <= 0) return; const { sr, a } = this; if (rpm > 2500) this.st = Math.min(this.st, sr * .12 | 0);      // electric starter in the gearbox: gear whine loaded by every compression
    let { sf, sp, sz, st } = this; this.rng.fill(a, n);
    for (let i = 0; i < n && st > 0; i++, st--) { sf += (1080 - sf) / (.33 * sr); sp += sf / sr; if (sp >= 950) sp -= 950; const p = sp * 4096, am = .62 + .38 * SINE[p / 19 & 4095]; sz += .22 * (a[i] - sz); const y = (SINE[p & 4095] * .5 + SINE[p * 2 & 4095] * .28 + SINE[p * 3.02 & 4095] * .16 + SINE[p * .5 & 4095] * .2 + sz * .55) * am * .2 * Math.min(1, st / (sr * .1)); L[i] += y; R[i] += y; S[i] += y * .4; }
    this.sf = sf; this.sp = sp; this.sz = sz; this.st = st;
  }
}

// Rain: a soft broad bed made of noise and countless small ticks, single drops close to the ears, patter on helmet and bodywork, spray from the tyres, the swish of a puddle now and then.
// Nothing runs and no random number is drawn while it is dry, so without rain the sound is the same to the last bit.
const DROPS = 10;
export class Rain {
  constructor(sr) {
    this.sr = sr; this.rng = new Rng(31); this.z = f64(20); this.a = buf(); this.b = buf(); this.l = buf(); this.r = buf(); for (const k of ['dy', 'dz', 'd1', 'd2', 'dl', 'dr']) this[k] = f64(DROPS); this.di = 0;
    const shell = k => new Modes(sr, [[290 + k * 22, 2, 1], [640 - k * 35, 2.6, 1], [1380 + k * 90, 3, .75], [2900 - k * 160, 3, .45]]); this.shL = shell(0); this.shR = shell(1);      // a hollow carbon shell, not quite the same on both sides
    this.out = 0; this.road = 0; this.v = 0; this.pat = 0; this.near = 1; this.gust = 1; this.sw = 0; this.st = 1; this.sl = 0; this.sr_ = 0; this.sd = 1; this.lift = 1; this.awake = false;
  }
  // rain 0..1, tunnel 0..1, v: m/s, pat: how close the listener sits to helmet and bodywork, near: how open the listener's place is, duck: how far the engine pushes everything else back (the rain gives way a little less)
  set(rain, tunnel, v, pat, near, duck, dt) {
    this.out = rain * (1 - tunnel); this.near = near; this.lift = (1 - .72 * duck) ** -.85; this.v = v; this.pat = pat; this.road += (this.out - this.road) * (1 - Math.exp(-dt / (this.out > this.road ? .12 : .8)));      // the tyres carry water into the tunnel for a moment
    if (this.out > .001) this.awake = true; else if (this.awake && this.road < .002 && this.sw < 1e-4) { this.awake = false; this.road = 0; this.z.fill(0); this.dy.fill(0); this.dz.fill(0); }
  }
  // aL, aR: rain around the listener; L, R, S: what belongs to the car
  run(aL, aR, L, R, S, n) {
    if (!this.awake) return; const { sr, rng, z, a, b, l, r, dy, dz, d1, d2, dl, dr, out, v } = this, sec = n / sr, V = Math.min(1.15, v / 85), wet = this.road; rng.fill(a, n); rng.fill(b, n);
    this.gust += (1 + .9 * rng.next() - this.gust) * (1 - Math.exp(-sec / .5));
    const bed = .021 * out * this.gust * this.lift, tick = .20 * out * this.lift, th = 1 - .022 * (.4 + .6 * out), k0 = pole(5200, sr), k1 = pole(650, sr), k2 = pole(3800, sr), k3 = pole(1500, sr);
    if (rng.uni() < sec * 34 * out) {                                                        // one drop close by: mostly a dry tick, sometimes the little chirp of a bubble in a puddle
      const i = this.di = (this.di + 1) % DROPS, plip = rng.uni() < .16, f = plip ? 900 + 1500 * rng.uni() : 1900 + 4200 * rng.uni(), t = plip ? .009 + .012 * rng.uni() : .0007 + .0022 * rng.uni(), R0 = Math.exp(-1 / (t * sr)), w = 2 * Math.PI * f / sr, g = (.012 + .075 * rng.uni() ** 4) * (plip ? .6 : 1) * this.near, p = rng.next() * .9;
      d1[i] = 2 * R0 * Math.cos(w); d2[i] = -R0 * R0; dy[i] = 0; dz[i] = -Math.sin(w) / (R0 * R0); dl[i] = g * Math.sqrt(.5 - .5 * p); dr[i] = g * Math.sqrt(.5 + .5 * p);
    }
    for (let i = 0; i < n; i++) {
      const x = a[i], y = b[i]; z[0] += k0 * (x - z[0]); z[1] += k1 * (z[0] - z[1]); z[2] += k0 * (y - z[2]); z[3] += k1 * (z[2] - z[3]);
      z[4] += k2 * ((x > th ? y : 0) - z[4]); z[5] += k3 * (z[4] - z[5]); z[6] += k2 * ((x < -th ? y : 0) - z[6]); z[7] += k3 * (z[6] - z[7]);
      l[i] = (z[0] - z[1]) * bed + (z[4] - z[5]) * tick; r[i] = (z[2] - z[3]) * bed + (z[6] - z[7]) * tick;
    }
    for (let k = 0; k < DROPS; k++) { let y1 = dy[k], y2 = dz[k]; if (y1 * y1 + y2 * y2 < 1e-9) { dy[k] = dz[k] = 0; continue; } const c = d1[k], d = d2[k], gl = dl[k], gr = dr[k]; for (let i = 0; i < n; i++) { const y = c * y1 + d * y2; y2 = y1; y1 = y; l[i] += y * gl; r[i] += y * gr; } dy[k] = y1; dz[k] = y2; }
    for (let i = 0; i < n; i++) { aL[i] += l[i]; aR[i] += r[i]; }
    // patter: every drop is a short burst that makes the shell ring; the faster the car, the more of them
    const pt = this.pat * out; if (pt > .001) {
      const rate = sec * (70 + 3.2 * v) * out, kd = Math.exp(-1 / (.0011 * sr)), g = pt * (1.1 + 1.3 * V) * this.lift; let m = rate | 0; if (rng.uni() < rate - m) m++; let eL = z[8], eR = z[9]; const at = m ? rng.uni() * n | 0 : -1; l.fill(0); r.fill(0);
      for (let i = 0; i < n; i++) { if (i === at) { const h = .10 + .9 * rng.uni() ** 5, p = rng.uni(); eL += h * p; eR += h * (1 - p); } eL *= kd; eR *= kd; l[i] = a[i] * eL; r[i] = b[i] * eR; } z[8] = eL; z[9] = eR;
      this.shL.mix(l, L, n, g * .9); this.shR.mix(r, R, n, g * .9); for (let i = 0; i < n; i++) { L[i] += l[i] * g * .10; R[i] += r[i] * g * .10; }
    }
    // spray: water thrown up by four wide tyres, a hiss that grows with speed and is never quite even
    if (wet > .001 && v > 1) {
      const h = wet * .036 * V ** 1.5 * this.lift, kh = pole(2600 + 3600 * V, sr), kl = pole(900, sr), kg = pole(9, sr);
      for (let i = 0; i < n; i++) { const x = b[i], y = a[i]; z[10] += kg * (x - z[10]); z[11] += kg * (y - z[11]); z[12] += kh * (x - z[12]); z[13] += kl * (z[12] - z[13]); z[14] += kh * (y - z[14]); z[15] += kl * (z[14] - z[15]); const el = 1 + z[10] * 9, er = 1 + z[11] * 9; L[i] += (z[12] - z[13]) * h * (el < .3 ? .3 : el); R[i] += (z[14] - z[15]) * h * (er < .3 ? .3 : er); }
      if (this.st > .5 && v > 8 && rng.uni() < sec * .55 * wet * Math.min(1.3, v / 40)) { const p = (rng.uni() < .5 ? -1 : 1) * (.25 + .5 * rng.uni()), g = (.35 + .65 * rng.uni()) * wet * (.35 + .65 * V) * this.lift; this.st = 0; this.sd = .07 + .10 * rng.uni(); this.sl = g * Math.sqrt(.5 - .5 * p); this.sr_ = g * Math.sqrt(.5 + .5 * p); }
    }
    if (this.st < this.sd * 7) {                                                             // a puddle: thump of water, then the swish
      let e = this.sw; const t = this.st, ke = 1 - Math.exp(-1 / ((t < .014 ? .006 : this.sd) * sr)), tg = t < .014 ? 1 : 0, f = 2 * Math.sin(Math.PI * Math.min(.2, (420 + 2600 * (1 - Math.exp(-t / .05))) / sr)); let s0 = z[16], s1 = z[17], s2 = z[18];
      for (let i = 0; i < n; i++) { e += ke * (tg - e); s0 += f * s1; const hp = a[i] - s0 - 1.1 * s1; s1 += f * hp; s2 += .03 * (b[i] - s2); const y = (s1 * .20 + s2 * .5 * e) * e; L[i] += y * this.sl; R[i] += y * this.sr_; S[i] += y * .3 * (this.sl + this.sr_); }
      z[16] = s0; z[17] = s1; z[18] = s2; this.sw = e; this.st += sec;
    } else this.sw = 0;
  }
}
