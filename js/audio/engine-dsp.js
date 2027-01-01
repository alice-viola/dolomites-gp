// Naturally aspirated racing engines (engines.js: the V10, the four of the 600, the two-stroke V4 of the 500, the four rotors of the endurance car), simulated instead of sampled. Pure DSP: no browser API, no allocation while running.
// Every cylinder is a small gas model (blow-down through a choked valve into a moving wave), every bank is its primary pipes, a collector
// and a tail pipe (digital waveguides whose wave speed depends on the pressure, so full load forms real shock fronts), plus one trumpet per cylinder under an airbox.
// Non-linear propagation: a read head follows the arrival time of each wave element (Newton step along the characteristic). Crests overtake troughs; the
// limited head speed gives the shock a finite, band-limited thickness (about 30 us), which keeps 19,000 rpm free of aliasing.
// Pressures are in bar, flows are in "wave units" (pressure of the wave they launch), angles are table steps of 0.1 degree.

import { SINE, clamp, lerp, smooth, pole, Decimator, Modes } from './dsp.js';
import { ENGINES } from './engines.js';

const CYC = 7200;                                         // steps of a cylinder's cycle, which starts when its exhaust opens: 720 degrees of the crank, or 360 in an engine that fires every turn (turns: 1)
const D10 = Math.PI / 1800, blank = n => Array.from({ length: n }, () => new Float64Array(CYC + 2)), hump = (j, a, d) => j >= a && j <= a + d ? Math.sin(Math.PI * (j - a) / d) ** 2 : 0;
// A two-stroke: the piston itself uncovers the exhaust port, and below it the crankcase draws the fresh gas through reeds that let nothing back.
const stroke = ({ crank: C, rod: Q, vc, evo, evd, ivo, ivd, casing }) => {
  const [VOL, DVOL, AEX, AIN, TRQ, VIN, DVIN] = blank(7), down = a => (C * (1 - Math.cos(a)) + Q - Math.sqrt(Q * Q - (C * Math.sin(a)) ** 2)) / (2 * C), x0 = down(evo * D10);
  for (let j = 0; j < CYC + 2; j++) { const a = (evo + j / 2) * D10, x = down(a), c = (evo + j / 2) % 3600; VOL[j] = x + vc; DVOL[j] = down(a + D10 / 4) - down(a - D10 / 4); AEX[j] = j <= 2 * evd ? 1 - (1 - clamp((x - x0) / (1 - x0))) ** 1.8 : 0; VIN[j] = casing + 1 - x; DVIN[j] = -DVOL[j]; AIN[j] = 1 - (1 - hump(j, 2 * ivo, 2 * ivd)) ** 3; TRQ[j] = c < 1000 ? Math.sin(Math.PI * Math.sqrt(c / 1000)) ** 2 : 0; }
  return { VOL, DVOL, AEX, AIN, TRQ, VIN, DVIN };
};
// A rotor: each of its three faces is a cylinder of its own, a stroke takes 270 degrees of the shaft, and every turn one face fires. The port in the housing is opened by the edge of the rotor, not by a valve: at once (snap, in tenths of a degree).
const rotor = ({ vc, evo, evd, ivo, ivd, snap }) => {
  const [VOL, DVOL, AEX, AIN, TRQ, VIN, DVIN] = blank(7), room = a => (1 - Math.cos(a / 1.5)) / 2;
  for (let j = 0; j < CYC + 2; j++) { const a = (evo + j / 2) * D10, b = (j / 2 - ivo - 400) * D10, c = (evo + j / 2) % 3600; VOL[j] = room(a) + vc; DVOL[j] = room(a + D10 / 4) - room(a - D10 / 4); AEX[j] = smooth(0, 2 * snap, j) * (1 - smooth(2 * evd - 900, 2 * evd, j)); VIN[j] = room(b) + vc; DVIN[j] = room(b + D10 / 4) - room(b - D10 / 4); AIN[j] = 1 - (1 - hump(j, 2 * ivo, 2 * ivd)) ** 3; TRQ[j] = c < 1950 ? Math.sin(Math.PI * Math.sqrt(c / 1950)) ** 2 : 0; }
  return { VOL, DVOL, AEX, AIN, TRQ, VIN, DVIN };
};
// Volume, valve areas and torque pulse of one cylinder over its cycle, made once per engine. VIN: the room that draws the fresh gas, which with valves is the cylinder itself.
const made = new Map(), tables = E => {
  let t = made.get(E); if (t) return t; if (E.kind) { made.set(E, t = E.kind === 'stroke' ? stroke(E) : rotor(E)); return t; } const f = () => new Float64Array(CYC + 2), VOL = f(), DVOL = f(), AEX = f(), AIN = f(), TRQ = f(), { crank: CRANK, rod: ROD, vc: VC, evo: EVO, evd: EVD, ivo: IVO, ivd: IVD } = E;
  for (let j = 0; j < CYC + 2; j++) {
    const a = (EVO / 10 + j / 10) * Math.PI / 180, s = Math.sin(a), q = Math.sqrt(ROD * ROD - CRANK * CRANK * s * s);
    VOL[j] = (CRANK * (1 - Math.cos(a)) + ROD - q) / (2 * CRANK) + VC;
    DVOL[j] = (s + CRANK * s * Math.cos(a) / q) / 2 * Math.PI / 1800;
    const e = j <= EVD ? Math.sin(Math.PI * j / EVD) ** 2 : 0, i = j >= IVO && j <= IVO + IVD ? Math.sin(Math.PI * (j - IVO) / IVD) ** 2 : 0;
    AEX[j] = 1 - (1 - e) ** 5; AIN[j] = 1 - (1 - i) ** 2.2;
    const c = (j + EVO) % CYC;                            // crank angle after firing, for the torque pulse
    TRQ[j] = c < 1700 ? Math.sin(Math.PI * Math.sqrt(c / 1700)) ** 2 : 0;
  }
  made.set(E, t = { VOL, DVOL, AEX, AIN, TRQ, VIN: VOL, DVIN: DVOL }); return t;
};

