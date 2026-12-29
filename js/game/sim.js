// The simulation: one V10 single-seater of 2004/2005, as close to the real ones as public figures allow. physics.js stays as it is, because the rankings depend on it; this car has its own kind and its own times.
// What it has and the other cars do not: tyres that lose grip with load, with cold, with heat and with wear; wheels with their own mass on tyres that give; anti-roll bars, heave springs, bump stops and a plank under the floor;
// downforce from three parts (front wing, floor, rear wing) that depends on how high the car rides, so its balance moves under braking; carbon brakes that need heat and can lock a wheel; fuel that burns off.
// What it does not have: automatic countersteer, stability control, anti-lock brakes. Nothing here steers or brakes for the driver. Traction control, the control of the engine's braking and automatic gears are there because the real cars had them until the rules of 2008; "off" takes the first two away.
//
// Published: weight, wheelbase, track, tyres, clearance, power (Honda, car of 2005); 1,500 kg of downforce at 300 km/h; grip of the tyre by load and the wheel inertias (Perantoni/Limebeer, in the fastest-lap project); working heat of carbon brakes.
// Estimated, because no team has published it: springs, bars and dampers, heat of the tyres, wear, how the floor answers to its height, inertias. tools/sim_test.mjs measures the car against the published figures.
// No three.js here: runs in Node for tests.
import { exact as Math } from './exact.js'; import { Car, CAR, speeds, torqueAt } from './physics.js'; import { widened } from './line.js';
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, lerp = (a, b, t) => a + (b - a) * t, sgn = v => v < 0 ? -1 : 1;
const hash = n => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); }, nz = x => { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return hash(i) * (1 - u) + hash(i + 1) * u - .5; };
const table = (t, x) => { for (let i = 1; i < t.length; i++) if (x <= t[i][0]) { const a = t[i - 1], b = t[i]; return lerp(a[1], b[1], clamp((x - a[0]) / (b[0] - a[0]), 0, 1)); } return t[t.length - 1][1]; };

export const SIM = { ...CAR,
  m: 640, dry: 605, tank: 35, un: [17, 21], Iz: 650, Ip: 480, Ir: 85, a: 1.69, b: 1.41, span: 3.10, tf: .735, tr: .715, hcg: .28, Iw: [1.0, 1.35], Ie: .038,
  // springs at the wheel (N/m), what the anti-roll bars add, dampers (N s/m: in, out, fast in), tyre as a spring, travel in and out (m), heave spring from which travel on, height of the roll centres (m), anti-dive and anti-squat (share of the brake or drive force that goes through the links)
  spring: [190e3, 150e3], bar: [62e3, 58e3], damp: [[6200, 8200, 2600], [5600, 7600, 2400]], tyre: [235e3, 255e3], tyreC: [420, 460], stop: [.030, .040], droop: [.016, .026], heave: [.008, .014], heaveK: [150e3, 110e3], rc: [.022, .045], anti: [.045, .04],
  // height of the plank under the axles when the car stands, and where it touches the road first (metres before the centre of gravity)
  ride: [.034, .070], plank: [1.30, -1.10],
  // downforce area (m²) of front wing, floor and rear wing, and which share of each presses on the front axle; 3.5 m² together are 1,500 kg at 300 km/h
  area: [.82, 1.40, 1.28], at: [1.42, .44, -.12], ClA: 3.5, CdA: 1.24, aeroF: .43,
  // tyres: grip at no load, lost per N; slip at the peak along and across, less per N; what the width of a tyre makes of its load; still camber and toe (rad)
  gx: 1.925, gy: 1.975, per: .0875e-3, kp: .115, ap: [.127, .115], pp: .0025e-3, wide: [1.06, .90], camber: [.055, .031], toe: [-.0015, .0022],
  // brakes: torque of all four at full pedal and good heat, share at the front; locking of the differential: preload, share when it drives, when it rolls
  brake: 10000, bias: .575, diff: [50, .20, .12], eb: [12, 44], down: [17000, 10600],
  plan: [1.56, .74, 95, 2.63], half: .90 }; // autopilot: grip in corners, share of it for the brakes, highest speed (m/s), and the downforce area that it counts on, less than the real one because the tyres lose grip with load
// carbon on carbon: friction by the heat of the disc (°C), 1 = its best
const CARBON = [[60, .30], [150, .42], [250, .66], [350, .88], [450, .98], [550, 1], [800, 1], [950, .95], [1100, .84], [1300, .66]];
export const AIR = 22, ROAD = 30, BEST = [85, 105]; // °C; BEST: between these the tread grips fully
/** Share of the grip at a tread temperature. */
export const warm = t => t < BEST[0] ? Math.max(.70, 1 - .15 * ((BEST[0] - t) / 60) * ((BEST[0] - t) / 60)) : t > BEST[1] ? Math.max(.62, 1 - .16 * ((t - BEST[1]) / 50) * ((t - BEST[1]) / 50)) : 1;
const C = 1.5, TA = Math.tan(Math.PI / (2 * C)), curve = r => Math.sin(C * Math.atan(r * TA)); // grip by slip: 1 at the peak, .93 at twice, .82 at five times the slip of the peak

