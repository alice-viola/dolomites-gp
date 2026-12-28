// The GT car: an own design with the figures of the real class (GT race cars of 2016 to 2021): flat six of 4.0 litres (102 x 81.5 mm), six gears moved by paddles, slicks 300/680-18 and 310/710-18, 1,250 kg; 1,370 kg with driver and fuel. It has traction control and anti-lock brakes, as the real ones do. Downforce: 1,000 kg at 230 km/h, the figure that a maker gives for a track car close to its GT race car; the drag is an estimate. The physics is the one of the racing cars (physics.js).
import { Car, Pilot } from './physics.js';
const speeds = [101, 138, 176, 215, 255, 297], Rr = .355, cut = 9250; // km/h at the limiter in each gear
export const GT = {
  m: 1370, Iz: 2050, Ip: 1720, Ir: 480, g: 9.81, a: 1.45, b: 1.05, span: 2.5, tf: .838, tr: .842, hcg: .41, Rf: .342, Rr, rho: 1.2, ClA: 4.0, CdA: 1.08, aeroF: .41, k: [235e3, 300e3], c: [8600, 10600], bump: .036, mu: 1.46, muT: 1.68, load0: 3600, sens: .06,
  ratios: speeds.map(v => cut / 9.549 * Rr / (v / 3.6)), rev: -11, idle: 1500, red: 9000, cut, Ie: .10, Iw: [1.9, 2.5], brake: 22500, bias: .57, nose: 2.49, tail: 2.24, half: 1.005, noseW: .82, tailW: .94,
  shift: [.06, .09], up: 9020, need: 5600, down: [8250, 5000], pick: 8100, crack: [5000, 7400, .8, .45], eb: [32, 46], free: 6600, hum: 260, lock: 2800, go: [5800, 60], bite: [1500, 2500], grab: 560, pops: [5000, .12], flame: 1.2, marks: [.29, .32], rear: true,
  plan: [1.37, .80, 84], // autopilot: grip in corners, share of it for the brakes, highest speed in m/s
  // Nm at the shaft: 530 hp at 8,500 rpm. d, o: see makeEngine(); bar: revs at the left and right end of the display and where it flashes; lamps: shift lights from, over how many
  engine: { hp: 530, low: 0, cut, d: cut - 19250, o: 0, bar: [1000, 9300, 8900], lamps: [7900, 1050], tq: [[0, 130], [1500, 245], [2500, 325], [3500, 385], [4500, 428], [5500, 462], [6250, 474], [7000, 470], [7750, 460], [8250, 452], [8500, 445], [9000, 418], [9250, 398], [9800, 320]] }
};
export class Gt extends Car { constructor(T) { super(T, { id: 'carega' }, GT); } }
export { Pilot as GtPilot };