const N = 1024, M = N - 1;                                // waveguide buffers (samples at the oversampled rate)

export class Engine {
  constructor(sr, { spec = ENGINES.v10, os = sr > 150000 ? 1 : sr > 60000 ? 2 : 4, seed = 7 } = {}) {
    this.spec = spec; this.tab = tables(spec); const nb = this.nb = spec.banks, nc = this.nc = nb * spec.per; this.sr = sr; this.os = os; this.fs = sr * os; this.rng = seed * 7919 | 1;
    this.th = 0; this.rpm = 0; this.w = 0; this.wi = 0; this.t = 0;
    const f64 = n => new Float64Array(n);
    const turns = spec.turns ?? 2, u = this.u = 2 / turns; this.beat = 60 * turns; this.pace = 60 * u;      // table steps per tenth of a degree; seconds of a cycle times rpm; steps per second and rpm
    this.off = Int32Array.from(spec.fires, (a, i) => (CYC * 2 - a * u + spec.skew[i]) % CYC); this.off0 = this.off.slice(); this.odd = this.up = 1; this.bank = Int32Array.from({ length: nc }, (_, i) => i / spec.per | 0);
    // when a cylinder fires, the one before it in the firing order (mate) gets a new timing of its exhaust valve: with ten cylinders all its valves are closed then. With few cylinders that valve is open already (own): there every cylinder keeps its new timing in late until its own valve opens
    this.mate = Int32Array.from(spec.fires, a => spec.fires.indexOf((a + CYC - CYC / nc) % CYC)); this.own = !!spec.kind || CYC / nc > spec.evo - 100; this.late = new Int32Array(nc);
    this.k = { ...spec.k };
    // exhaust
    this.F = f64(nc * N); this.B = f64(nc * N); this.TF = f64(nb * N); this.TB = f64(nb * N); this.D = f64(nc); this.bk = new Int32Array(nc); this.slow = f64(3); this.P = f64(nc).fill(1);
    this.fy = f64(nc); this.fs_ = f64(nc); this.fm = f64(nc); this.tm = f64(2); this.lb2 = f64(nc); this.fd = f64(nc).fill(60); this.ts = f64(2); this.td = f64(2).fill(30); this.lb = f64(nc); this.ty = f64(2); this.lt = f64(2); this.uz = f64(2); this.nz = f64(2); this.nl = f64(2);
    this.burn = f64(nc); this.pop = f64(2); this.popv = f64(2); this.popd = f64(2).fill(.99); this.film = f64(2); this.flow = 0; this.cg = 540;
    this.dec = [new Decimator(os), new Decimator(os)];
    // intake
    this.IF = f64(nc * 256); this.IB = f64(nc * 256); this.Pi = f64(nc).fill(1); this.li = f64(nc); const row = (a, m) => Float64Array.from(a, k => Math.cos(m * Math.PI * (k + .5) / spec.seats)); this.row1 = row(spec.seat, 1); this.row2 = row(spec.seat, 2); this.side = Float64Array.from(spec.side);
    this.box = new Modes(sr, spec.box);      // even modes hear all trumpets (2 and 4 also their place along the box), odd ones the difference between the halves
    // controls
    this.thr = 0; this.fill = 0; this.cut = 0; this.cutAll = 0; this.load = 0; this.over = 0; this.drive = 0; this.wheel = 0; this.mesh = 21; this.dither = 0; this.missed = f64(2); this.foot = 0; this.soft = false; this.stale = f64(nc); this.dry = 0; this.well = 1; this.sick = false; this.turnAt = .8;
    // mechanical
    this.ph = f64(6); this.jit = f64(6); this.rat = 0; this.rz = f64(4); this.hx = f64(9); this.hz = f64(2); this.hy = f64(2); this.tz = 0;
    this.exA = new Float32Array(128); this.exB = new Float32Array(128); this.inM = new Float32Array(128); this.inS = new Float32Array(128); this.mech = new Float32Array(128); this.clat = new Float32Array(128); this.body = new Float32Array(128);
  }
  rand() { let s = this.rng; s ^= s << 13; s ^= s >>> 17; s ^= s << 5; this.rng = s; return s * 4.656612873e-10; }

