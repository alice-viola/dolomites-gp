// Where the car is heard: slap-back between the houses, dense tail, tunnel, echo from the mountains, and Doppler propagation to a trackside microphone.
import { clamp, lerp, smooth, pole, Rng } from './dsp.js';

const C = 343, TAPS = 8;
// Image sources of a corridor: how often each wall distance is counted, number of bounces.
const NL = [2, 0, 2, 2, 4, 2, 4, 4], NR = [0, 2, 2, 2, 2, 4, 4, 4], ORD = [1, 1, 2, 2, 3, 3, 4, 4];       // even taps come from the left, odd ones from the right

export class Street {
  constructor(sr) {
    this.sr = sr; this.rng = new Rng(11); const f64 = n => new Float64Array(n);
    this.N = 1 << Math.ceil(Math.log2(.5 * sr)); this.buf = new Float32Array(this.N); this.w = 0;
    this.d = f64(TAPS).fill(800); this.e = f64(TAPS).fill(800); this.x = f64(TAPS).fill(1); this.g = f64(TAPS); this.gt = f64(TAPS); this.lp = f64(TAPS); this.k = f64(TAPS);
    this.face = f64(2).fill(1); this.faceT = f64(2).fill(1); this.run_ = 0;                       // facade rhythm: windows, doors, side streets
    // late tail: 8 delay lines, Householder feedback
    this.len = [29.3, 35.9, 42.7, 49.1, 57.3, 66.1, 76.9, 90.7].map(ms => ms * sr / 1000 | 0); this.L = 8192 * (sr > 60000 ? 2 : 1); this.fb = new Float32Array(8 * this.L); this.fw = 0;
    this.fg = f64(8); this.fl = f64(8); this.fh = f64(8); this.rt = .3; this.damp = 4000; this.level = 0; this.mod = 0;
    this.ap = [4.3, 6.7, 9.1, 5.3, 7.9, 10.7].map(ms => new Float32Array(ms * sr / 1000 | 0)); this.ai = new Int32Array(6);
    // valley: slow, dark echoes from the mountain sides
    this.VN = 1 << Math.ceil(Math.log2(3 * sr)); this.vb = new Float32Array(this.VN); this.vt = [.71, 1.13, 1.62, 2.17, 2.74].map(s => s * sr | 0); this.vl = f64(4); this.valley = 0;
    this.tun = 0; this.fk = .3; this.dn = 1e-12;                                            // dn: inaudible, keeps the feedback out of the slow denormal range
  }
  // along: distance between car and listener; wet: how much of the space this view lets through
  set(wl, wr, h, tunnel, along, speed, wet, dt) {
    const { sr, d, e, x, gt, k, rng } = this, W = wl + wr, built = smooth(.5, 9, h);
    this.tun += (tunnel - this.tun) * (1 - Math.exp(-dt / .12)); const t = this.tun, a = Math.max(3, along);
    this.run_ += speed * dt; if (this.run_ > 4.5) { this.run_ = 0; for (let s = 0; s < 2; s++) this.faceT[s] = rng.range(.45, 1.3); }
    const fk = 1 - Math.exp(-speed * dt / 1.1); for (let s = 0; s < 2; s++) this.face[s] += (this.faceT[s] - this.face[s]) * fk;
    for (let i = 0; i < TAPS; i++) {
      const ord = ORD[i], side = i & 1 ? 1 : -1, lat = NL[i] * wl + NR[i] * wr, path = Math.hypot(a, lat), target = clamp((path - a) / C * sr + 8, 8, this.N - 200);
      const near = side < 0 ? wl : wr, solid = Math.max(t, built) * smooth(60, 25, near);
      gt[i] = a / path * Math.pow(lerp(.74, .9, t), ord) * solid * lerp(1, this.face[i & 1], 1 - t) * wet * 1.6;
      k[i] = pole(lerp(7200, 11000, t) / ord ** .8, sr);
      if (x[i] >= 1) { const g = target - d[i]; if (Math.abs(g) > 40) { e[i] = target; x[i] = 0; } else d[i] += clamp(g, -.02 * dt * sr, .02 * dt * sr); }
    }
    // Sabine for a street without a roof: energy leaves through the sky
    const H = Math.max(h, .1), w = Math.max(W, 4), rt = clamp(.161 * w * H / (w * 1.12 + .22 * H), .15, 2.1), open = H / (H + .75 * w);
    const s = 1 - Math.exp(-dt / .15);
    this.rt += (lerp(rt, 2.9, t) - this.rt) * s; this.damp += (lerp(lerp(2600, 4200, open), 8500, t) - this.damp) * s;
    this.level += (lerp(1.45 * open ** 1.5 * built, .95, t) * wet - this.level) * s;
    this.valley += (.5 * (1 - .6 * open) * (1 - t) * Math.sqrt(.15 / Math.max(this.rt, .15)) * wet - this.valley) * s;      // it passes through the tail network, which amplifies it more the longer the street rings
    for (let i = 0; i < 8; i++) { this.fg[i] = 10 ** (-3 * this.len[i] / sr / this.rt); }
    this.fk = pole(this.damp, sr);
  }
  // src: mono send (dry engine and effects); adds the space to L/R
  run(src, L, R, n) {
    const { buf, N, d, e, x, g, gt, lp, k, fb, len, fg, fl, fh, ap, ai, vb, VN, vt, vl, sr } = this, M = N - 1, LM = this.L - 1, VM = VN - 1, xs = 1 / (.035 * sr), fk = this.fk, level = this.level, valley = this.valley, gs = 1 - Math.exp(-1 / (.012 * sr)), kv = pole(1500, sr), khp = pole(110, sr);
    let { w, fw } = this; const dn = this.dn = -this.dn; this.mod = (this.mod + n / sr * .37) % 1; const m0 = 5 + 4 * Math.sin(2 * Math.PI * this.mod), m1 = 5 + 4 * Math.cos(2 * Math.PI * this.mod);
    for (let s = 0; s < n; s++) {
      const v = src[s] + dn; buf[w & M] = v; let el = 0, er = 0;
      for (let i = 0; i < TAPS; i++) {
        g[i] += gs * (gt[i] - g[i]); if (g[i] < 1e-4) { if (x[i] < 1) { x[i] = 1; d[i] = e[i]; } continue; }
        let rp = w - d[i] + N, ip = rp | 0, a = buf[ip & M]; a += (rp - ip) * (buf[(ip + 1) & M] - a);
        if (x[i] < 1) { rp = w - e[i] + N; ip = rp | 0; let b = buf[ip & M]; b += (rp - ip) * (buf[(ip + 1) & M] - b); a += (b - a) * x[i]; x[i] += xs; if (x[i] >= 1) d[i] = e[i]; }
        lp[i] += k[i] * (a - lp[i]); a = lp[i] * g[i]; if (i & 1) { er += a; el += a * .22; } else { el += a; er += a * .22; }
      }
      L[s] += el; R[s] += er;
      // mountains
      vb[w & VM] = v; const e0 = vb[(w - vt[0]) & VM] * .8 + vb[(w - vt[2]) & VM] * .9 + vb[(w - vt[4]) & VM] * .6, e1 = vb[(w - vt[1]) & VM] * .9 + vb[(w - vt[3]) & VM] * .75;
      vl[0] += kv * (e0 - vl[0]); vl[1] += kv * (vl[0] - vl[1]); vl[2] += kv * (e1 - vl[2]); vl[3] += kv * (vl[2] - vl[3]);
      // tail: diffusers, then the feedback network
      let a = (v * .55 + el * .5) * level + vl[1] * valley, b = (v * .55 + er * .5) * level + vl[3] * valley;
      for (let q = 0; q < 3; q++) { const u = ap[q], i = ai[q], z = u[i], y = z - .62 * a; u[i] = a + .62 * y; a = y; ai[q] = i + 1 === u.length ? 0 : i + 1; }
      for (let q = 3; q < 6; q++) { const u = ap[q], i = ai[q], z = u[i], y = z - .62 * b; u[i] = b + .62 * y; b = y; ai[q] = i + 1 === u.length ? 0 : i + 1; }
      let sum = 0, ol = 0, or = 0;
      for (let i = 0; i < 8; i++) {
        const o = i * this.L; let y;
        if (i === 6 || i === 7) { const rp = fw - len[i] + (i === 6 ? m0 : m1) + LM + 1, ip = rp | 0, p = fb[o + (ip & LM)]; y = p + (rp - ip) * (fb[o + ((ip + 1) & LM)] - p); } else y = fb[o + ((fw - len[i]) & LM)];
        fl[i] += fk * (y - fl[i]); fh[i] += khp * (fl[i] - fh[i]); y = (fl[i] - fh[i] * .5) * fg[i]; sum += y; vv[i] = y; if (i & 1) or += i & 2 ? -y : y; else ol += i & 2 ? -y : y;
      }
      sum *= .25; for (let i = 0; i < 8; i++) fb[i * this.L + fw] = vv[i] - sum + (i & 1 ? b : a) * .5;
      L[s] += ol; R[s] += or;
      w = (w + 1) & 0x3fffffff; fw = (fw + 1) & LM;
    }
    this.w = w; this.fw = fw;
  }
}
const vv = new Float64Array(8);

