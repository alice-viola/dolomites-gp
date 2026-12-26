// Test runs for the sound, shared by render.mjs (node) and dev/audio.html (browser), so both play exactly the same thing.
import { FIELDS, pack } from '../../js/audio/mixer-dsp.js';
import { Driver, LapDemo, VMAX, BIKE, GP, ROTARY } from './driver.mjs';

const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x, ramp = (t, a, b) => clamp((t - a) / (b - a));
const base = { rpm: 4500, throttle: 0, torque: 0, cut: 0, limiter: false, shifting: false, gear: 0, clutch: 1, speed: 0, slipLong: 0, slipLat: 0, tyreLoad: 1, surface: 'asphalt', roughness: .1, wallL: 60, wallR: 60, height: 0, tunnel: 0, crowd: 0, river: 0, trackside: null };
const steady = (rpm, throttle, o = {}) => () => ({ s: { ...base, rpm, throttle, torque: throttle > .1 ? 350 * throttle : -70, gear: 6, speed: rpm / 19000 * VMAX[6], ...o } });
const STREET = { wallL: 4.5, wallR: 5.5, height: 16 };
function launch(o, kind, hold = 13500) { let d; return (t, dt) => { if (t === 0) d = new Driver({ kind }); d.ev.length = 0; if (t > .6) for (let k = 0; k < 4; k++) d.step(dt / 4, 1, 0); else d.rpm += (hold - d.rpm) * .12; const s = d.state(dt, o); if (t <= .6) { s.throttle = .45; s.cut = 0; } return { s, ev: d.ev }; }; }
function flyby(pass, v) { return (t, dt) => { const x = (t - 4) * v, dist = Math.hypot(x, pass), gear = 6; return { s: { ...base, rpm: 17200 + 260 * t, throttle: 1, torque: 340, gear, speed: v, wallL: 12, wallR: 30, height: 9, trackside: { dist, radialSpeed: v * x / dist, pan: clamp(x / 40, -1, 1) } } }; }; }