  // Firing: throttle, misfires and every kind of ignition cut enter the sound here. Called once per cylinder and cycle.
  ignite(i) {
    const { rpm, fill: f, missed, film, k, spec, nb } = this, b = this.bank[i], every = this.beat / this.nc / Math.max(rpm, 1000);
    if (k.scatter) { const p = this.mate[i], q = Math.round((this.rand() + this.rand()) * 12.2 * k.scatter * this.up); if (this.own) this.late[i] = q; else this.off[p] = (this.off0[p] + CYC + q) % CYC; }      // no two cycles burn alike: the exhaust valve sees its pressure a little earlier or later
    let lit = rpm > 1500, tc = false; const all = this.cutAll > .5;
    if (all) lit = false; else if (lit && this.cut > .01) { this.dither += this.cut * (1 + .02 * this.rand() * k.vary); if (this.dither >= 1) { this.dither -= 1; lit = false; tc = true; } }
    const weak = lit && this.over > .5 ? .34 + .08 * this.rand() : 1;                            // fuel cut on the over-run, now and then one still lights
    if (lit && f < .3 && Math.abs(this.rand()) < spec.miss * (1 - f / .3) * k.vary) lit = false;            // huge valve overlap: nervous, missing idle
    const ve = .6 + .4 * smooth(spec.ve[0], spec.ve[1], rpm), e = f * ve * (1 + spec.spread[i] * k.vary * this.odd) * (1 + this.rand() * k.vary * (k.flutter + .5 * Math.exp(-f * 8)));
    // unburnt charge collects in the red-hot exhaust and goes off when the next cylinder lights
    if (all || tc) missed[b] = Math.min(3, missed[b] + (tc ? 0 : .25) * (f + .1));
    else if (lit && missed[b] > .25 + 1.2 * Math.abs(this.rand())) { this.bang(b, (.35 + .42 * missed[b]) * (.75 + .35 * this.rand()) * (this.soft ? .45 : 1)); missed[b] = 0; }
    film[b] += (f - film[b]) * (1 - Math.exp(-nb * every / (f > film[b] ? .08 : .38)));               // fuel film on the ports, burns off in pops after the throttle closes
    if (this.over > .5 && Math.abs(this.rand()) < every * (spec.crackle ?? 1) * (1.2 + 10 * Math.max(0, film[b] - .1))) this.bang(b, .2 + 1.3 * Math.abs(this.rand()) ** 2.5);
    this.burn[i] = lit ? Math.max(.03, e * weak + (weak < 1 ? .035 : 0)) : tc ? e * (this.soft ? spec.hard : spec.dim) : 0;
  }
  // The same for engines that fire every turn. They clean themselves badly: at low load much of what a cylinder has burnt stays inside and spoils the next charge. It skips turns until enough fresh gas has come in and then fires all the harder,
  // the burble of a two-stroke on part throttle. With spec.chop the rotors also spoil each other's charge through their common pipe at idle: together they give up and come back, several times a second.
  turn(i) {
    const { rpm, fill: f, missed, film, k, spec, nb, stale } = this, b = this.bank[i], every = this.beat / this.nc / Math.max(rpm, 1000), all = this.cutAll > .5, off = spec.wake ? 1 - smooth(spec.wake.rpm[0], spec.wake.rpm[1], rpm) : 0, even = spec.wake ? 1 - (1 - spec.wake.even) * (1 - off) * f : 1; if (k.scatter) this.late[i] = Math.round((this.rand() + this.rand()) * 24 * k.scatter * even * this.up);      // on the pipe every stroke burns alike
    let ve = spec.pull.at(-1)[1]; for (let j = 1; j < spec.pull.length; j++) if (rpm <= spec.pull[j][0]) { const [p, q] = [spec.pull[j - 1], spec.pull[j]]; ve = lerp(p[1], q[1], clamp((rpm - p[0]) / (q[0] - p[0]))); break; }
    let lit = rpm > 700 && !all, tc = false, weak = 1; if (lit && this.cut > .01) { this.dither += this.cut * (1 + .02 * this.rand() * k.vary); if (this.dither >= 1) { this.dither -= 1; lit = false; tc = true; } }
    if (spec.chop) { const [r0, r1, on, off] = spec.chop, q = smooth(r1, r0, rpm) * smooth(.75, .4, f); this.well += ((this.sick ? 0 : 1) - this.well) * (1 - Math.exp(-every / (this.sick ? off : on))); if (this.sick ? this.well < this.turnAt : this.well > this.turnAt) { this.sick = !this.sick; this.turnAt = (this.sick ? .24 : .78) + .07 * this.rand(); } if (this.sick) { weak = 1 - .85 * q; if (Math.abs(this.rand()) < .7 * q) lit = false; } else weak = 1 + spec.chop[4] * q; }
    const s = stale[i] * (1 - clamp(spec.wash[0] + spec.wash[1] * f ** .7 * (.45 + .55 * ve), 0, .97)); if (s > spec.wash[2] + .07 * this.rand() * k.vary) lit = false; if (off && Math.abs(this.rand()) < spec.wake.miss * off * k.vary) lit = false; if (this.foot > .5 && Math.abs(this.rand()) < spec.foot.miss) lit = false; stale[i] = lit ? 1 : s;
    // the throttle of a two-stroke changes how well the cylinder is washed, not how full it is: a stroke that burns at idle burns hard
    const full = spec.kind === 'stroke' ? lerp(Math.sqrt(ve), ve, f) : (.3 + .7 * f) * ve, e = full * (1 - s) * weak * (1 + spec.spread[i] * k.vary * this.odd) * (1 + this.rand() * k.vary * (k.flutter * (1 + 3 * off) * even + .35 * Math.exp(-f * 8)));
    if (all || tc) missed[b] = Math.min(3, missed[b] + (tc ? 0 : .25) * (f + .1)); else if (lit && missed[b] > .25 + 1.2 * Math.abs(this.rand())) { this.bang(b, (.35 + .42 * missed[b]) * (.75 + .35 * this.rand()) * (this.soft ? .45 : 1) * spec.after); missed[b] = 0; }
    film[b] += (f - film[b]) * (1 - Math.exp(-nb * every / (f > film[b] ? .08 : spec.gas))); if (this.over > .5 && Math.abs(this.rand()) < every * (spec.pops[0] + spec.pops[1] * Math.max(0, film[b] - .1))) this.bang(b, spec.pops[2] + spec.pops[3] * Math.abs(this.rand()) ** 2.5);
    this.burn[i] = lit ? Math.max(.03, e) : tc ? e * (this.soft ? spec.hard : spec.dim) : 0;
  }
  bang(b, a) { b %= this.nb; this.popv[b] += a * this.k.pop; const [d0, d1] = this.spec.bang || [.0004, .0011]; this.popd[b] = Math.exp(-1 / (this.fs * (d0 + d1 * Math.abs(this.rand())))); }