// Trackside microphone: time of flight (so the Doppler shift is exact), air absorption, ground reflection comb, distance law, wake of the passing car.
export class FlyBy {
  constructor(sr) { this.sr = sr; this.N = 1 << Math.ceil(Math.log2(2.7 * sr)); this.buf = new Float32Array(this.N); this.w = 0; this.pos = this.p0 = 60; this.old = this.o0 = 60; this.want = 60; this.vel = 0; this.ov = 0; this.x = 1; this.z = new Float64Array(8); this.g = 0; this.gt = 0; this.pl = this.pl_ = .7; this.pr = this.pr_ = .7; this.kl = .5; this.gd = this.gdT = 1.5; this.wake = 0; this.rng = new Rng(17); for (const k of ['y', 'g_', 'y2', 'g2', 'na', 'nb']) this[k] = new Float64Array(128); }
  feed(a, b, n) { const { buf, w } = this, M = this.N - 1; for (let i = 0; i < n; i++) buf[(w + i) & M] = (a[i] + b[i]) * .5; this.w = (w + n) & 0x3fffffff; }      // other views keep the history filled, so a cut to this camera has sound at once
  cut(dist, vr, speed) { this.old = this.pos; this.ov = this.vel; this.pos = this.want = this.seen(clamp(dist, 1.5, 800), vr, speed); this.vel = C * vr / (C + vr); this.x = 0; }      // new camera: cross-fade instead of a pitch swoop
  // The sound that arrives now left the car some time ago. For a car on a straight line this is the distance it had then: a moving source, not a moving listener.
  seen(d, vr, v) { v = Math.min(Math.max(v, Math.abs(vr)), 250); return d * C * (Math.sqrt(vr * vr + C * C - v * v) - vr) / (C * C - v * v); }
  // dist in metres, vr its rate of change (positive: moving away), speed of the car
  set(dist, vr, pan, speed, dt) {
    const e = Math.min(this.seen(clamp(dist, 1.5, 800), vr, speed), 850); this.vel += ((e - this.want) / dt - this.vel) * (1 - Math.exp(-dt / .015)); this.want = e;
    this.p0 = this.pos; this.pos = clamp(this.pos + this.vel * dt + (e - this.pos) * (1 - Math.exp(-dt * 12)), 1.5, 850); this.o0 = this.old; this.old = clamp(this.old + this.ov * dt, 1.5, 850);
    const d = this.pos, air = 13500 / (1 + d / 95) + 800;                                        // corner of the two-pole air absorption
    this.kl = pole(air, this.sr); this.gt = 4.6 * (9 / (9 + d)) ** .8; const p = pan * Math.PI / 4 * (1 - .4 * smooth(10, 2, d)); this.pl_ = Math.cos(p + Math.PI / 4); this.pr_ = Math.sin(p + Math.PI / 4);
    const gust = (speed / 85) ** 2 * (7 / (7 + d)) ** 2 * (vr > 0 ? 1 : .35); this.wake += (gust - this.wake) * (1 - Math.exp(-dt / (gust > this.wake ? .03 : .3)));
    this.gdT = 2 * .8 * 1.7 / Math.max(d, 2) / C * this.sr + .5;
  }
  // n samples read p samples behind the write head, a delay that changes by dp per sample: this is the Doppler shift (cubic interpolation).
  tap(out, n, p, dp) {
    const { buf, w } = this, M = this.N - 1, B = this.N * 2;
    for (let s = 0; s < n; s++) { p += dp; const rp = w + s - p + B, i = rp | 0, f = rp - i, a = buf[(i - 1) & M], b = buf[i & M], c = buf[(i + 1) & M], d = buf[(i + 2) & M], c1 = .5 * (c - a), c2 = a - 2.5 * b + 2 * c - .5 * d, c3 = .5 * (d - a) + 1.5 * (b - c); out[s] = ((c3 * f + c2) * f + c1) * f + b; }
  }
  run(src, L, R, n) {
    const { sr, z, y, g_: g, y2, g2, na, nb, kl } = this, M = this.N - 1, s2 = sr / C, xs = 1 / (.05 * sr), gs = 1 - Math.exp(-1 / (.01 * sr)), kw = pole(260, sr), kw2 = pole(45, sr), wk = this.wake * 2.4, p = this.p0 * s2 + 4, dp = (this.pos - this.p0) * s2 / n, gd0 = this.gd, dg = (this.gdT - gd0) * (1 - Math.exp(-n / (.01 * sr))) / n, w = this.w;
    for (let s = 0; s < n; s++) this.buf[(w + s) & M] = src[s];
    this.tap(y, n, p, dp); this.tap(g, n, p + gd0, dp + dg); this.gd = gd0 + dg * n;
    if (this.x < 1) { const o = this.o0 * s2 + 4, dq = (this.old - this.o0) * s2 / n; let { x } = this; this.tap(y2, n, o, dq); this.tap(g2, n, o + gd0, dq + dg); for (let s = 0; s < n; s++) { const u = x < 1 ? x : 1; y[s] = y2[s] + (y[s] - y2[s]) * u; g[s] = g2[s] + (g[s] - g2[s]) * u; x += xs; } this.x = x; }
    this.rng.fill(na, n); this.rng.fill(nb, n); let gn = this.g, { pl, pr } = this;
    for (let s = 0; s < n; s++) {
      gn += gs * (this.gt - gn); pl += gs * (this.pl_ - pl); pr += gs * (this.pr_ - pr);
      z[2] += .32 * (g[s] - z[2]); z[0] += kl * (y[s] + z[2] * .72 - z[0]); z[1] += kl * (z[0] - z[1]); const q = z[1] * gn; src[s] = q * .8;      // asphalt keeps most of the lows and mids
      z[3] += kw * (na[s] - z[3]); z[4] += kw2 * (z[3] - z[4]); z[5] += kw * (nb[s] - z[5]); z[6] += kw2 * (z[5] - z[6]);      // turbulent air behind the car
      L[s] += q * pl + (z[3] * .5 + z[4] * 2) * wk; R[s] += q * pr + (z[5] * .5 + z[6] * 2) * wk;
    }
    this.g = gn; this.pl = pl; this.pr = pr; this.w = (w + n) & 0x3fffffff;
  }
}