// kerbs rise and fall over a few metres along the road, as real ones do: the height factor of both sides for each metre
const soft = T => { const n = T.n, R = 5; return T.kerb.h.map(h => { const o = new Float32Array(n + 1); for (let i = 0; i <= n; i++) { let s = 0; for (let j = -R; j <= R; j++) s += h[T.ix(i + j)] ? 1 : 0; o[i] = s / (2 * R + 1); } return o; }); };

export class Sim extends Car {
  constructor(T, car = { id: 'sim', engine: { hp: 950 } }) { super(T, car, SIM); if (T.kerb && !T.kerb.soft) T.kerb.soft = soft(T); this.aids = { tc: 1, abs: false, auto: true, steer: false, stability: 0 }; this.fine = true; }
  // keep: back on the road after an accident, with the tyres, the brakes and the fuel as they are
  reset(s, d = 0, v = 0, keep = false) { super.reset(s, d, v); const K = this.K, g = K.g, L = K.a + K.b, front = K.m * g * K.b / L / 2, rear = K.m * g * K.a / L / 2;
    this.N0 = [front, front, rear, rear]; this.S0 = [front - K.un[0] * g, front - K.un[0] * g, rear - K.un[1] * g, rear - K.un[1] * g]; this.t0 = [front / K.tyre[0], front / K.tyre[0], rear / K.tyre[1], rear / K.tyre[1]];
    this.zu = null; this.vu = [0, 0, 0, 0]; this.g_ = [0, 0, 0, 0]; this.G = [0, 0, 0, 0]; this.fx = [0, 0, 0, 0]; this.fy = [0, 0, 0, 0]; this.Fz = [...this.N0];
    // as after a warm-up lap: tyres out of the blankets, brakes and engine hot, a short tank
    if (!keep || !this.hot) { this.hot = [82, 82, 84, 84]; this.core = [84, 84, 86, 86]; this.wear = [0, 0, 0, 0]; this.disc = [400, 400, 380, 380]; this.fuel = K.tank; } this.eT = [0, 0, 0, 0]; this.eR = [0, 0, 0, 0]; this.eB = [0, 0, 0, 0]; this.torque = 0; this.ease = 0; this.stand = false; this.feel = 0; this.rake = [K.ride[0], K.ride[1]]; this.df = [0, 0]; this.lockT = 0; }

