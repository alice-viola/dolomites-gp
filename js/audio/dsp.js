// Small DSP toolbox shared by the engine, the acoustic space and the effects. No browser API; nothing allocates while running.
// Filters work on blocks: a tiny per-sample method that V8 does not inline returns a boxed number, which is garbage at audio rate.
export const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const db = x => 10 ** (x / 20);
export const pole = (f, fs) => 1 - Math.exp(-2 * Math.PI * f / fs);       // one-pole low-pass coefficient
export const fade = (t, fs) => 1 - Math.exp(-1 / (t * fs));               // one-pole coefficient from a time constant
export const SINE = new Float64Array(4097); for (let i = 0; i < 4097; i++) SINE[i] = Math.sin(i / 4096 * 2 * Math.PI);
const tiny = x => x < 1e-25 && x > -1e-25 ? 0 : x;                          // denormals are very slow on some processors

export class Rng {
  constructor(seed) { this.s = seed * 2654435761 | 1; }
  next() { let s = this.s; s ^= s << 13; s ^= s >>> 17; s ^= s << 5; this.s = s; return s * 4.656612873e-10; }          // -1..1
  uni() { return this.next() * .5 + .5; }
  range(a, b) { return a + (b - a) * this.uni(); }
  fill(out, n) { let s = this.s; for (let i = 0; i < n; i++) { s ^= s << 13; s ^= s >>> 17; s ^= s << 5; out[i] = s * 4.656612873e-10; } this.s = s; }
}

// Biquad (transposed direct form II): run works in place, mix adds g times the filtered signal to out.
export class Biquad {
  constructor(sr) { this.sr = sr; this.b0 = 1; this.b1 = this.b2 = this.a1 = this.a2 = this.z1 = this.z2 = 0; }
  c(b0, b1, b2, a0, a1, a2) { this.b0 = b0 / a0; this.b1 = b1 / a0; this.b2 = b2 / a0; this.a1 = a1 / a0; this.a2 = a2 / a0; return this; }
  w(f, q) { const w = 2 * Math.PI * Math.min(f / this.sr, .49); this.cs = Math.cos(w); this.al = Math.sin(w) / (2 * q); }
  lp(f, q = .707) { this.w(f, q); const { cs, al } = this; return this.c((1 - cs) / 2, 1 - cs, (1 - cs) / 2, 1 + al, -2 * cs, 1 - al); }
  hp(f, q = .707) { this.w(f, q); const { cs, al } = this; return this.c((1 + cs) / 2, -1 - cs, (1 + cs) / 2, 1 + al, -2 * cs, 1 - al); }
  bp(f, q = 1) { this.w(f, q); const { cs, al } = this; return this.c(al, 0, -al, 1 + al, -2 * cs, 1 - al); }
  peak(f, q, gain) { this.w(f, q); const { cs, al } = this, A = 10 ** (gain / 40); return this.c(1 + al * A, -2 * cs, 1 - al * A, 1 + al / A, -2 * cs, 1 - al / A); }
  low(f, gain) { this.w(f, .707); const { cs, al } = this, A = 10 ** (gain / 40), s = 2 * Math.sqrt(A) * al; return this.c(A * (A + 1 - (A - 1) * cs + s), 2 * A * (A - 1 - (A + 1) * cs), A * (A + 1 - (A - 1) * cs - s), A + 1 + (A - 1) * cs + s, -2 * (A - 1 + (A + 1) * cs), A + 1 + (A - 1) * cs - s); }
  high(f, gain) { this.w(f, .707); const { cs, al } = this, A = 10 ** (gain / 40), s = 2 * Math.sqrt(A) * al; return this.c(A * (A + 1 + (A - 1) * cs + s), -2 * A * (A - 1 + (A + 1) * cs), A * (A + 1 + (A - 1) * cs - s), A + 1 - (A - 1) * cs + s, 2 * (A - 1 - (A + 1) * cs), A + 1 - (A - 1) * cs - s); }
  run(x, n) { const { b0, b1, b2, a1, a2 } = this; let { z1, z2 } = this; for (let i = 0; i < n; i++) { const v = x[i], y = b0 * v + z1; z1 = b1 * v - a1 * y + z2; z2 = b2 * v - a2 * y; x[i] = y; } this.z1 = tiny(z1); this.z2 = tiny(z2); }
  mix(x, out, n, g) { const { b0, b1, b2, a1, a2 } = this; let { z1, z2 } = this; for (let i = 0; i < n; i++) { const v = x[i], y = b0 * v + z1; z1 = b1 * v - a1 * y + z2; z2 = b2 * v - a2 * y; out[i] += y * g; } this.z1 = tiny(z1); this.z2 = tiny(z2); }
}

// Parallel two-pole resonators (band-pass, unity gain at the peak) with one shared input; adds to out.
export class Modes {
  constructor(sr, list) { const n = this.n = list.length; this.sr = sr; for (const k of ['b', 'a1', 'a2', 'y1', 'y2']) this[k] = new Float64Array(n); this.x1 = this.x2 = 0; list.forEach(([f, q, g], i) => this.set(i, f, q, g)); }
  set(i, f, q, g = 1) { const w = 2 * Math.PI * Math.min(f / this.sr, .45), al = Math.sin(w) / (2 * q); this.b[i] = g * al / (1 + al); this.a1[i] = 2 * Math.cos(w) / (1 + al); this.a2[i] = -(1 - al) / (1 + al); }
mix(x, out, n, g) {
    const { x1, x2 } = this; for (let m = 0; m < this.n; m++) { const b = this.b[m], a = this.a1[m], c = this.a2[m]; let u = this.y1[m], v = this.y2[m], p = x1, q = x2; for (let i = 0; i < n; i++) { const w = x[i], y = b * (w - q) + a * u + c * v; q = p; p = w; v = u; u = y; out[i] += y * g; } this.y1[m] = tiny(u); this.y2[m] = tiny(v); }
    this.x2 = n > 1 ? x[n - 2] : x1; this.x1 = x[n - 1];
  }
}

// Linear-phase decimator, one per channel; the state is written twice so that the convolution never wraps.
export class Decimator {
  constructor(os, taps = os * 24 + 1, cut = .45) {
    this.n = taps; this.h = new Float64Array(taps); this.z = new Float64Array(taps * 2); this.w = 0;
    let sum = 0; const m = (taps - 1) / 2, beta = 6.2, I0 = x => { let s = 1, t = 1; for (let k = 1; k < 30; k++) { t *= (x / 2 / k) ** 2; s += t; } return s; };
    for (let i = 0; i < taps; i++) { const t = i - m, x = 2 * cut / os, y = t === 0 ? x : Math.sin(Math.PI * x * t) / (Math.PI * t); this.h[i] = y * I0(beta * Math.sqrt(Math.max(0, 1 - (t / m) ** 2))) / I0(beta); sum += this.h[i]; }
    for (let i = 0; i < taps; i++) this.h[i] /= sum;
  }
  push(x) { const w = this.w; this.z[w] = this.z[w + this.n] = x; this.w = w + 1 === this.n ? 0 : w + 1; }
  read() { const { h, z, w, n } = this, m = n >> 1; let s = h[m] * z[w + m]; for (let i = 0, a = w, b = w + n - 1; i < m; i++, a++, b--) s += h[i] * (z[a] + z[b]); return s; }
}
