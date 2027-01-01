// The two cars of the highest rally class since 2022, own designs with the figures of the real ones. Both have a tube frame, a turbo four of 1,600 cm3 behind a restrictor, five gears moved with a lever, four driven wheels with a differential in each axle and none between them, long springs, wide wings and far more downforce than the smaller car (js/game/tremalzo.js).
// Pasubio R1, as the class was from 2022 to 2024: 380 hp and 450 Nm from the engine, restrictor of 36 mm, and an electric motor of 100 kW on the drive shaft; 1,260 kg, 1,430 kg with the crew. Zugna R1, as it has been since 2025: no electric motor, a restrictor of 35 mm, 370 hp, 430 Nm, 1,180 kg, about 1,350 kg with the crew, 201 km/h at most.
// The real driver chooses before the stage when the electric motor helps. Here it helps with the throttle wide open, for as long as its charge lasts, and the brakes fill it again: how much it holds is a choice of the game. Estimates: shape of the torque curves, gears of the Pasubio, weight on each axle, springs, air. The tyres are those of the smaller car. Traction control and anti-lock brakes are aids of the game here too.
import { Car, Pilot } from './physics.js';
const Rr = .325, cut = 8500, gears = speeds => speeds.map(v => cut / 9.549 * Rr / (v / 3.6)); // speeds: km/h at the limiter in each gear
const BOTH = {
  g: 9.81, tf: .81, tr: .81, Rf: .325, Rr, rho: 1.2, bump: .046, mu: 1.60, muT: 1.74, load0: 3400, sens: .06, awd: .5, aim: [.11, .15], most: .48, swing: .50, slide: { swing: .75, back: [.5, 1.3, 4], hold: .7, pull: 4, push: 6 }, span: 2.63,
  rev: -14, idle: 1800, red: 8300, cut, Ie: .15, Iw: [1.4, 1.4], half: .94, noseW: .78, tailW: .78, shift: [.050, .070], up: 8050, need: 4700, down: [7250, 4650], pick: 7000, crack: [3900, 5600, .9, .7], eb: [30, 46], free: 5600, hum: 230, lock: 2700, go: [5000, 60], bite: [1500, 2000], grab: 560, pops: [2900, .09], flame: 1.6, marks: [.21, .21], rear: true
};
// bar: revs at the left and right end of the display and where it flashes; lamps: shift lights from, over how many; d, o: see makeEngine(). Above 6,000 rpm the restrictor holds the power
const engine = (hp, tq) => ({ hp, low: 0, cut, d: cut - 19250, o: 0, bar: [1000, 8600, 8000], lamps: [6900, 1100], tq });
export const PASUBIO = { ...BOTH,
  m: 1455, Iz: 1850, Ip: 1750, Ir: 520, a: 1.220, b: 1.410, hcg: .42, ClA: 1.9, CdA: 1.2, aeroF: .43, k: [158e3, 137e3], c: [7500, 6900], droop: .039, ratios: gears([62, 93, 126, 163, 202]), brake: 16000, bias: .61, hand: 7000, nose: 2.00, tail: 2.08,
  boost: { P: 100e3, T: 1300, hold: 400e3, back: 60e3, least: 30e3, from: 6 }, // electric motor: W, highest Nm at the wheels, J that it holds, W that the brakes give back, J before it helps again once it was empty, m/s
  plan: [1.52, .84, 57.5],
  engine: engine(380, [[0, 120], [1500, 230], [2250, 335], [3000, 412], [3750, 444], [4250, 450], [5750, 450], [6000, 447], [6500, 416], [7000, 384], [7500, 350], [8000, 314], [8500, 276], [9000, 210]])
};
export const ZUGNA = { ...BOTH,
  m: 1375, Iz: 1750, Ip: 1650, Ir: 490, a: 1.200, b: 1.430, hcg: .42, ClA: 1.9, CdA: 1.2, aeroF: .43, k: [153e3, 129e3], c: [7300, 6600], droop: .0385, ratios: gears([61, 92, 125, 161, 201]), brake: 15500, bias: .62, hand: 6700, nose: 2.09, tail: 2.04,
  plan: [1.52, .84, 57.5],
  engine: engine(370, [[0, 115], [1500, 220], [2250, 320], [3000, 395], [3750, 425], [4250, 430], [5900, 430], [6250, 420], [6500, 405], [7000, 375], [7500, 342], [8000, 306], [8500, 268], [9000, 205]])
};
export class Pasubio extends Car { constructor(T) { super(T, { id: 'pasubio' }, PASUBIO); } }
export class Zugna extends Car { constructor(T) { super(T, { id: 'zugna' }, ZUGNA); } }
export { Pilot as Rally1Pilot };
