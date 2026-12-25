// Naturally aspirated 3.0 litre 72-degree V10 (about 19,000 rpm), simulated instead of sampled. Pure DSP: no browser API, no allocation while running.
// Every cylinder is a small gas model (blow-down through a choked valve into a moving wave), every bank is five primary pipes, a 5-into-1 collector
// and a tail pipe (digital waveguides whose wave speed depends on the pressure, so full load forms real shock fronts), plus ten trumpets under an airbox.
// Non-linear propagation: a read head follows the arrival time of each wave element (Newton step along the characteristic). Crests overtake troughs; the
// limited head speed gives the shock a finite, band-limited thickness (about 30 us), which keeps 19,000 rpm free of aliasing.
// Pressures are in bar, flows are in "wave units" (pressure of the wave they launch), angles are table steps of 0.1 degree.

import { SINE, clamp, lerp, smooth, pole, Decimator, Modes } from './dsp.js';

const CYC = 7200, FIRE = CYC - 1020;                      // 720 degrees; a cylinder's cycle starts when its exhaust valve opens, 102 deg after firing
const EVD = 3020, IVO = 2100, IVD = 3020;                 // exhaust open 302 deg; intake opens 48 BTDC for 302 deg
const CRANK = 20.3, ROD = 108, VC = 1 / 12.2;             // 97 x 40.6 mm, compression 13.2
const VOL = new Float64Array(CYC + 2), DVOL = new Float64Array(CYC + 2), AEX = new Float64Array(CYC + 2), AIN = new Float64Array(CYC + 2), TRQ = new Float64Array(CYC + 2);
for (let j = 0; j < CYC + 2; j++) {
  const a = (102 + j / 10) * Math.PI / 180, s = Math.sin(a), q = Math.sqrt(ROD * ROD - CRANK * CRANK * s * s);
  VOL[j] = (CRANK * (1 - Math.cos(a)) + ROD - q) / (2 * CRANK) + VC;
  DVOL[j] = (s + CRANK * s * Math.cos(a) / q) / 2 * Math.PI / 1800;
  const e = j <= EVD ? Math.sin(Math.PI * j / EVD) ** 2 : 0, i = j >= IVO && j <= IVO + IVD ? Math.sin(Math.PI * (j - IVO) / IVD) ** 2 : 0;
  AEX[j] = 1 - (1 - e) ** 5; AIN[j] = 1 - (1 - i) ** 2.2;
  const c = (j + 1020) % CYC;                             // crank angle after firing, for the torque pulse
  TRQ[j] = c < 1700 ? Math.sin(Math.PI * Math.sqrt(c / 1700)) ** 2 : 0;
}

const N = 1024, M = N - 1;                                // waveguide buffers (samples at the oversampled rate)
const SPREAD = [.05, -.07, .03, .075, -.045, -.055, .065, -.02, .045, -.075];     // fixed cylinder differences: strength
const SKEW = [6, -10, 13, -5, -8, 9, -12, 3, 10, -6];                             // valve timing, tenths of a degree
const REACH = [0, .014, -.012, .022, -.017, .008, -.019, .013, .018, -.01];       // primary length
const ROW = [0, 1, 2, 3, 4].map(k => [Math.cos(Math.PI * (k + .5) / 5), Math.cos(2 * Math.PI * (k + .5) / 5)]);

