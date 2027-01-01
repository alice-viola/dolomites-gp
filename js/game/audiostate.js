// What the sound engine hears from the physics, shared by the game and by tools/audio/launch.mjs. A keeps smoothed values between frames.
import { torqueAt } from './physics.js';
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
// pressure of a turbo, 0..1: K.lag says which share of the torque is missing without it, and 72 % more torque is full pressure. Of another player's car only the throttle is known
const boost = c => { const x = torqueAt(c.rpm, c.K.lag); return clamp((c.spool ?? c.thr) * x / (1 - x) / .72, 0, 1); };
export function audioState(c, T, ac, dt, A, crowd = 0) {
  const tc = A.tc = (A.tc || 0) + (c.tcCut - (A.tc || 0)) * Math.min(1, dt * 9), n = ac.length / 4, i = Math.floor(T.wrap(c.s) / 4) % n * 4, k = T.kind[Math.floor(c.s / T.ds) % T.n], v = Math.hypot(c.vx, c.vy); A.tun = clamp((A.tun || 0) + ((k === 2 ? 1 : 0) - (A.tun || 0)) * dt * 9, 0, 1);
  return { rpm: c.rpm, throttle: c.hold ? c.load : c.reverse ? c.brk * .5 : c.thr * (1 - .22 * tc), torque: c.torque || 0, cut: c.shift > 0 ? 1 : c.limiter ? 0 : .16 * tc, motor: c.K.boost ? c.boost || (c.charge < c.K.boost.hold ? -c.regen : 0) : 0, limiter: c.limiter, shifting: c.shift > 0, gear: c.hold ? 0 : c.gear, boost: c.K.lag ? boost(c) : 0, clutch: c.clutch, speed: v, slipLong: Math.max(Math.abs(c.sx[2]), Math.abs(c.sx[3]), Math.abs(c.sx[0]) * .8, Math.abs(c.sx[1]) * .8), slipLat: Math.max(...c.sy.map(Math.abs)), tyreLoad: (c.Fz[0] + c.Fz[1] + c.Fz[2] + c.Fz[3]) / (c.two || c.K.m > 640 ? c.K.m * 9.81 : 6278), surface: c.kerb > .15 ? 'kerb' : c.surf, roughness: c.surf === 'cobble' ? .85 : .14, wallL: Math.max(.5, ac[i] + c.d), wallR: Math.max(.5, ac[i + 1] - c.d), height: ac[i + 2], tunnel: A.tun, river: ac[i + 3], crowd, trackside: null, dt };
}
