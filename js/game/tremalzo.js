// The rally car "Tremalzo R5": an own design with the figures of the real class (cars of the second rally category since 2013): turbo four of 1,620 cm3 behind a restrictor of 32 mm, 285 hp, 420 Nm, five gears moved with a lever, four driven wheels, 1,230 kg as the rules ask for; 1,390 kg with two people and fuel. The rules allow a differential in each axle, but none between them: both axles always turn together (awd in physics.js). On tarmac it runs on 18-inch wheels. Shape of the torque curve, springs and air are estimates; the grip is a choice of the game: more than tyres of this kind would have without downforce, so that the car stops and turns in as one expects of it. The handbrake lets go of the shaft to the rear axle and locks the rear wheels: the nose turns into the hairpin, and on the throttle the car follows it. How it slides is in slide.js.
// It has neither traction control nor anti-lock brakes in reality. Here both are aids of the game, as for the single-seater.
import { Car, Pilot } from './physics.js';
const speeds = [66, 98, 131, 166, 204], Rr = .315, cut = 7500; // km/h at the limiter in each gear
export const TREMALZO = {
  m: 1390, Iz: 1750, Ip: 1550, Ir: 470, g: 9.81, a: 1.115, b: 1.362, span: 2.477, tf: .78, tr: .78, hcg: .42, Rf: .315, Rr, rho: 1.2, ClA: .9, CdA: .98, aeroF: .40, k: [135e3, 118e3], c: [6900, 6300], bump: .046, droop: .041, mu: 1.60, muT: 1.74, load0: 3400, sens: .06,
  awd: .5, aim: [.11, .15], most: .48, hand: 6400, swing: .50, slide: { swing: .75, back: [.5, 1.3, 4], hold: .7, pull: 4, push: 6 },
  ratios: speeds.map(v => cut / 9.549 * Rr / (v / 3.6)), rev: -13, idle: 1700, red: 7300, cut, Ie: .16, Iw: [1.35, 1.35], brake: 15500, bias: .64, nose: 1.83, tail: 1.98, half: .905, noseW: .76, tailW: .74,
  shift: [.055, .075], up: 7050, need: 4100, down: [6350, 4050], pick: 6200, crack: [3600, 5200, .9, .7], eb: [30, 44], free: 5300, hum: 220, lock: 2500, go: [4700, 60], bite: [1400, 1900], grab: 520, pops: [2700, .10], flame: 1.5, marks: [.21, .21], rear: true,
  plan: [1.52, .84, 57.5], // autopilot: grip in corners, share of it for the brakes, highest speed in m/s
  // Nm at the shaft: the restrictor lets only so much air through, so above 4,750 rpm the power stays and the torque falls. d, o: see makeEngine(); bar: revs at the left and right end of the display and where it flashes; lamps: shift lights from, over how many
  engine: { hp: 285, low: 0, cut, d: cut - 19250, o: 0, bar: [1000, 7600, 7000], lamps: [5900, 1100], tq: [[0, 110], [1500, 215], [2250, 320], [3000, 392], [3750, 417], [4250, 420], [4750, 416], [5250, 384], [5750, 350], [6250, 318], [6750, 288], [7250, 260], [7500, 245], [8000, 190]] }
};
export class Tremalzo extends Car { constructor(T) { super(T, { id: 'tremalzo' }, TREMALZO); } }
export { Pilot as TremalzoPilot };