export class V10 {
  constructor(sr, { os = sr > 150000 ? 1 : sr > 60000 ? 2 : 4, seed = 7 } = {}) {
    this.sr = sr; this.os = os; this.fs = sr * os; this.rng = seed * 7919 | 1;
    this.th = 0; this.rpm = 0; this.w = 0; this.wi = 0; this.t = 0;
    const f64 = n => new Float64Array(n);
    this.off = new Int32Array(10); for (let i = 0; i < 10; i++) { const b = i / 5 | 0, k = i % 5; this.off[i] = (CYC * 2 - 720 * (2 * k + b) + SKEW[i]) % CYC; } this.off0 = this.off.slice(); this.odd = this.up = 1;
    // tunables (see dev/audio.html)
    this.k = { vary: 1, noise: .5, hiss: .6, steep: 1.1, look: 1.6e-4, smear: 3600, back: .50, blow: 9.6, valve: .53, prim: .40, tail: .56, rt: 2.8, spread: 3.2, uneven: 3, low: .35, scatter: 1, flutter: .08, drift: .004, turb: .07, wide: .3, pop: 1, whine: 1, rattle: 1, rock: 1 };
    // exhaust
    this.F = f64(10 * N); this.B = f64(10 * N); this.TF = f64(2 * N); this.TB = f64(2 * N); this.D = f64(10); this.bk = new Int32Array(10); this.slow = f64(3); this.P = f64(10).fill(1);
    this.fy = f64(10); this.fs_ = f64(10); this.fm = f64(10); this.tm = f64(2); this.lb2 = f64(10); this.fd = f64(10).fill(60); this.ts = f64(2); this.td = f64(2).fill(30); this.lb = f64(10); this.ty = f64(2); this.lt = f64(2); this.uz = f64(2); this.nz = f64(2); this.nl = f64(2);
    this.burn = f64(10); this.pop = f64(2); this.popv = f64(2); this.popd = f64(2).fill(.99); this.film = f64(2); this.flow = 0; this.cg = 540;
    this.dec = [new Decimator(os), new Decimator(os)];
    // intake
    this.IF = f64(10 * 256); this.IB = f64(10 * 256); this.Pi = f64(10).fill(1); this.li = f64(10);
    this.box = new Modes(sr, [[95, 2, .5], [238, 4, .5], [472, 3.5, -.8], [860, 3.5, -.7], [985, 3.5, .9], [1720, 3, .6], [1510, 3, -1.1], [2650, 3, -.4], [2350, 3, .8], [3500, 2.5, .3], [3600, 2.5, -.6]]);
    // controls
    this.thr = 0; this.fill = 0; this.cut = 0; this.cutAll = 0; this.load = 0; this.over = 0; this.drive = 0; this.wheel = 0; this.mesh = 21; this.dither = 0; this.missed = f64(2); this.soft = false;
    // mechanical
    this.ph = f64(6); this.jit = f64(6); this.rat = 0; this.rz = f64(4); this.hx = f64(9); this.hz = f64(2); this.hy = f64(2); this.tz = 0;
    this.exA = new Float32Array(128); this.exB = new Float32Array(128); this.inM = new Float32Array(128); this.inS = new Float32Array(128); this.mech = new Float32Array(128); this.clat = new Float32Array(128); this.body = new Float32Array(128);
  }
  rand() { let s = this.rng; s ^= s << 13; s ^= s >>> 17; s ^= s << 5; this.rng = s; return s * 4.656612873e-10; }

  // Firing: throttle, misfires and every kind of ignition cut enter the sound here. Called once per cylinder and cycle, rpm / 12 times a second.
  ignite(i) {
    const { rpm, fill: f, missed, film, k } = this, b = i / 5 | 0, every = 12 / Math.max(rpm, 1000);
    if (k.scatter) { const s = (2 * (i % 5) + b + 9) % 10, p = (s & 1) * 5 + (s >> 1); this.off[p] = (this.off0[p] + CYC + Math.round((this.rand() + this.rand()) * 12.2 * k.scatter * this.up)) % CYC; }      // no two cycles burn alike: the exhaust valve sees its pressure a little earlier or later (all valves of that cylinder are closed now)
    let lit = rpm > 1500, tc = false; const all = this.cutAll > .5;
    if (all) lit = false; else if (lit && this.cut > .01) { this.dither += this.cut * (1 + .02 * this.rand() * k.vary); if (this.dither >= 1) { this.dither -= 1; lit = false; tc = true; } }
    const weak = lit && this.over > .5 ? .34 + .08 * this.rand() : 1;                            // fuel cut on the over-run, now and then one still lights
    if (lit && f < .3 && Math.abs(this.rand()) < .3 * (1 - f / .3) * k.vary) lit = false;            // huge valve overlap: nervous, missing idle
    const ve = .6 + .4 * smooth(4000, 16500, rpm), e = f * ve * (1 + SPREAD[i] * k.vary * this.odd) * (1 + this.rand() * k.vary * (k.flutter + .5 * Math.exp(-f * 8)));
    // unburnt charge collects in the red-hot exhaust and goes off when the next cylinder lights
    if (all || tc) missed[b] = Math.min(3, missed[b] + (tc ? 0 : .25) * (f + .1));
    else if (lit && missed[b] > .25 + 1.2 * Math.abs(this.rand())) { this.bang(b, (.35 + .42 * missed[b]) * (.75 + .35 * this.rand()) * (this.soft ? .45 : 1)); missed[b] = 0; }
    film[b] += (f - film[b]) * (1 - Math.exp(-2 * every / (f > film[b] ? .08 : .38)));               // fuel film on the ports, burns off in pops after the throttle closes
    if (this.over > .5 && Math.abs(this.rand()) < every * (1.2 + 10 * Math.max(0, film[b] - .1))) this.bang(b, .2 + 1.3 * Math.abs(this.rand()) ** 2.5);
    this.burn[i] = lit ? Math.max(.03, e * weak + (weak < 1 ? .035 : 0)) : 0;
  }
  bang(b, a) { this.popv[b] += a * this.k.pop; this.popd[b] = Math.exp(-1 / (this.fs * (.0004 + .0011 * Math.abs(this.rand())))); }