export const SCENARIOS = {
  idle: { len: 5, f: () => ({ s: { ...base } }) },
  blips: { len: 6, f: t => { const k = t % 1.7, on = t > .5 && t < 5.4 && k > .5 && k < .78, r = t > .5 ? k - .5 : -1; const up = clamp(r / .3), dn = clamp((r - .3) / .85); return { s: { ...base, throttle: on ? 1 : 0, rpm: r < 0 ? 4500 : 4500 + 13000 * (up ** .75) * (1 - dn) ** 1.6, torque: on ? 300 : -60 } }; } },
  launch: { len: 11, f: launch({}) },
  launch_tcam: { len: 11, view: 'tcam', f: launch({}) },
  launch_cockpit: { len: 11, view: 'cockpit', f: launch({}) },
  launch_street: { len: 11, f: launch(STREET) },
  rain: { len: 14, f: launch({ ...STREET, rain: 1 }) }, rain_cockpit: { len: 14, view: 'cockpit', f: launch({ rain: 1 }) },
  downshifts: { len: 4.5, f: (() => { let d; return (t, dt) => { if (t === 0) d = new Driver({ v: 88, gear: 7, rpm: 18200 }); d.ev.length = 0; for (let k = 0; k < 4; k++) d.step(dt / 4, t < .8 || d.v < 26 ? 1 : 0, t > .85 && d.v > 26 ? 1 : 0); return { s: d.state(dt), ev: d.ev }; }; })() },
  full: { len: 4, f: steady(18500, 1) }, full_tcam: { len: 4, view: 'tcam', f: steady(18500, 1) }, full_cockpit: { len: 4, view: 'cockpit', f: steady(18500, 1) },
  zero: { len: 4, f: steady(18500, 0) }, part: { len: 4, f: steady(12000, .4) }, mid: { len: 4, f: steady(12000, 1) }, low: { len: 4, f: steady(8000, 1) },
  tcexit: { len: 5, f: t => ({ s: { ...base, rpm: 9500 + 7000 * ramp(t, .4, 4.6), throttle: .2 + .8 * ramp(t, .3, 1), torque: 260, cut: .55 * ramp(t, .6, 1) * (1 - ramp(t, 3, 4.2)), slipLong: .7 * ramp(t, .6, 1) * (1 - ramp(t, 3, 4.2)), gear: 2, speed: 18 + 22 * ramp(t, .4, 4.6), ...STREET } }) },
  limiter: { len: 4, f: t => ({ s: { ...base, rpm: 17000 + 2000 * ramp(t, 0, 1), throttle: 1, torque: 330, limiter: t > 1, gear: 7, speed: 90 } }) },
  sweep: { len: 10, f: t => ({ s: { ...base, rpm: 4500 + 14600 * ramp(t, .5, 9.5), throttle: 1, torque: 340, gear: 3, speed: 60 } }) },
  sweep_tcam: { len: 10, view: 'tcam', f: t => ({ s: { ...base, rpm: 4500 + 14600 * ramp(t, .5, 9.5), throttle: 1, torque: 340, gear: 3, speed: 60 } }) },
  sweep_off: { len: 10, f: t => ({ s: { ...base, rpm: 19000 - 14000 * ramp(t, .5, 9.5), throttle: 0, torque: -70, gear: 3, speed: 60 } }) },
  flyby: { len: 9, view: 'trackside', f: flyby(6, 84) },
  lap: { len: 75, f: (() => { let l; return (t, dt) => { if (t === 0) l = new LapDemo(20); const r = l.frame(dt); return { s: r.state, ev: r.events }; }; })() },
  lap_tcam: { len: 75, view: 'tcam', f: (() => { let l; return (t, dt) => { if (t === 0) l = new LapDemo(20); const r = l.frame(dt); return { s: r.state, ev: r.events }; }; })() },
  tunnel: { len: 7, f: t => ({ s: { ...base, rpm: 13000 + 5500 * ramp(t, 0, 5), throttle: t < 5 ? 1 : 0, torque: t < 5 ? 340 : -70, gear: 4, speed: 60, wallL: 5, wallR: 5, height: 5, tunnel: ramp(t, 1, 1.3) * (1 - ramp(t, 6, 6.2)) } }) },
  events: { len: 34, f: (() => { const list = ['lightbeep', 'lightbeep', 'lightsout', 'ui', 'bestlap', 'startermotor', 'wall', 'scrape', 'bottom', 'land', 'kerbhit', 'backfire', 'pigeons', 'caralarm', 'crowdcheer', 'bell'], at = [.5, 1.5, 2.5, 3.6, 4.2, 5.6, 8, 9.2, 10.2, 11, 12, 12.8, 14, 16.5, 19, 24]; return (t, dt) => ({ s: { ...base, rpm: 0, height: 14, wallL: 15, wallR: 20, crowd: t > 18.5 && t < 23 ? .6 : 0, river: t > 31 ? 1 : 0 }, ev: list.filter((_, i) => at[i] >= t && at[i] < t + dt) }); })() },
  surfaces: { len: 16, f: t => ({ s: { ...base, rpm: 0, speed: 45, tyreLoad: 1.3, roughness: t < 2 ? .8 : .1, surface: t < 2 ? 'asphalt' : t < 5 ? 'cobble' : t < 7 ? 'kerb' : t < 9 ? 'grass' : 'asphalt', slipLat: t > 9 && t < 12 ? ramp(t, 9, 11) : 0, slipLong: t > 12.3 && t < 14.5 ? ramp(t, 12.3, 13) * 1.1 : 0 } }) },
};

