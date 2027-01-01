// How a rally car slides: only for cars with `slide` in their data (the four rally cars), no other vehicle comes here.
// The model is the rally car of the big console racing games on a loose road: it turns its nose into the bend first, then all four wheels pull it to where the nose points, and it comes out of the slide because its path has caught up with the nose.
// It drives by the rules of all cars. This file counts only from the pull of the handbrake until the slide that it makes is over, see thrown(). Turning the wheel alone never brings the car here, at no speed.
// The rules of all cars take back what is too much slide by turning the nose to the old path. With a handbrake that made no sense, the car stood across the road, went straight on and stood straight again after it.
// slide: swing = how far the car slides while the handbrake is pulled, in radians on top of its aim; back = how fast the nose goes back to the path when the slide is more than the driver asks for, per second: always, more without throttle and steering, more when the driver steers against it; hold = how much of the turning of the path the nose goes along with while the driver steers into the bend on the throttle: 0 = the nose stands still until the path has come to it, 1 = it stays ahead of it; pull = how hard it is drawn to where the nose points meanwhile, push = the push of its wheels with the throttle wide open, both m/s². No three.js: runs in Node.
import { exact as Math } from './exact.js';
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, lerp = (a, b, t) => a + (b - a) * t;
/** Angle between the nose and the path, negative in a right turn; also when the car stands across the road. */
export const angle = c => Math.atan2(c.vy, Math.max(c.vx, .2 * Math.abs(c.vy), 1));
/** 0 = it rolls where it points, 1 = it slides. In between the rules of all cars fade into those of this file. */
export const sliding = be => clamp((Math.abs(be) - .10) / .12, 0, 1);
/** How much the driver drives it round the bend, 0..1: throttle, and steering to the side to which the nose points. */
const round = (c, be) => c.thr * clamp(be < 0 ? c.turn : -c.turn, 0, 1);
/** How much of this file counts, 0..1 (loose). 0 = the car drives by the rules of all cars, to the last digit. 1 from the pull of the handbrake (thrown) until the car slides no further than those rules let it, or rolls round a tight bend (then the nose points out of the bend that the driver steers into), or 1.5 s after the lever is let go (since), a time that stands still while the driver drives it round the bend. Then it fades within a quarter of a second */
export function thrown(c, dt) {
  if (c.hand > .1) { c.thrown = true; c.since = 0; } else if (c.thrown) { const be = angle(c); c.since += dt * (1 - round(c, be)); if (over(be, asked(c, Math.hypot(c.vx, c.vy))) < .04 || be * c.w > 0 && be * c.turn > 0 && c.vx < 9 || c.since > 1.5) c.thrown = false; }
  c.loose = c.thrown ? 1 : Math.max(0, c.loose - 4 * dt); if (!c.loose) c.pinned = 0; }
/** Front wheels in a slide: they roll along the path, and the steering turns them out of it as far as the tyres can use. t: the angle by the rules of all cars, u: steering -1..1 */
export function front(c, t, u) { const be = angle(c), ph = Math.atan2(c.vy + c.K.a * c.w, Math.max(c.vx, 1)); return lerp(t, ph + u * .15, sliding(be) * clamp((Math.hypot(c.vx, c.vy) - 2) / 3, 0, 1)); }
/** How far the driver asks it to slide: as the rules of all cars have it (aim), further while the handbrake is pulled; and by how much it slides more than that. */
const asked = (c, V) => { const K = c.K; return -c.turn * ((K.aim?.[0] ?? .075) + (K.aim?.[1] ?? .05) * c.thr + c.hand * K.slide.swing * Math.min(1, 21 / Math.max(V, 1))); }, over = (be, aim) => Math.abs(be) - Math.max(0, be < 0 ? -aim : aim);
/** What turns the car round its own axis, in rad/s². m: what the tyres do to it; in a slide they would turn the nose back to the path, so most of that is taken away. */
export function swing(c, m) {
  const S = c.K.slide, V = Math.hypot(c.vx, c.vy), be = angle(c), q = sliding(be), path = (c.ay * c.vx - c.ax * c.vy) / Math.max(V * V, 9); // path: how fast the direction of travel turns
  const aim = asked(c, V), side = be < 0 ? -1 : 1, more = over(be, aim);
  let w = path + (more > 0 ? 6 : lerp(2.5, 6, c.hand)) * (be - aim); // the nose follows the path, as in all cars; a slide needs about half a second to build up, with the handbrake much less
  if (more > 0) { const into = clamp(-c.turn * side, 0, 1), against = clamp(c.turn * side, 0, 1), back = S.back[0] + S.back[1] * (1 - Math.max(c.thr, into)) + S.back[2] * against; w = lerp(w, path * (1 - clamp(more / .22, 0, 1) * (1 - S.hold * round(c, be))) + back * (be - aim), q); } // the nose stays, the path comes to it; driven round the bend, the nose goes on turning and the slide gets less bit by bit
  return -.8 * q * m + clamp((w - c.w) * 9, -22, 22) * lerp(clamp((c.vx - 6) / 8, 0, 1), clamp((V - 2) / 4, 0, 1), Math.max(c.hand, q)); }