  // ---- hands and feet: from the keys, the stick or the pedals to the wheels. None of this looks at how the tyres slide.
  input(dt, I) { this.heat(dt); const K = this.K, A = this.aids, v = Math.max(0, this.vx), L = K.a + K.b, ramp = (a, b, u, d) => a < b ? Math.min(b, a + u * dt) : Math.max(b, a - d * dt), fast = clamp((v - 12) / 50, 0, 1);
    // how far the front wheels go: with a real steering wheel always as far as they can; with keys or a stick as far as the tyres can use at this speed. In a slide the side against it goes further: at most until the wheels point where the car is really going
    const G = 1.55 * (K.g + .5 * K.rho * K.ClA * v * v / K.m), need = L * G / Math.max(v * v, 30), be = Math.atan2(this.vy, Math.max(4, v)), slide = Math.max(0, Math.abs(be) - .07), wild = clamp((Math.abs(be) - .10) / .12, 0, 1), side = w => clamp(need + lerp(.055, .026, fast) + (w * be > 0 ? slide : 0), .045, .42), range = this.range = this.wheel && I.analog ? .42 : side(I.analog ? I.steer : this.key || I.steer);
    // hands turn the front wheels by about 1.5 rad/s at most; back to the middle, where the tyres help, by 2
    const turn = t => { const r = Math.abs(t) < Math.abs(this.steer) || t * this.steer < 0 ? 2 : lerp(1.6, .8, fast) + wild; this.steer = this.steer < t ? Math.min(t, this.steer + r * dt) : Math.max(t, this.steer - r * dt); };
    const q = v / 85, foot = .275 + .48 * q * q; // how hard a good foot presses the brake: the downforce of this speed allows it, the wheels do not lock yet
    if (I.analog) { this.thr = I.throttle; this.brk = I.brake * (this.wheel ? 1 : Math.min(1, foot * 1.35)); // real pedals: all of the brake. A trigger has only a few millimetres: its end is a little beyond the point where the front wheels lock
      if (this.wheel) { this.key = this.turn = I.steer; const t = I.steer * range, k = 1 - Math.exp(-dt / .012); this.steer += clamp((t - this.steer) * k, -6 * dt, 6 * dt); }
      else { const u = 1 / lerp(lerp(.14, .34, fast), .12, wild); this.key = this.turn = ramp(this.key, I.steer, u, u); turn(this.key * side(this.key)); } } // a thumb is quicker than arms: from the middle to the end .14 s at low and .34 s at high speed
    else {
      // a foot on the pedals: it presses the throttle more slowly at low speed, and the brake less while the hands turn
      this.thr = ramp(this.thr, I.throttle, lerp(2.2, 5, fast), 12); this.brk = ramp(this.brk, I.brake * Math.min(1, foot) * (1 - .65 * Math.min(1, Math.abs(this.steer) / range)), 8, 14);
      // hands: a short tap turns the wheel a little, at high speed only very little; a held key goes to the end
      const out = I.steer && I.steer * this.key >= 0, tk = lerp(out ? lerp(.24, .40, fast) : lerp(.13, .20, fast), .12, wild), P = lerp(1.1, 1.5, fast); this.key = ramp(this.key, I.steer, 1 / tk, 1 / tk); this.turn = sgn(this.key) * Math.pow(Math.abs(this.key), P); turn(this.turn * side(this.key)); }
    // gearbox: the same rules as in the other cars
    if (I.up) this.shiftTo(this.gear + 1); if (I.down) this.shiftTo(this.gear - 1); if (A.auto && this.shift <= 0 && !this.reverse) { const wr = v / K.Rr * 9.549, sp = Math.max(this.om[2], this.om[3]) * 9.549, r = K.ratios, e = this.E.o; if (sp * r[this.gear - 1] > K.up + e && this.gear < r.length && this.thr > .1 && wr * r[this.gear - 1] > K.need) this.shiftTo(this.gear + 1); else if (this.gear > 1 && (this.brk > .1 || this.sinceUp > .7) && wr * r[this.gear - 2] < K.down[this.brk > .1 ? 0 : 1] + e) this.shiftTo(this.gear - 1); }
    if (this.vx < 1.2 && I.brake > .5 && I.throttle < .1) { this.revT += dt; if (this.revT > .35) this.reverse = true; } else if (!this.reverse) this.revT = 0; if (this.reverse && I.throttle > .1) { this.reverse = false; this.revT = 0; }
    this.stand = !this.reverse && I.throttle < .05 && Math.hypot(this.vx, this.vy) < .8; } // standing: the foot stays on the brake, so the car does not roll down the hill

  // ---- heat, wear and fuel, once per tick from what the last tick has rubbed off
  heat(dt) { const K = this.K, v = Math.abs(this.vx); for (let i = 0; i < 4; i++) { const f = i < 2 ? 0 : 1, N = this.Fz[i], rub = this.eT[i] / dt, roll = this.eR[i] / dt, t = this.hot[i], c = this.core[i], on = this.sat[i];
      // the tread: half of the rubbing heats it, the other half the road; air and road cool it, and it gives heat to the body of the tyre
      const air = (5 + .43 * v) * (f ? 1.25 : 1), road = Math.min(1, N / 1200) * (3 + .51 * v) * (f ? 1.2 : 1), between = f ? 260 : 220, cap = f ? 3300 : 2750;
      this.hot[i] = clamp(t + dt * (.5 * rub + .35 * roll - air * (t - AIR) - road * (t - ROAD) - between * (t - c)) / cap, 5, 320); this.core[i] = clamp(c + dt * (.65 * roll + between * (t - c) - (8 + .16 * v) * (c - AIR)) / (f ? 15000 : 12500), 5, 220);
      const over = Math.max(0, t - 112) / 26; this.wear[i] = Math.min(1, this.wear[i] + rub * dt * (f ? 1.7e-8 : 2.3e-8) * (1 + over * over) * (1 + .5 * Math.max(0, on - 1.4)));
      // the brake disc: air through the ducts and, when it glows, radiation
      const D = this.disc[i], k = (D + 273) / 1000; this.disc[i] = clamp(D + dt * (this.eB[i] / dt - (8 + .32 * v) * (D - AIR) - 5600 * (k * k * k * k - .0076)) / (f ? 1080 : 1180), AIR, 1500); this.temp[i] = clamp((this.disc[i] - 470) / 480, 0, 1.25);
      this.eT[i] = this.eR[i] = this.eB[i] = 0; }
    if (!this.hold) this.fuel = Math.max(0, this.fuel - dt * (.0016 + Math.max(0, this.torque) * this.rpm / 9.549 * 7.4e-8)); }

