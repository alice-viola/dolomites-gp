// The rally car "Baldo Turbo 4", from the game DolomitesRally: two litres with a turbo, 315 hp at 6,200 rpm and just under 400 Nm from 4,000 to 5,000, six gears, four driven wheels, 36 % of the drive in front. 1,100 kg, the weight of the real rally cars of its class around 1990; 1,290 kg with a crew of two and fuel.
// Engine, gears, sizes and drag are those of that game. New here, because this game has roads and no gravel: tyres for asphalt, springs and brakes, in the physics of the racing cars (physics.js). Nothing steers for the driver, and there is no handbrake.
import { Car, Pilot } from './physics.js';
const cut = 7600, final = 4.1, gears = [3.05, 2.12, 1.60, 1.27, 1.03, .85], R = .325;
export const RALLY = {
  m: 1290, Iz: 1836, Ip: 1648, Ir: 490, g: 9.81, a: 1.24, b: 1.31, span: 2.55, tf: .758, tr: .758, hcg: .44, Rf: R, Rr: R, rho: 1.2, ClA: 2.08, CdA: .93, aeroF: .45, k: [175e3, 165e3], c: [7600, 7400], bump: .045, mu: 1.24, muT: 1.42, load0: 3164, sens: .07,
  front: .36, lag: [[0, 0], [1500, 0], [2600, .245], [3600, .419], [6200, .419], [7600, .351], [9000, .351]],
  ratios: gears.map(g => g * final), rev: -3.2 * final, idle: 1100, red: 7300, cut, Ie: .16, Iw: [1.15, 1.15], brake: 11000, bias: .60, nose: 2.02, tail: 1.95, half: .90, noseW: .80, tailW: .85,
  shift: [.075, .19], up: 7150, need: 4300, down: [6100, 4600], pick: 6700, crack: [4200, 5800, .8, .6], eb: [16, 45], free: 5100, hum: 220, lock: 2600, go: [4600, 40], bite: [1500, 2000], grab: 420, pops: [4200, .15], flame: 1.2, marks: [.215, .215], rear: true,
  plan: [1.16, .80, 72], // autopilot: grip in corners, share of it for the brakes, highest speed in m/s
  // Nm at the shaft with full boost; d, o: see makeEngine(); bar: revs at the left and right end of the display and where it flashes; lamps: shift lights from, over how many
  engine: { hp: 315, low: 0, cut, d: cut - 19250, o: 0, bar: [800, 7800, 7300], lamps: [6200, 1000], tq: [[0, 81], [1000, 118], [1500, 145], [2000, 197], [2600, 260], [3000, 316], [3600, 385], [4000, 397], [5000, 397], [6000, 366], [6200, 357], [7000, 300], [7600, 228], [7800, 207], [9000, 100]] }
};
export class Rally extends Car { constructor(T) { super(T, { id: 'baldo' }, RALLY); } }
export { Pilot as RallyPilot };