/** What bends the path of the car to where its nose points: m/s² across the path, as [forward, right] of the car. It makes no speed. Two things:
 *  - while it slides more than asked, as after the handbrake, and only while the driver steers into the bend or is on the throttle: pull, on the throttle half as much again if the tyres have that left.
 *  - with the throttle wide open, the push of the four driven wheels: it goes where the nose points, so a part of it, the sine of the slide, goes across the path: push. The tyres of this model lose some of that when they spin. It never gives more than they have left of their grip, and fades out below 50 km/h, where the car turns tightly enough. */
export function pull(c, o) { const K = c.K, S = K.slide, V = Math.hypot(c.vx, c.vy), be = angle(c), side = be < 0 ? -1 : 1, left = clamp((K.muT * (K.g + .5 * K.rho * K.ClA * V * V / K.m) - Math.hypot(c.ax, c.ay)) / 2, 0, 1);
  const a = (S.pull * clamp((over(be, asked(c, V)) + c.hand * .3) / .2, 0, 1) * (Math.max(c.thr, clamp(-c.turn * side, 0, 1)) + .5 * c.thr * left) + S.push * Math.sin(Math.min(Math.abs(be), 1)) * clamp(c.thr * 2 - 1, 0, 1) * left * clamp((V - 8) / 6, 0, 1)) * sliding(be) * clamp((V - 2) / 4, 0, 1) * side / Math.max(V, 1); o[0] = a * c.vy; o[1] = -a * c.vx; return o; }
/** The automatic gearbox in a slide. The wheels spin, so the speed of the car says little about the revs: it keeps the low gear, changes down as soon as the engine can take it, and changes up only after half a second on the rev limiter. gears: -1, 0 or 1. false = it does not slide, the rule of all cars decides */
export function revs(c, dt) {
  c.pinned = c.limiter ? c.pinned + dt : Math.max(0, c.pinned - dt * 2); c.gears = 0; if (sliding(angle(c)) < .3 || c.reverse) return false;
  const K = c.K, r = K.ratios, now = c.vx / K.Rr * 9.549, then = Math.hypot(c.vx, c.vy) * .93 / K.Rr * 9.549; // the wheels at this angle, and later at the one that it keeps
  if (c.pinned > .5 && c.gear < r.length) { c.gears = 1; c.pinned = 0; } else if (c.gear > 1 && c.sinceUp > .7 && now * r[c.gear - 2] < .87 * c.E.cut && then * r[c.gear - 2] < c.E.cut) c.gears = -1;
  return true; }
/** In first gear the revs would still die when the car gets slow. There the clutch slips, as at the start, and keeps the engine at the revs of a start (go): the driver kicks it. Only with the automatic gearbox */
export const kick = c => c.aids.auto && c.gear === 1 && c.thr > .5 && !c.reverse && sliding(angle(c)) > .3;
/** How much more wheelspin the traction control allows in a slide: the wheels have to pull the car round. */
export const spin = c => .30 * sliding(angle(c));