  // ---- engine, clutch and traction control. During a change of gear and on the grid it is the same as in the other cars
  engine(h) { if (this.hold || this.shift > 0) return super.engine(h); this.sinceUp += h; const K = this.K, E = this.E, r = this.reverse ? K.rev : K.ratios[this.gear - 1], wm = (this.om[2] + this.om[3]) * .5, wr = Math.abs(wm * r) * 9.549, tc = this.reverse ? 0 : this.aids.tc; let th = this.fuel > 0 ? this.reverse ? clamp(this.brk, 0, .45) : this.thr : 0;
    // traction control as those cars had it: it takes sparks away by the slip of the rear tyres, along and across. Full: keeps them below their peak, about 6 % when the car goes straight. Light: lets them slide a little. Wheels that turn more slowly than the road, after braking, are not its business
    { const v = Math.max(9, this.vx) * .108, l = Math.max(0, this.om[2] * K.Rr - this.vx) / v, m = Math.max(0, this.om[3] * K.Rr - this.vx) / v, on = Math.max(Math.hypot(l, this.sy[2] / .108 * Math.min(1, l * 8)), Math.hypot(m, this.sy[3] / .108 * Math.min(1, m * 8))), cut = !tc || th < .03 ? 0 : tc > 1 ? clamp((on - .45) * 2.2, 0, .97) : clamp((on - .70) * 2, 0, .95); this.tcCut += (cut - this.tcCut) * Math.min(1, h * 120); th *= 1 - this.tcCut; }
    // the other half of those electronics, banned together with traction control for 2008: off the throttle the engine drags the rear wheels, and it brakes less when that brings their tyres close to the peak
    { const v = Math.max(9, this.vx) * .108, l = Math.max(0, this.vx - this.om[2] * K.Rr) / v, m = Math.max(0, this.vx - this.om[3] * K.Rr) / v, on = Math.max(Math.hypot(l, this.sy[2] / .108 * Math.min(1, l * 8)), Math.hypot(m, this.sy[3] / .108 * Math.min(1, m * 8))), e = tc && th < .03 ? clamp((on - .6) * 2.5, 0, 1) : 0; this.ease += (e - this.ease) * Math.min(1, h * 120); }
    if (this.rpm > E.cut) { this.cutT = .016; this.limiter = true; } if (this.cutT > 0) { this.cutT -= h; th = 0; } else if (this.rpm < E.cut - 250) this.limiter = false;
    const closed = -(K.eb[0] + K.eb[1] * Math.pow(this.rpm / K.red, 1.4)), Te = th > .01 ? lerp(closed * .4, torqueAt(this.rpm, E.tq), Math.pow(th, .8)) : closed * (1 - this.ease); this.torque = Te;
    // the clutch holds from 6,200 rpm on; below, and for a start, it slips and the engine turns freely
    const open = this.reverse ? th : this.thr; if (this.vx < 2.5 && open > .3 && !this.reverse) this.lc = true; if (open < .1 || this.gear > 1) this.lc = false;
    if (!this.lc && wr > K.lock || wr > this.rpm - 250 && wr > K.idle) { this.lc = false; this.rpm += (wr - this.rpm) * Math.min(1, h * 160); this.clutch = 1; const t = Te * r * .475; return { T: [t, t], I: K.Ie * r * r }; }
    const want = Math.max(K.idle, lerp(K.idle, K.go[0] + E.o + K.go[1] * this.vx, Math.pow(open, .6))); this.rpm += clamp(want - this.rpm, -9000 * h, 52000 * h);
    const bite = clamp((this.rpm - K.bite[0]) / K.bite[1], 0, 1) * K.grab * (1 - this.tcCut), pull = (this.rpm > wr ? 1 : -1) * (th > .02 ? bite : Math.abs(wm) > 6 && this.rpm < wr ? Math.min(bite, 60) : 0); this.clutch = clamp(wr / Math.max(this.rpm, 1), .2, 1); const t = (this.rpm > wr ? pull : Te) * r * .475; return { T: [t, t], I: .1 }; }