  // Renders n (up to 128) samples while the crank speed moves linearly from the last value to rpm.
  run(n, rpm) {
    const { os, fs, sr, k, F, B, TF, TB, D, P, fy, lb, ty, lt, uz, off, pop, popv, popd, nz, nl, burn, IF, IB, Pi, li, box, exA, exB, inM, inS, mech, clat, body, hz, hy, ph, jit, rz, hx, fs_, fd, ts, td, fm, tm, lb2, spec, nb, nc, bank, own, off0, late, row1, row2, side, u: U, pace } = this, { VOL, DVOL, AEX, AIN, TRQ, VIN, DVIN } = this.tab, { per, bite, teeth, kind } = spec, EVD = spec.evd * U, IVO = spec.ivo * U, IVD = spec.ivd * U, FIRE = CYC - spec.evo * U, inner = !!kind && FIRE < EVD, reeds = kind === 'stroke', lull = spec.lull || .66 + .6 * this.fill, [h0, h1] = spec.hot || [530, 160], dt = 1 / fs, dA = this.dec[0], dB = this.dec[1];
    let { th, w, wi, rng, flow } = this, r = this.rpm; const dr = (rpm - r) / (n * os);
    // gas temperature follows the load
    this.cg += (h0 + h1 * Math.sqrt(this.load) - this.cg) * (1 - Math.exp(-n / sr / .22));
    const c = this.cg, prim = k.prim / c * fs, tail = k.tail / c * fs, kq = c * spec.port / spec.swept * 1.1 * dt, tback = Math.round(tail);
    const { slow, bk } = this; if (k.drift) for (let i = 0; i < 3; i++) slow[i] += (this.rand() * 2.2 - slow[i]) * (1 - Math.exp(-n / sr / (i ? .5 : 1.8)));      // the gas in the pipes is never equally hot
    const up = lerp(k.low, 1, smooth(spec.up[0], spec.up[1], rpm)), sp = k.spread * up; this.odd = k.uneven * up; this.up = up; for (let i = 0; i < nc; i++) { D[i] = prim * (1 + spec.reach[i] * sp) * (1 + k.drift * (slow[0] + slow[1 + bank[i]])); bk[i] = Math.round(D[i]); }
    const rt = k.rt, cj = 2 / (per + rt), kl = pole(k.smear, fs), kr = pole(k.end || 3400, fs), kn = pole(3000, fs), kn2 = pole(450, fs), kp = pole(spec.rise || 1800, fs), steep = .877 * k.steep, refl = clamp(.93 - .55 * flow, .45, .93) * k.echo, gn = .16 * k.noise, back_ = k.back, vmax = 3 * os, vmin = 1 / vmax, look = Math.round(k.look * fs), look2 = Math.round(k.look * .5 * fs), khz = pole(2600 + 9000 * k.wide, fs), khz2 = pole(4200 + 14000 * k.wide, fs), gv = k.hiss * lerp(.8, k.turb, this.load);
    // intake constants
    const isr = 1 / sr, ikq = 345 * spec.throat / spec.swept * isr, il = spec.runner / 345 * sr, ib = Math.round(il), kim = pole(3000, sr), ath = .02 + .75 * this.thr ** 1.4, bn = box.n, bb = box.b, ba = box.a1, bc = box.a2, by = box.y1, bz = box.y2;
    const kt = pole(420, sr), kr1 = pole(5200, sr), kr2 = pole(1500, sr), rd = Math.exp(-1 / (sr * .0005)), wh = this.wheel, me = this.mesh, dv = this.drive, nzin = .35 * this.thr * (1 - this.thr) * 4, gap = CYC / nc / (spec.taps || 2), dry = this.dry, loose = CYC * .45, [full, s1, s2] = spec.shake, rock = .3 * k.rock * (rpm / full) ** 2 * (.26 + .74 * this.load), [t2, t3, t4, t5] = teeth;
    let uz0 = hx[6], uz1 = hx[7], by0 = hx[8], rat = this.rat, tz = this.tz, rz0 = rz[0], rz1 = rz[1], fl = 0;
    for (let s = 0; s < n; s++) {
      for (let o = 0; o < os; o++) {
        r += dr; const st = r * pace * dt; th += st; if (th >= CYC) th -= CYC;
        const ti = th | 0, tf = th - ti;
        for (let b = 0; b < nb; b++) {
          const i0 = b * per, i1 = i0 + per, bN = b * N, tb = TB[bN + ((w - tback) & M)]; let sum = 0;
          for (let i = i0; i < i1; i++) {                                        // the primaries arrive at the collector
            const q = i * N, y0 = fm[i], k0 = 1 / (1 + steep * (y0 < -.4 ? -.4 : y0 > 2.5 ? 2.5 : y0)), dy = D[i] * k0, sl = 1 - dy * k0 * steep * fs_[i]; let d = fd[i] + 1, v = (d - dy) / (sl < vmin ? vmin : sl);
            d -= v < 0 ? 0 : v > vmax ? vmax : v; fd[i] = d; const rp = w - d + N, ip = rp | 0, f = rp - ip, a = F[q + (ip & M)], g = F[q + ((ip + 1) & M)] - a, a2 = F[q + ((ip + look) & M)], g2 = F[q + ((ip + look + 1) & M)] - a2, y = a + f * g;
            fy[i] = y; fm[i] = .5 * (y + a2 + f * g2); fs_[i] = .5 * (g + g2); sum += y;
          }
          rng ^= rng << 13; rng ^= rng >>> 17; rng ^= rng << 5; const wn = rng * 4.656612873e-10; hz[b] += khz * (wn - hz[b]); hy[b] += khz2 * (hz[b] - hy[b]);
          popv[b] *= popd[b]; pop[b] += kp * (popv[b] - pop[b]);
          nz[b] += kn * (wn - nz[b]); const pj = cj * (sum + rt * tb) + pop[b] * (1 + 3.5 * nz[b]);
          for (let i = i0; i < i1; i++) { lb[i] += kl * (back_ * (pj - fy[i]) - lb[i]); lb2[i] += kl * (lb[i] - lb2[i]); B[i * N + w] = lb2[i]; }
          TF[bN + w] = pj - tb;
          const y0 = tm[b], k0 = 1 / (1 + steep * (y0 < -.4 ? -.4 : y0 > 2 ? 2 : y0)), dy = tail * k0, sl = 1 - dy * k0 * steep * ts[b]; let d = td[b] + 1, v = (d - dy) / (sl < vmin ? vmin : sl);
          d -= v < 0 ? 0 : v > vmax ? vmax : v; td[b] = d; const rp = w - d + N, ip = rp | 0, f = rp - ip, a = TF[bN + (ip & M)], g = TF[bN + ((ip + 1) & M)] - a, a2 = TF[bN + ((ip + look2) & M)], g2 = TF[bN + ((ip + look2 + 1) & M)] - a2, y = a + f * g; tm[b] = .5 * (y + a2 + f * g2); ts[b] = .5 * (g + g2);
          ty[b] = y; lt[b] += kr * (y - lt[b]); const e = -refl * lt[b]; TB[bN + w] = e;
          const u = y - e, du = u - uz[b]; uz[b] = u; fl += u < 0 ? -u : u;
          nl[b] += kn2 * (nz[b] - nl[b]);
          (b ? dB : dA).push(du * fs * 4e-5 + (nz[b] - nl[b]) * u * u * gn);      // radiated pressure: derivative of the flow, plus jet noise
        }
        for (let i = 0; i < nc; i++) {                                            // cylinders and exhaust valves
          let j = ti + off[i]; if (j >= CYC) j -= CYC;
          const pm = B[i * N + ((w - bk[i]) & M)]; let pf = pm;
          if (j < EVD) {
            if (j < st) { P[i] = burn[i] > 0 ? 1 + k.blow * burn[i] : lull; if (own) off[i] = (off0[i] + CYC + late[i]) % CYC; }
            const ar = k.valve * (AEX[j] + tf * (AEX[j + 1] - AEX[j])), v = VOL[j] + tf * DVOL[j], dv_ = DVOL[j] + tf * (DVOL[j + 1] - DVOL[j]), p = P[i], dl = p - 1 - 2 * pm; let q;
            if (dl >= 0) { const g = 2.6 * ar * ar * p; q = (Math.sqrt(g * g + 4 * g * dl) - g) * .5; const ch = .78 * ar * p; if (q > ch) q = ch; }
            else { const g = .7 * ar * ar; q = (g - Math.sqrt(g * g - 4 * g * dl)) * .5; }
            P[i] = p - (1.33 * p * dv_ * st + kq * q) / v; pf = pm + q * (1 + (dl > 0 ? hy[bank[i]] * gv * (dl > 1 ? 1 : dl) : 0));     // blow-down hisses through the valve gap
          } else if (j >= FIRE && j < FIRE + st) { this.rng = rng; this.rpm = r; if (kind) this.turn(i); else this.ignite(i); rng = this.rng; }
          if (inner && j >= FIRE && j < FIRE + st) { this.rng = rng; this.rpm = r; this.turn(i); rng = this.rng; }      // a rotor lights its next face while the last one still blows out
          F[i * N + w] = pf;
        }
        w = (w + 1) & M;
      }
      exA[s] = dA.read(); if (nb > 1) exB[s] = dB.read();

      // Intake: same valve law at the output rate (no shocks here), the trumpets breathing from the airbox modes.
      const st = r * pace * isr, ti = th | 0, tf = th - ti; let u0 = 0, u1 = 0, u2 = 0, u3 = 0, tq = 0;
      for (let i = 0; i < nc; i++) {
        let j = ti + off[i]; if (j >= CYC) j -= CYC; const q8 = i << 8, pm = IB[q8 + ((wi - ib) & 255)]; let pf = pm * .96;
        if (j >= IVO && j < IVO + IVD) {
          if (j < IVO + st) Pi[i] = kind ? 1 : P[i];
          const av = .64 * (AIN[j] + tf * (AIN[j + 1] - AIN[j])), g0 = 2.8 * av * av * ath * ath / (av * av + ath * ath + 1e-9), v = VIN[j] + tf * DVIN[j], p = Pi[i], dl = p - 1 - 2 * pm; let q;
          if (dl >= 0) { const g = g0 * p; q = reeds ? 0 : (Math.sqrt(g * g + 4 * g * dl) - g) * .5; } else q = (g0 - Math.sqrt(g0 * g0 - 4 * g0 * dl)) * .5;
          Pi[i] = Math.max(.05, p - (1.38 * p * DVIN[j] * st + ikq * q) / v); pf = pm + q;
        }
        IF[q8 + wi] = pf;
        const rp = wi - il + 256, ip = rp | 0, a = IF[q8 + (ip & 255)], y = a + (rp - ip) * (IF[q8 + ((ip + 1) & 255)] - a);
        li[i] += kim * (y - li[i]); const e = -.86 * li[i]; IB[q8 + wi] = e;
        const u = y - e; u0 += u; u1 += u * row1[i]; u2 += u * row2[i]; u3 += u * side[i];
        tq += burn[i] * TRQ[j];
      }
      wi = (wi + 1) & 255;
      rng ^= rng << 13; rng ^= rng >>> 17; rng ^= rng << 5; const wn = rng * 4.656612873e-10;
      const um = u0, us = u3, hiss = wn * nzin * (.2 + Math.abs(um)), x0 = um + hiss, x1 = u1 * .6 + us * .5 + hiss * .5, x2 = u2 * .6 + x0 * .4, d0 = x0 - hx[3], d1 = x1 - hx[4], d2 = x2 - hx[5]; let m0 = 0, m1 = 0;
      hx[3] = hx[0]; hx[4] = hx[1]; hx[5] = hx[2]; hx[0] = x0; hx[1] = x1; hx[2] = x2;
      for (let i = 0; i < bn; i++) { const odd = i & 1, y = bb[i] * (odd ? d1 : i === 2 || i === 4 ? d2 : d0) + ba[i] * by[i] + bc[i] * bz[i]; bz[i] = by[i]; by[i] = y; if (odd) m1 += y; else m0 += y; }
      let y0 = m0 + (um - uz0) * 1.6; const y1 = m1 + (us - uz1) * 1.6; uz0 = um; uz1 = us; y0 *= bite; y0 = (y0 + .42 * y0 * y0) / (1 + .55 * Math.abs(y0) + .12 * y0 * y0); by0 += .0012 * (y0 - by0);
      inM[s] = y0 - by0; inS[s] = y1;

      // Structure-borne: torque pulses, the first and second order shaking of the crank drive, gears and valve train.
      tz += kt * (tq - tz); const q1 = th * (4096 / 3600); body[s] = tz + rock * (s1 * SINE[q1 & 4095] + s2 * SINE[q1 * 2 + 700 & 4095]);
      rat = rat * rd; { const x = th % gap; if (x < st) rat += .55 + .45 * wn; if (dry && th < loose && wn > 1 - dry) rat += k.plates * (.3 + .7 * ((wn - 1 + dry) / dry) ** 3); }  // four valves per cylinder: two closing events per cylinder and cycle; dry: the plates of a dry clutch knock together while it is open, most of them just after the strokes that push the crank
      rz0 += kr1 * (wn * rat - rz0); rz1 += kr2 * (rz0 - rz1);
      let g = 0; const fc = r / 60;
      for (let i = 0; i < 6; i++) {
        const f = i === 0 ? fc * me : i === 1 ? fc * me * 2 : i === 2 ? wh * t2 : i === 3 ? wh * t3 : i === 4 ? fc * t4 : wh * t5;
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
export { Engine as V10 };                                 // the old name, still used by the tuning page dev/audio.html
