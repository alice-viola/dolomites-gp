// The rally car "Marmolada 4": an own design with the figures of the fastest short-wheelbase cars of Group B in 1985 and 1986. Five cylinders in line ahead of the front axle, 2,110 cm3, 20 valves, one large turbo: 476 hp at 7,500 rpm and 480 Nm at 5,500; six gears, four driven wheels with half of the drive in front; 1,090 kg, about 1,285 kg with the crew and fuel; 2.20 m between the axles. In the game 0 to 100 km/h takes 2.9 s.
// Little happens below 4,000 rpm, and the boost needs time after every bend (lag). The short wheelbase turns quickly, the weight in the nose pushes outwards, and the tyres are those of their time: less grip than the cars of today, far more power. Estimates: shape of the torque curve, gears, springs and air. The centre differential is locked here, as in the other rally cars (awd in physics.js). Traction control and anti-lock brakes are aids of the game.
import { Car, Pilot } from './physics.js';
const speeds = [74, 106, 138, 170, 201, 232], Rr = .312, cut = 8400; // km/h at the limiter in each gear
export const MARMOLADA = {
  m: 1285, Iz: 1560, Ip: 1400, Ir: 450, g: 9.81, a: 1.020, b: 1.184, span: 2.204, tf: .758, tr: .758, hcg: .43, Rf: .312, Rr, rho: 1.2, ClA: 2.0, CdA: 1.02, aeroF: .42, k: [135e3, 116e3], c: [6700, 6000], bump: .046, droop: .041, mu: 1.34, muT: 1.46, load0: 3200, sens: .06,
  awd: .5, aim: [.11, .15], most: .48, hand: 6000, swing: .50, slide: { swing: .75, back: [.5, 1.3, 4], hold: .7, pull: 4, push: 6 }, join: 8, lag: [[0, 0], [1800, 0], [3000, .25], [4000, .46], [5500, .52], [7500, .50], [9000, .50]],
  ratios: speeds.map(v => cut / 9.549 * Rr / (v / 3.6)), rev: -14, idle: 1300, red: 8200, cut, Ie: .15, Iw: [1.25, 1.25], brake: 14000, bias: .62, nose: 2.14, tail: 2.14, half: .93, noseW: .80, tailW: .84,
  shift: [.09, .13], up: 7900, need: 4900, down: [7000, 5000], pick: 7000, crack: [3900, 5600, .9, .8], eb: [22, 46], free: 5600, hum: 210, lock: 2700, go: [5000, 55], bite: [1500, 2000], grab: 540, pops: [2900, .09], flame: 1.9, marks: [.22, .22], rear: true,
  plan: [1.26, .83, 62.5], // autopilot: grip in corners, share of it for the brakes, highest speed in m/s
  // Nm at the shaft with full boost; d, o: see makeEngine(); bar: revs at the left and right end of the display and where it flashes; lamps: shift lights from, over how many
  engine: { hp: 476, low: 0, cut, d: cut - 19250, o: 0, bar: [1000, 8600, 7950], lamps: [6700, 1200], tq: [[0, 80], [1000, 120], [1500, 145], [2000, 176], [2500, 220], [3000, 282], [3500, 352], [4000, 412], [4500, 452], [5000, 474], [5500, 480], [6000, 477], [6500, 470], [7000, 460], [7500, 446], [8000, 404], [8400, 350], [9000, 170]] }
};
export class Marmolada extends Car { constructor(T) { super(T, { id: 'marmolada' }, MARMOLADA); } }
export { Pilot as MarmoladaPilot };