  // Renders n (up to 128) samples while the crank speed moves linearly from the last value to rpm.
  run(n, rpm) {
    const { os, fs, sr, k, F, B, TF, TB, D, P, fy, lb, ty, lt, uz, off, pop, popv, popd, nz, nl, burn, IF, IB, Pi, li, box, exA, exB, inM, inS, mech, clat, body, hz, hy, ph, jit, rz, hx, fs_, fd, ts, td, fm, tm, lb2 } = this, dt = 1 / fs, dA = this.dec[0], dB = this.dec[1];
    let { th, w, wi, rng, flow } = this, r = this.rpm; const dr = (rpm - r) / (n * os);
    // gas temperature follows the load
    this.cg += (530 + 160 * Math.sqrt(this.load) - this.cg) * (1 - Math.exp(-n / sr / .22));
    const c = this.cg, prim = k.prim / c * fs, tail = k.tail / c * fs, kq = c * 1.735e-3 / 3e-4 * 1.1 * dt, tback = Math.round(tail);
    const { slow, bk } = this; if (k.drift) for (let i = 0; i < 3; i++) slow[i] += (this.rand() * 2.2 - slow[i]) * (1 - Math.exp(-n / sr / (i ? .5 : 1.8)));      // the gas in the pipes is never equally hot
    const up = lerp(k.low, 1, smooth(8500, 14500, rpm)), sp = k.spread * up; this.odd = k.uneven * up; this.up = up; for (let i = 0; i < 10; i++) { D[i] = prim * (1 + REACH[i] * sp) * (1 + k.drift * (slow[0] + slow[1 + (i / 5 | 0)])); bk[i] = Math.round(D[i]); }
    const rt = k.rt, cj = 2 / (5 + rt), kl = pole(k.smear, fs), kr = pole(3400, fs), kn = pole(3000, fs), kn2 = pole(450, fs), kp = pole(1800, fs), steep = .877 * k.steep, refl = clamp(.93 - .55 * flow, .45, .93), gn = .16 * k.noise, back_ = k.back, vmax = 3 * os, vmin = 1 / vmax, look = Math.round(k.look * fs), look2 = Math.round(k.look * .5 * fs), khz = pole(2600 + 9000 * k.wide, fs), khz2 = pole(4200 + 14000 * k.wide, fs), gv = k.hiss * lerp(.8, k.turb, this.load);
    // intake constants
    const isr = 1 / sr, ikq = 345 * 2.1e-3 / 3e-4 * isr, il = .235 / 345 * sr, ib = Math.round(il), kim = pole(3000, sr), ath = .02 + .75 * this.thr ** 1.4, bn = box.n, bb = box.b, ba = box.a1, bc = box.a2, by = box.y1, bz = box.y2;
    const kt = pole(420, sr), kr1 = pole(5200, sr), kr2 = pole(1500, sr), rd = Math.exp(-1 / (sr * .0005)), wh = this.wheel, me = this.mesh, dv = this.drive, nzin = .35 * this.thr * (1 - this.thr) * 4, bark = 1.25, rock = .3 * k.rock * (rpm / 18500) ** 2 * (.26 + .74 * this.load);
    let uz0 = hx[6], uz1 = hx[7], by0 = hx[8], rat = this.rat, tz = this.tz, rz0 = rz[0], rz1 = rz[1], fl = 0;
    for (let s = 0; s < n; s++) {
      for (let o = 0; o < os; o++) {
        r += dr; const st = r * 60 * dt; th += st; if (th >= CYC) th -= CYC;
        const ti = th | 0, tf = th - ti;
        for (let b = 0; b < 2; b++) {
          const i0 = b * 5, bN = b * N, tb = TB[bN + ((w - tback) & M)]; let sum = 0;
          for (let i = i0; i < i0 + 5; i++) {                                    // five primaries arrive at the collector
            const q = i * N, y0 = fm[i], k0 = 1 / (1 + steep * (y0 < -.4 ? -.4 : y0 > 2.5 ? 2.5 : y0)), dy = D[i] * k0, sl = 1 - dy * k0 * steep * fs_[i]; let d = fd[i] + 1, v = (d - dy) / (sl < vmin ? vmin : sl);
            d -= v < 0 ? 0 : v > vmax ? vmax : v; fd[i] = d; const rp = w - d + N, ip = rp | 0, f = rp - ip, a = F[q + (ip & M)], g = F[q + ((ip + 1) & M)] - a, a2 = F[q + ((ip + look) & M)], g2 = F[q + ((ip + look + 1) & M)] - a2, y = a + f * g;
            fy[i] = y; fm[i] = .5 * (y + a2 + f * g2); fs_[i] = .5 * (g + g2); sum += y;
          }
          rng ^= rng << 13; rng ^= rng >>> 17; rng ^= rng << 5; const wn = rng * 4.656612873e-10; hz[b] += khz * (wn - hz[b]); hy[b] += khz2 * (hz[b] - hy[b]);
          popv[b] *= popd[b]; pop[b] += kp * (popv[b] - pop[b]);
          nz[b] += kn * (wn - nz[b]); const pj = cj * (sum + rt * tb) + pop[b] * (1 + 3.5 * nz[b]);
          for (let i = i0; i < i0 + 5; i++) { lb[i] += kl * (back_ * (pj - fy[i]) - lb[i]); lb2[i] += kl * (lb[i] - lb2[i]); B[i * N + w] = lb2[i]; }
          TF[bN + w] = pj - tb;
          const y0 = tm[b], k0 = 1 / (1 + steep * (y0 < -.4 ? -.4 : y0 > 2 ? 2 : y0)), dy = tail * k0, sl = 1 - dy * k0 * steep * ts[b]; let d = td[b] + 1, v = (d - dy) / (sl < vmin ? vmin : sl);
          d -= v < 0 ? 0 : v > vmax ? vmax : v; td[b] = d; const rp = w - d + N, ip = rp | 0, f = rp - ip, a = TF[bN + (ip & M)], g = TF[bN + ((ip + 1) & M)] - a, a2 = TF[bN + ((ip + look2) & M)], g2 = TF[bN + ((ip + look2 + 1) & M)] - a2, y = a + f * g; tm[b] = .5 * (y + a2 + f * g2); ts[b] = .5 * (g + g2);
          ty[b] = y; lt[b] += kr * (y - lt[b]); const e = -refl * lt[b]; TB[bN + w] = e;
          const u = y - e, du = u - uz[b]; uz[b] = u; fl += u < 0 ? -u : u;
          nl[b] += kn2 * (nz[b] - nl[b]);
          (b ? dB : dA).push(du * fs * 4e-5 + (nz[b] - nl[b]) * u * u * gn);      // radiated pressure: derivative of the flow, plus jet noise
        }
        for (let i = 0; i < 10; i++) {                                            // cylinders and exhaust valves
          let j = ti + off[i]; if (j >= CYC) j -= CYC;
          const pm = B[i * N + ((w - bk[i]) & M)]; let pf = pm;
          if (j < EVD) {
            if (j < st) P[i] = burn[i] > 0 ? 1 + k.blow * burn[i] : .66 + .6 * this.fill;
            const ar = k.valve * (AEX[j] + tf * (AEX[j + 1] - AEX[j])), v = VOL[j] + tf * DVOL[j], dv_ = DVOL[j] + tf * (DVOL[j + 1] - DVOL[j]), p = P[i], dl = p - 1 - 2 * pm; let q;
            if (dl >= 0) { const g = 2.6 * ar * ar * p; q = (Math.sqrt(g * g + 4 * g * dl) - g) * .5; const ch = .78 * ar * p; if (q > ch) q = ch; }
            else { const g = .7 * ar * ar; q = (g - Math.sqrt(g * g - 4 * g * dl)) * .5; }
            P[i] = p - (1.33 * p * dv_ * st + kq * q) / v; pf = pm + q * (1 + (dl > 0 ? hy[i / 5 | 0] * gv * (dl > 1 ? 1 : dl) : 0));     // blow-down hisses through the valve gap
          } else if (j >= FIRE && j < FIRE + st) { this.rng = rng; this.rpm = r; this.ignite(i); rng = this.rng; }
          F[i * N + w] = pf;
        }
        w = (w + 1) & M;
      }
      exA[s] = dA.read(); exB[s] = dB.read();

      // Intake: same valve law at the output rate (no shocks here), ten trumpets breathing from the airbox modes.
      const st = r * 60 * isr, ti = th | 0, tf = th - ti; let u0 = 0, u1 = 0, u2 = 0, u3 = 0, tq = 0;
      for (let i = 0; i < 10; i++) {
        let j = ti + off[i]; if (j >= CYC) j -= CYC; const q8 = i << 8, pm = IB[q8 + ((wi - ib) & 255)]; let pf = pm * .96;
        if (j >= IVO && j < IVO + IVD) {
          if (j < IVO + st) Pi[i] = P[i];
          const av = .64 * (AIN[j] + tf * (AIN[j + 1] - AIN[j])), g0 = 2.8 * av * av * ath * ath / (av * av + ath * ath + 1e-9), v = VOL[j] + tf * DVOL[j], p = Pi[i], dl = p - 1 - 2 * pm; let q;
          if (dl >= 0) { const g = g0 * p; q = (Math.sqrt(g * g + 4 * g * dl) - g) * .5; } else q = (g0 - Math.sqrt(g0 * g0 - 4 * g0 * dl)) * .5;
          Pi[i] = Math.max(.05, p - (1.38 * p * DVOL[j] * st + ikq * q) / v); pf = pm + q;
        }
        IF[q8 + wi] = pf;
        const rp = wi - il + 256, ip = rp | 0, a = IF[q8 + (ip & 255)], y = a + (rp - ip) * (IF[q8 + ((ip + 1) & 255)] - a);
        li[i] += kim * (y - li[i]); const e = -.86 * li[i]; IB[q8 + wi] = e;
        const u = y - e, m = i % 5; u0 += u; u1 += u * ROW[m][0]; u2 += u * ROW[m][1]; u3 += i < 5 ? u : -u;
        tq += burn[i] * TRQ[j];
      }
      wi = (wi + 1) & 255;
      rng ^= rng << 13; rng ^= rng >>> 17; rng ^= rng << 5; const wn = rng * 4.656612873e-10;
      const um = u0, us = u3, hiss = wn * nzin * (.2 + Math.abs(um)), x0 = um + hiss, x1 = u1 * .6 + us * .5 + hiss * .5, x2 = u2 * .6 + x0 * .4, d0 = x0 - hx[3], d1 = x1 - hx[4], d2 = x2 - hx[5]; let m0 = 0, m1 = 0;
      hx[3] = hx[0]; hx[4] = hx[1]; hx[5] = hx[2]; hx[0] = x0; hx[1] = x1; hx[2] = x2;
      for (let i = 0; i < bn; i++) { const odd = i & 1, y = bb[i] * (odd ? d1 : i === 2 || i === 4 ? d2 : d0) + ba[i] * by[i] + bc[i] * bz[i]; bz[i] = by[i]; by[i] = y; if (odd) m1 += y; else m0 += y; }
      let y0 = m0 + (um - uz0) * 1.6; const y1 = m1 + (us - uz1) * 1.6; uz0 = um; uz1 = us; y0 *= bark; y0 = (y0 + .42 * y0 * y0) / (1 + .55 * Math.abs(y0) + .12 * y0 * y0); by0 += .0012 * (y0 - by0);
      inM[s] = y0 - by0; inS[s] = y1;

      // Structure-borne: torque pulses, the first and second order rocking couple of a 72 degree V10, gears and valve train.
      tz += kt * (tq - tz); const q1 = th * (4096 / 3600); body[s] = tz + rock * (SINE[q1 & 4095] + .4 * SINE[q1 * 2 + 700 & 4095]);
      rat = rat * rd; { const x = th % 360; if (x < st) rat += .55 + .45 * wn; }  // forty valves: one closing event every 36 degrees
      rz0 += kr1 * (wn * rat - rz0); rz1 += kr2 * (rz0 - rz1);
      let g = 0; const fc = r / 60;
      for (let i = 0; i < 6; i++) {
        const f = i === 0 ? fc * me : i === 1 ? fc * me * 2 : i === 2 ? wh * 58 : i === 3 ? wh * 116 : i === 4 ? fc * 24 : wh * 17;
        jit[i] += .002 * (wn * 60 - jit[i]); let p = ph[i] + (f + jit[i]) * isr; p -= Math.floor(p); ph[i] = p;
        const x = p * 4096, ix = x | 0, sn = SINE[ix] + (x - ix) * (SINE[ix + 1] - SINE[ix]);
        g += sn * (i === 0 ? .5 : i === 1 ? .16 : i === 2 ? .55 : i === 3 ? .2 : i === 4 ? .14 : .22) * (1 + .25 * jit[i] * .05);
      }
      mech[s] = g * dv * .25 * k.whine; clat[s] = (rz0 - rz1) * k.rattle;
    }
    this.th = th; this.w = w; this.wi = wi; this.rng = rng; this.rpm = rpm; hx[6] = uz0; hx[7] = uz1; hx[8] = by0; this.rat = rat; this.tz = tz; rz[0] = rz0; rz[1] = rz1;
    this.flow = flow + (fl / (2 * n * os) - flow) * (1 - Math.exp(-n / sr / .03));
  }
}