// ---- the motorbike's four
const two = { ...base, rpm: 2000 }, held = (rpm, throttle, o = {}) => () => ({ s: { ...two, rpm, throttle, torque: throttle > .1 ? BIKE.torque(rpm) * throttle : -14 * rpm / 16000, gear: 6, speed: rpm / 16000 * BIKE.vmax[6], ...o } }), SPAN = [2000, 16200], up = (t, a = SPAN[0], b = SPAN[1]) => a + (b - a) * ramp(t, .5, 9.5);
const stops = (v, gear, to, o) => { let d, out; return (t, dt) => { if (t === 0) { d = new Driver({ kind: BIKE, v, gear, rpm: v / BIKE.vmax[gear] * 16000 }); out = false; } d.ev.length = 0; for (let k = 0; k < 4; k++) { out ||= d.v < to; d.step(dt / 4, t < .8 || out ? 1 : 0, t > .9 && !out ? 1 : 0); } return { s: d.state(dt, o), ev: d.ev }; }; };
Object.assign(SCENARIOS, Object.fromEntries(Object.entries({
  idle: { len: 5, f: () => ({ s: { ...two } }) },
  blips: { len: 6, f: t => { const k = t % 1.7, on = t > .5 && t < 5.4 && k > .5 && k < .74, r = t > .5 ? k - .5 : -1, a = clamp(r / .26), b = clamp((r - .26) / .8); return { s: { ...two, throttle: on ? 1 : 0, rpm: r < 0 ? 2000 : 2000 + 11500 * a ** .75 * (1 - b) ** 1.5, torque: on ? 45 : -10 } }; } },
  launch: { len: 22, f: launch({}, BIKE, 9500) }, launch_tcam: { len: 22, view: 'tcam', f: launch({}, BIKE, 9500) }, launch_cockpit: { len: 22, view: 'cockpit', f: launch({}, BIKE, 9500) }, launch_street: { len: 14, f: launch(STREET, BIKE, 9500) }, rain: { len: 14, f: launch({ ...STREET, rain: 1 }, BIKE, 9500) },
  brake: { len: 9, f: stops(70, 6, 17, STREET) }, brake_tcam: { len: 9, view: 'tcam', f: stops(70, 6, 17, STREET) },
  pull3: { len: 7, f: t => { const r = 5000 + 11000 * ramp(t, .6, 5.6) ** .92, on = t > .5 && t < 5.9; return { s: { ...two, ...STREET, rpm: r, throttle: on ? 1 : 0, torque: on ? BIKE.torque(r) : -10, gear: 3, speed: r / 16000 * BIKE.vmax[3] } }; } },
  tc: { len: 5, f: t => ({ s: { ...two, rpm: 7000 + 7500 * ramp(t, .4, 4.6), throttle: .2 + .8 * ramp(t, .3, 1), torque: 50, cut: .16 * ramp(t, .6, 1) * (1 - ramp(t, 3, 4.2)), slipLong: .5 * ramp(t, .6, 1) * (1 - ramp(t, 3, 4.2)), gear: 2, speed: 18 + 22 * ramp(t, .4, 4.6), ...STREET } }) },
  limiter: { len: 4, f: t => ({ s: { ...two, rpm: 14500 + 1500 * ramp(t, 0, 1), throttle: 1, torque: 45, limiter: t > 1, gear: 6, speed: 79 } }) },
  sweep: { len: 10, f: t => ({ s: { ...two, rpm: up(t), throttle: 1, torque: 55, gear: 3, speed: 45 } }) }, sweep_tcam: { len: 10, view: 'tcam', f: t => ({ s: { ...two, rpm: up(t), throttle: 1, torque: 55, gear: 3, speed: 45 } }) }, sweep_cockpit: { len: 10, view: 'cockpit', f: t => ({ s: { ...two, rpm: up(t), throttle: 1, torque: 55, gear: 3, speed: 45 } }) },
  sweep_off: { len: 10, f: t => ({ s: { ...two, rpm: up(t, 16000, 2200), throttle: 0, torque: -12, gear: 3, speed: 45 } }) },
  open: { len: 4, f: t => { const on = t % 1.3 > .6; return { s: { ...two, rpm: 9000 + (on ? 1500 * (t % 1.3 - .6) : 0), throttle: on ? 1 : 0, torque: on ? 55 : -8, gear: 3, speed: 32 } }; } },
  flyby: { len: 9, view: 'trackside', f: (t => t)(flyby(6, 70)) },
}).map(([k, v]) => ['four_' + k, { ...v, engine: 'four' }])));