  // ---- 960 steps a second: a wheel of 17 kg on a tyre of 235 N/mm needs them
  // a wall takes speed along the road; on a hill the body and the wheels lose the same share of going up or down, or the car would bounce
  sub(h) { this.half(h / 2); this.half(h / 2); const v = this.vx; this.walls(h); if (this.vx !== v) { const u = (this.vx - v) * this.climb; this.vz += u; for (let i = 0; i < 4; i++) this.vu[i] += u; } }
  half(h) { const { K, T, om, sx, sy, vu, g_, G } = this, o = T.project(this.x, this.z, this.s, this.o); this.s = o.s; this.d = o.d; const cy = Math.cos(this.yaw), si = Math.sin(this.yaw), rel = this.yaw - o.yaw, cr = Math.cos(rel), sr = Math.sin(rel), q = 1 / Math.max(.3, 1 - o.curv * o.d), v = this.vx, i0 = Math.floor(o.s / T.ds) % T.n, sett = T.sett[i0], kh = T.kerb?.soft, m = K.dry + this.fuel, ms = m - 2 * (K.un[0] + K.un[1]);
    const slopeF = o.slope * q * cr + o.cross * sr, slopeR = -o.slope * q * sr + o.cross * cr, first = !this.zu, up = this.pitch * (1 + this.pitch * this.pitch / 3), low = this.roll; this.climb = slopeF; if (first) this.zu = [0, 0, 0, 0]; const zu = this.zu; let kerb = 0, edge = 0; this.surf = sett ? 'cobble' : 'asphalt';
    // the road under each wheel. Left and right wheels have their own bumps, the rear wheels meet those of the front ones a little later
    for (let i = 0; i < 4; i++) { const a = i < 2 ? K.a : -K.b, b = (i & 1 ? 1 : -1) * (i < 2 ? K.tf : K.tr), sW = o.s + (a * cr - b * sr) * q, dW = o.d + a * sr + b * cr, c = T.at(sW, this.q[i]), j = Math.floor(T.wrap(sW) / T.ds) % T.n, onK = kh && kh[dW < 0 ? 0 : 1][j], e = Math.abs(dW) - (dW < 0 ? T.wl[i0] : T.wr[i0]); let g = c.y + c.cross * dW;
      if (onK && e > -.28) { const k = clamp((e + .28) / .7, 0, 1) * onK; g += .055 * k + .005 * k * Math.sin(sW * 6.283185307179586); kerb = Math.max(kerb, k); if (e > 0) edge |= 1 << i; } g += nz(sW * (sett ? 7.1 : 1.9) + (i & 1) * 37) * (sett ? .0085 : .0026) + nz(sW * .31 + (i & 1) * 9) * .0085;
      G[i] = v * slopeF + (first ? 0 : clamp((g - g_[i]) / h - v * slopeF, -6, 6)); g_[i] = g; if (first) { zu[i] = g - this.t0[i]; vu[i] = v * slopeF; } }
    this.kerb = kerb;

    // height of the plank over the road under both axles, and the downforce it leaves. ref: the heights at which the published downforce holds
    const hf = K.ride[0] + this.y + K.a * up - (g_[0] + g_[1]) / 2 - .30, hr = K.ride[1] + this.y - K.b * up - (g_[2] + g_[3]) / 2 - .30, f1 = clamp(hf, -.01, .10), r1 = clamp(hr, -.01, .14), slant = r1 - f1, be = Math.atan2(this.vy, Math.max(3, Math.abs(v))), press = .5 * K.rho * v * Math.abs(v) * (v > 0 ? 1 : 0), clean = 1 / (1 + 4 * be * be);
    const wing = K.area[0] * clamp(1 + 6 * (.016 - f1), .75, 1.12), stall = clamp((f1 + .006) / .014, .55, 1) * clamp((r1 + .004) / .022, .6, 1) * clamp((.13 - r1) / .03, .5, 1), floor = K.area[1] * clamp(1 + 4 * (.030 - (f1 + r1) / 2) + 4.5 * (slant - .028), .55, 1.15) * stall, tail = K.area[2], share = K.at[1] + 1.8 * (slant - .028);
    const down = press * clean * (wing + floor + tail), downF = press * clean * (wing * K.at[0] + floor * share + tail * K.at[2]); this.rake[0] = hf; this.rake[1] = hr; this.df[0] = down; this.df[1] = down > 1 ? downF / down : K.aeroF;

    const drive = this.engine(h), Td = drive.T[0] + drive.T[1]; let Fx = 0, Fy = 0, Mz = 0, FzS = 0, Up = 0, Mp = 0, Mr = 0, feel = 0; const lean = this.roll + Math.atan(slopeR), S = this.S = this.S || [0, 0, 0, 0], X = this.X = this.X || [0, 0, 0, 0];
    // springs: travel of each wheel from where it stands, then spring, damper and stops
    for (let i = 0; i < 4; i++) { const f = i < 2 ? 0 : 1, a = f ? -K.b : K.a, b = (i & 1 ? 1 : -1) * (f ? K.tr : K.tf), x = zu[i] - (this.y + a * up - b * low) + .30 + this.t0[i], u = vu[i] - (this.vz + a * this.wp - b * this.wr), D = K.damp[f]; X[i] = x; this.tr[i] = .012 + x;
      let p = Math.max(0, this.S0[i] + K.spring[f] * x); if (x > K.stop[f]) p += (x - K.stop[f]) * 7e5; if (x < -K.droop[f]) p += (x + K.droop[f]) * 5e5; S[i] = p + (u > 0 ? D[0] * Math.min(u, .09) + D[2] * Math.max(0, u - .09) : D[1] * Math.max(u, -.12) + D[2] * Math.min(0, u + .12)); }
    for (let f = 0; f < 2; f++) { const i = f * 2, r = K.bar[f] * (X[i] - X[i + 1]), both = (X[i] + X[i + 1]) / 2 - K.heave[f], p = both > 0 ? K.heaveK[f] * both * (1 + both / .012) : 0; S[i] += r + p; S[i + 1] += p - r; }

    for (let i = 0; i < 4; i++) { const f = i < 2 ? 0 : 1, a = f ? -K.b : K.a, side = i & 1 ? 1 : -1, b = side * (f ? K.tr : K.tf), R = f ? K.Rr : K.Rf, give = g_[i] - zu[i], N = give > 0 ? clamp(give * K.tyre[f] + K.tyreC[f] * (G[i] - vu[i]), 0, 30000) : 0; this.Fz[i] = N; FzS += N;
      // speed of the road under the wheel, along and across it; the slip builds up over a short way (relaxation length)
      const vf = v - this.w * b, vr = this.vy + this.w * a, de = (f ? 0 : this.steer * (1 + (b * this.steer > 0 ? .04 : -.04))) - side * K.toe[f], cd = Math.cos(de), sd = Math.sin(de), vl = vf * cd + vr * sd, vt = -vf * sd + vr * cd, w = Math.abs(vl), slide = om[i] * R - vl, len = 1 / (1 + .6 * this.sat[i]), lx = Math.max(.06, .16 * len), ly = Math.max(.09, (.20 + .02e-3 * N) * len);
      sx[i] = clamp((sx[i] + h * slide / lx) / (1 + h * w / lx), -1.5, 4); sy[i] = clamp((sy[i] + h * vt / ly) / (1 + h * w / ly), -3, 3);
      const slow = .012 * Math.max(0, 1 - w / 8), n = N * K.wide[f], kx = (sx[i] + slow * slide) / (K.kp - K.pp * n), ky = (sy[i] + slow * vt) / (K.ap[f] - K.pp * n), r = Math.hypot(kx, ky) + 1e-6, vs = Math.hypot(slide, vt);
      // tilt of the wheel against the road: standing camber and half of the roll. Leaning into the turn helps
      const tilt = -side * K.camber[f] + lean * .55, good = tilt * (ky < 0 ? 1 : -1), ty = 1 - 9 * (good - .045) * (good - .045), tx = 1 - 6 * tilt * tilt;
      const grip = warm(this.hot[i] * .8 + this.core[i] * .2) * (1 - .10 * this.wear[i] - .5 * Math.max(0, this.wear[i] - .8)) * (sett ? .84 : 1) * (edge >> i & 1 ? .93 : 1) * (1 - .0022 * Math.min(45, vs)) * curve(r) * N, fx = Math.max(1.05, K.gx - K.per * n) * tx * grip * kx / r, fy = -Math.max(1.05, K.gy - K.per * n) * ty * grip * ky / r;
      this.sat[i] = r; this.slip[i] = vs; this.fx[i] = fx; this.fy[i] = fy; this.eT[i] += (Math.abs(fx * slide) + Math.abs(fy * vt)) * h; this.eR[i] += .011 * N * w * h;
      // the force works a little behind the middle of the tyre as long as it grips: that turns the steering back, and the driver feels it
      const trail = .030 * clamp(1 - r * .85, -.12, 1), bx = fx * cd - fy * sd, by = fx * sd + fy * cd; Fx += bx; Fy += by; Mz += by * a - bx * b - fy * trail; if (!f) feel -= fy * (trail + .012);
      // what goes through the links and not through the springs (roll centre, anti-dive, anti-squat)
      const link = -by * K.rc[f] / b + (f ? bx * K.anti[1] : -bx * K.anti[0]), s = S[i]; Up += s + link; Mp += (s + link) * a; Mr -= (s + link) * b; const mu = K.un[f]; vu[i] = clamp(vu[i] + h * ((N - s - link) / mu - K.g), v * slopeF - 9, v * slopeF + 9); zu[i] = clamp(zu[i] + h * vu[i], g_[i] - .06, g_[i] + .6); }

    // brakes and wheels. The disc holds a wheel that stands; the engine turns with both rear wheels together, not with each
    const force = (this.stand ? Math.max(this.brk, .35) : this.reverse ? 0 : this.brk) * K.brake * .5, dw = om[2] - om[3], lock = clamp(dw * 110, -1, 1) * Math.min(Math.abs(dw) * 110, K.diff[0] + (Td > 0 ? K.diff[1] : K.diff[2]) * Math.abs(Td)); let t2 = 0, t3 = 0, b2 = 0, b3 = 0, o2 = 0, o3 = 0;
    for (let i = 0; i < 4; i++) { const f = i < 2 ? 0 : 1, R = f ? K.Rr : K.Rf, tb = force * (f ? 1 - K.bias : K.bias) * table(CARBON, this.disc[i]), rest = -this.fx[i] * R + (f ? Td / 2 + (i === 2 ? -lock : lock) : 0), way = om[i] ? sgn(om[i]) : sgn(rest), was = om[i]; this.eB[i] += tb * Math.abs(was) * h;
      if (!f) { const n = was + h * (rest - way * tb) / K.Iw[0]; om[i] = tb > 0 && (was ? was * n <= 0 : true) && tb >= Math.abs(rest) ? 0 : n * (1 - h * .04); } else if (i === 2) { t2 = rest - way * tb; b2 = tb; o2 = rest; } else { t3 = rest - way * tb; b3 = tb; o3 = rest; } }
    { const sum = (t2 + t3) / (K.Iw[1] + drive.I / 2), dif = (t2 - t3) / K.Iw[1], n2 = om[2] + h * (sum + dif) / 2, n3 = om[3] + h * (sum - dif) / 2, stop = (was, n, b, r) => b > 0 && (was ? was * n <= 0 : true) && b >= Math.abs(r) ? 0 : n * (1 - h * .04); om[2] = stop(om[2], n2, b2, o2); om[3] = stop(om[3], n3, b3, o3); }

    // the plank on the road: it carries, it rubs, it sparks, and the tyres miss that load
    let rub = 0; for (let j = 0; j < 2; j++) { const at = K.plank[j], t = (at + K.b) / (K.a + K.b), gap = hr + (hf - hr) * t; if (gap < 0) { const p = clamp(-gap * 1.1e6 - Math.min(0, this.vz + at * this.wp - v * slopeF) * 5200, 0, 45000); Up += p; Mp += p * at; rub += p; if (v > 14) this.bottom = Math.max(this.bottom, clamp(p / 9000, .08, 1)); } }
    const air = FzS < 300 ? 1 : 0; if (this.air > .12 && !air && this.vz - v * slopeF < -.6) this.emit('land', clamp(-(this.vz - v * slopeF) / 4, .1, 1)); this.air = air ? this.air + h : 0;

    const drag = .5 * K.rho * (K.CdA + 1.2 * be * be) * v * Math.abs(v), roll = (.011 * FzS + .28 * rub) * clamp(v, -1, 1), aside = -press * 1.3 * clamp(be, -.6, .6), ahead = Fx - roll - drag; Fy += aside; Mz -= aside * .30; this.feel += (feel - this.feel) * Math.min(1, h * 60);
    const gx = -K.g * slopeF / Math.sqrt(1 + slopeF * slopeF), gy = -K.g * slopeR / Math.sqrt(1 + slopeR * slopeR), k = Math.min(1, h * 30); this.ax += (ahead / m - this.ax) * k; this.ay += (Fy / m - this.ay) * k;
    const nx = v + h * (ahead / m + gx + this.w * this.vy), ny = this.vy + h * (Fy / m + gy - this.w * v); this.vx = nx; this.vy = ny; this.w += h * Mz / K.Iz; if (this.stand && Math.hypot(nx, ny) < .05) { this.w *= 1 - h * 20; }
    // the body on its springs. pitch > 0: nose up; roll > 0: right side down. In a right turn the tyres push to the right below the centre of gravity, so the left side goes down
    this.vz += h * ((Up - down) / ms - K.g); this.wp += h * (Mp + (Fx - roll) * K.hcg + drag * .16 - (downF * (K.a + K.b) - down * K.b) - this.wp * 260) / K.Ip; this.wr += h * (Mr - (Fy - aside) * K.hcg - this.wr * 90) / K.Ir; this.y += h * this.vz; this.pitch = clamp(this.pitch + h * this.wp, -.5, .5); this.roll = clamp(this.roll + h * this.wr, -.35, .35);
    const bed = o.y + o.cross * o.d + .22; if (this.y < bed) { this.y = bed; this.vz = Math.max(this.vz, v * slopeF); }
    const dx = (si * this.vx + cy * this.vy) * h, dz = (-cy * this.vx + si * this.vy) * h; this.x += dx; this.z += dz; this.odo += Math.hypot(dx, dz); this.yaw += this.w * h; }
}

