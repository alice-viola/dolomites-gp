// The rally car "Baldo Turbo 4", from the game DolomitesRally: two litres with a turbo, 300 hp at 6,200 rpm and 378 Nm from 4,000 to 5,000, six close gears that end at 217 km/h, 0 to 100 km/h in about 4.5 s, four driven wheels, 36 % of the drive in front. 1,100 kg, the weight of the real rally cars of its class around 1990; 1,290 kg with a crew of two and fuel.
// The shape of the torque, sizes and drag are those of that game; power, weight and the short gears are those of the real cars. New here, because this game has roads and no gravel: tyres for asphalt, springs and brakes, in the physics of the racing cars (physics.js). Nothing steers for the driver. It has a handbrake, which that game gave it too: while it is pulled, the coupling lets go of the rear axle, and the car slides by the rules of slide.js.
import { Car, Pilot } from './physics.js';
const cut = 7600, final = 5.04, gears = [3.05, 2.12, 1.60, 1.27, 1.03, .85], R = .325;
export const RALLY = {
  m: 1290, Iz: 1836, Ip: 1648, Ir: 490, g: 9.81, a: 1.24, b: 1.31, span: 2.55, tf: .758, tr: .758, hcg: .44, Rf: R, Rr: R, rho: 1.2, ClA: 2.08, CdA: .93, aeroF: .45, k: [175e3, 165e3], c: [7600, 7400], bump: .045, mu: 1.24, muT: 1.42, load0: 3164, sens: .07,
  front: .36, tight: [.50, 6, 10], hand: 5600, slide: { swing: .80, back: [.5, 1.2, 4], hold: .7, pull: 4, push: 6 }, eff: .82, lag: [[0, 0], [1500, 0], [2600, .245], [3600, .419], [6200, .419], [7600, .351], [9000, .351]],
  ratios: gears.map(g => g * final), rev: -3.2 * final, idle: 1100, red: 7300, cut, Ie: .16, Iw: [1.15, 1.15], brake: 11000, bias: .60, nose: 2.02, tail: 1.95, half: .90, noseW: .80, tailW: .85,
  shift: [.16, .22], up: 7150, need: 4300, down: [6100, 4600], pick: 6700, crack: [4200, 5800, .5, .6], eb: [16, 45], free: 5100, hum: 220, lock: 2600, go: [4600, 40], bite: [1500, 2000], grab: 420, pops: [4000, .17, 1.3], flame: 1.2, marks: [.215, .215], rear: true,
  plan: [1.16, .80, 62], // autopilot: grip in corners, share of it for the brakes, highest speed in m/s
  // Nm at the shaft with full boost; d, o: see makeEngine(); bar: revs at the left and right end of the display and where it flashes; lamps: shift lights from, over how many
  engine: { hp: 300, low: 0, cut, d: cut - 19250, o: 0, bar: [800, 7800, 7300], lamps: [6200, 1000], tq: [[0, 77], [1000, 112], [1500, 138], [2000, 188], [2600, 248], [3000, 301], [3600, 367], [4000, 378], [5000, 378], [6000, 349], [6200, 340], [7000, 286], [7600, 217], [7800, 197], [9000, 95]] }
};
export class Rally extends Car { constructor(T) { super(T, { id: 'baldo' }, RALLY); } }
export { Pilot as RallyPilot };