// ---- the 500 two-stroke and the four rotors: the same programme for both, M: what the driver holds at the start, how far a blip goes, the speed of the fly-by, revs from and to
const NEW = { gp: { K: GP, hold: 10500, blip: 9500, pass: 78, lo: 2800, hi: 13400, half: 7500, tq: 100, drag: -4, stop: .95 }, rotary: { K: ROTARY, hold: 6800, blip: 6300, pass: 84, lo: 2000, hi: 9400, half: 5000, tq: 580, drag: -60, stop: .4, crack: true } };
for (const [name, M] of Object.entries(NEW)) {
  const { K, lo, hi, tq, drag } = M, b = { ...base, rpm: K.idle }, top = K.vmax.length - 1, span = (t, x, y) => x + (y - x) * ramp(t, .5, 9.5), swp = t => ({ s: { ...b, rpm: span(t, lo, hi), throttle: 1, torque: tq, gear: 3, speed: 45 } });
  const slow = (v, gear, to, o) => { let d, out; return (t, dt) => { if (t === 0) { d = new Driver({ kind: K, v, gear, rpm: v / K.vmax[gear] * K.max }); out = false; } d.ev.length = 0; for (let k = 0; k < 4; k++) { out ||= d.v < to; d.step(dt / 4, t < .8 || out ? 1 : 0, t > .9 && !out ? 1 : 0); } return { s: d.state(dt, o), ev: d.ev }; }; };
  // the cracks with a flame that the game sends while the rotors are pushed along above 5,200 rpm and at gear changes
  const crack = f => { if (!M.crack) return f; let left, seed; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647; return (t, dt) => { if (t === 0) { left = .07; seed = 5; } const q = f(t, dt), r = q.s.rpm, ev = [...q.ev || []]; if (q.ev?.some(e => e === 'upshift' && r > 7600 || e === 'downshift' && r > 5200)) ev.push(['backfire', .5 + .4 * rnd()]); if (q.s.throttle < .06 && r > 5200) { if ((left -= dt) <= 0) { ev.push(['backfire', .25 + .6 * rnd() * Math.min(1, r / 9000)]); left = .11 * (.35 + 1.5 * rnd()); } } else left = .07; return { ...q, ev }; }; };
  // twenty seconds to listen to: idle, two blips, away, up through the gears, then the brakes and down again to idle
  const run = o => { let d; return (t, dt) => { if (t === 0) d = new Driver({ kind: K }); d.ev.length = 0; const T = t - 3.2; if (T < 0) { const r = [.9, 1.75].map(a => t - a).filter(x => x >= 0 && x < .85).at(-1), a = r === undefined ? 0 : clamp(r / .24) ** .75 * (1 - clamp((r - .24) / .6)) ** 1.5; d.rpm = t > 2.6 ? d.rpm + (M.hold - d.rpm) * (1 - Math.exp(-dt / .12)) : K.idle + (M.blip - K.idle) * a; return { s: { ...b, rpm: d.rpm, throttle: t > 2.6 ? .5 : r !== undefined && r < .24 ? 1 : 0, torque: 0, gear: 0, clutch: 0, ...o }, ev: [] }; } const stop = T > 10.6; for (let k = 0; k < 4; k++) d.step(dt / 4, stop ? 0 : 1, stop && d.v > 12 ? M.stop : 0); return { s: d.state(dt, o), ev: d.ev }; }; };
  Object.assign(SCENARIOS, Object.fromEntries(Object.entries({
    idle: { len: 5, f: () => ({ s: { ...b, clutch: 0 } }) }, idle_menu: { len: 5, view: 'menu', f: () => ({ s: { ...b, clutch: 0 } }) },
    blips: { len: 6, f: t => { const k = t % 1.7, on = t > .5 && t < 5.4 && k > .5 && k < .76, r = t > .5 ? k - .5 : -1, a = clamp(r / .28), c = clamp((r - .28) / .8); return { s: { ...b, throttle: on ? 1 : 0, rpm: r < 0 ? K.idle : K.idle + (M.blip - K.idle) * a ** .75 * (1 - c) ** 1.5, torque: on ? tq * .8 : drag } }; } },
    launch: { len: 16, f: launch({}, K, M.hold) }, launch_tcam: { len: 16, view: 'tcam', f: launch({}, K, M.hold) }, launch_cockpit: { len: 16, view: 'cockpit', f: launch({}, K, M.hold) }, launch_street: { len: 12, f: launch(STREET, K, M.hold) }, rain: { len: 10, f: launch({ ...STREET, rain: 1 }, K, M.hold) },
    brake: { len: 9, f: slow(K.vmax[top] * .93, top, 17, STREET) }, brake_tcam: { len: 9, view: 'tcam', f: slow(K.vmax[top] * .93, top, 17, STREET) }, brake_cockpit: { len: 9, view: 'cockpit', f: slow(K.vmax[top] * .93, top, 17, {}) },
    sweep: { len: 10, f: swp }, sweep_tcam: { len: 10, view: 'tcam', f: swp }, sweep_cockpit: { len: 10, view: 'cockpit', f: swp }, sweep_off: { len: 10, f: t => ({ s: { ...b, rpm: span(t, hi, lo), throttle: 0, torque: drag, gear: 3, speed: 45 } }) }, sweep_part: { len: 10, f: t => ({ s: { ...b, rpm: span(t, lo, hi), throttle: .3, torque: tq * .25, gear: 3, speed: 45 } }) },
    limiter: { len: 4, f: t => ({ s: { ...b, rpm: K.max * (.9 + .1 * ramp(t, 0, 1)), throttle: 1, torque: tq, limiter: t > 1, gear: top, speed: K.vmax[top] } }) },
    tc: { len: 5, f: t => ({ s: { ...b, rpm: K.max * (.5 + .45 * ramp(t, .4, 4.6)), throttle: .2 + .8 * ramp(t, .3, 1), torque: tq * .8, cut: .16 * ramp(t, .6, 1) * (1 - ramp(t, 3, 4.2)), slipLong: .5 * ramp(t, .6, 1) * (1 - ramp(t, 3, 4.2)), gear: 2, speed: 18 + 22 * ramp(t, .4, 4.6), ...STREET } }) },
    open: { len: 4, f: t => { const on = t % 1.3 > .6; return { s: { ...b, rpm: M.half + (on ? .1 * K.max * (t % 1.3 - .6) : 0), throttle: on ? 1 : 0, torque: on ? tq : drag, gear: 3, speed: 32 } }; } },
    lift: { len: 5, f: t => ({ s: { ...b, rpm: t < 1.2 ? K.max * .95 : Math.max(K.max * .35, K.max * .95 * Math.exp(-(t - 1.2) / 3)), throttle: t < 1.2 ? 1 : 0, torque: t < 1.2 ? tq : drag, gear: 3, speed: 50 } }) },
    flyby: { len: 9, view: 'trackside', f: (f => t => { const q = f(t); q.s.rpm = K.max * (.9 + .006 * t); q.s.torque = tq; q.s.gear = top; return q; })(flyby(6, M.pass)) },
    run: { len: 20, f: run(STREET) }, run_tcam: { len: 20, view: 'tcam', f: run(STREET) }, run_cockpit: { len: 20, view: 'cockpit', f: run(STREET) },
  }).map(([k, v]) => [name + '_' + k, { ...v, f: crack(v.f), engine: name }])));
}