/** Drives like a careful person: looks ahead along the line, turns against a slide, and eases the pedals when the tyres are busy. For the demo, the title screen, the ghost and the tests. */
export class SimPilot {
  constructor(car, skill = .93) { const K = car.K; this.c = car; this.k = skill; this.i = { throttle: 0, brake: 0, steer: 0, analog: true, wheel: true }; const R = car.T, inside = { n: R.n, ds: R.ds, ix: i => R.ix(i), curv: R.curv, line: R.line, f: (k, s) => Math.min(R.f(k, s) - K.half - .80, R.f(k === 'bl' ? 'wl' : 'wr', s) - K.tf - .40) }; this.D = widened(inside, 0, 8, .9); // off the walls and off the kerbs
    this.V = speeds({ K: { ...K, ClA: K.plan[3] }, T: car.T, E: car.E }, this.D); this.th = 0; this.look = .20; this.hold = 1; // seconds that it looks ahead, and how strongly it corrects the turning of the car
    // over a crest the road falls away: slow enough that a good part of the weight stays on the tyres, and braked for in time
    const T = car.T, V = this.V, n = T.n, y = i => T.y[T.ix(i)], q = .5 * K.rho * K.ClA / K.m; for (let i = T.open ? 9 : 0; i < n - (T.open ? 9 : 0); i++) { let c = 0; for (const w of [5, 9]) c = Math.max(c, (2 * y(i) - y(i - w) - y(i + w)) / (w * w)); if (c > q) { const u = Math.sqrt(.62 * K.g / (c - .8 * q)); for (let j = -5; j <= 3; j++) { const m = T.ix(i + j); V[m] = Math.min(V[m], u); } } }
    for (let r = 0; r < (T.open ? 1 : 2); r++) for (let i = n - 1; i > 0; i--) { const u = V[i]; V[i - 1] = Math.min(V[i - 1], Math.sqrt(u * u + 2 * T.ds * 1.05 * (K.g + q * u * u))); } V[n] = V[T.ix(n)]; }
  update(dt) { const c = this.c, K = c.K, T = c.T, I = this.i, v = Math.max(3, c.vx), L = K.a + K.b, f = (a, s) => { const q = T.wrap(s) / T.ds, i = Math.min(T.n - 1, Math.floor(q)), t = q - i; return a[i] + (a[i + 1] - a[i]) * t; }; c.wheel = true;
    const far = clamp(4 + v * this.look, 6, 120 * this.look), sT = c.s + far + K.a, p = T.pos(sT, f(this.D, sT), 0, {}), dx = p.x - c.x, dz = p.z - c.z, sy = Math.sin(c.yaw), cy = Math.cos(c.yaw), fw = dx * sy - dz * cy, rt = dx * cy + dz * sy, ds = Math.hypot(fw, rt), kap = 2 * rt / (ds * ds), use = clamp(kap * v * v / (1.55 * (K.g + .5 * K.rho * K.plan[3] * v * v / K.m)), -1.2, 1.2);
    // the angle for this curve, a little more because the front tyres slip more than the rear ones, and less when the car already turns faster than it should
    const steer = Math.atan(kap * L) + .030 * use + this.hold * clamp(kap * v - c.w, -1.2, 1.2) * clamp(1.6 / v, .02, .10); I.steer = clamp(steer / .42, -1, 1);
    const go = f(this.V, c.s + v * .07) * this.k, e = go - v, rear = Math.max(c.sat[2], c.sat[3]), front = Math.max(Math.min(c.sat[0], c.sat[1]), .5 * (c.sat[0] + c.sat[1])), left = Math.sqrt(Math.max(.06, 1 - Math.min(1, use * use)));
    // throttle: what the speed asks for, what the corner leaves, and less at once when the rear tyres slide
    const want = clamp(e * .5 + .28, 0, 1) * clamp(.25 + left, 0, 1), ease = rear > 1.05 && v > 5 ? clamp(1.7 - rear * .8, .05, 1) : 1; this.th = want * ease < this.th ? want * ease : Math.min(want * ease, this.th + 3.2 * dt); I.throttle = this.th;
    // brake: at most what the downforce of this speed allows (lock at .36 + .56 (v/85)²)
    const most = (.33 + .52 * (v / 85) * (v / 85)) * clamp(.30 + .72 * left, 0, 1); I.brake = clamp(-e * .22 - .10, 0, most) * (front > 1.15 || rear > 1.2 ? .55 : 1); if (I.brake > 0) I.throttle = this.th = 0;
    if (T.open && c.s > T.len - 45) { I.throttle = 0; I.brake = c.vx > .3 ? .35 : 0; } return I; } }