// Samples a scenario at a slightly irregular 60 Hz, like a real game: { sec, view, times, states (packed), events: [index of the state, name, strength, pan] }.
export function script(name, sr = 48000) {
  const { len, f, view = 'chase', engine = 'v10' } = SCENARIOS[name], times = [], packed = [], events = []; let next = 0, prev = 0, jit = 0;
  for (let i = 0; i < len * sr; i += 128) {
    const t = i / sr; if (t < next) continue; const first = next === 0, dt = first ? 1 / 60 : t - prev, { s, ev } = f(first ? 0 : t, dt);
    for (const e of ev || []) events.push(Array.isArray(e) ? [times.length, e[0], e[1], 0] : [times.length, e, 1, 0]); times.push(t); packed.push(pack({ ...s, dt }, new Float32Array(FIELDS.length))); prev = t; jit = (jit * 16807 + 11) % 2147483647; next += 1 / 60 + (jit / 2147483647 - .5) * .004;
  }
  const states = new Float32Array(packed.length * FIELDS.length); packed.forEach((p, i) => states.set(p, i * FIELDS.length)); return { name, sec: len, view, engine, times, states, events };
}
export function wav(L, R, sr = 48000) {                                                     // 24-bit stereo
  const n = L.length, b = new DataView(new ArrayBuffer(44 + n * 6)), str = (o, x) => { for (let i = 0; i < x.length; i++) b.setUint8(o + i, x.charCodeAt(i)); };
  str(0, 'RIFF'); b.setUint32(4, 36 + n * 6, true); str(8, 'WAVEfmt '); b.setUint32(16, 16, true); b.setUint16(20, 1, true); b.setUint16(22, 2, true); b.setUint32(24, sr, true); b.setUint32(28, sr * 6, true); b.setUint16(32, 6, true); b.setUint16(34, 24, true); str(36, 'data'); b.setUint32(40, n * 6, true);
  for (let i = 0, o = 44; i < n; i++) for (const c of [L, R]) { const q = Math.round(clamp(c[i], -1, 1) * 8388607); b.setUint8(o++, q & 255); b.setUint8(o++, q >> 8 & 255); b.setUint8(o++, q >> 16 & 255); } return b.buffer;
}
