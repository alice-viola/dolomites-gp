// The endurance car of 1991 with four rotors, with the figures of a real one: 700 PS at 9,000 rpm, 608 Nm at 6,500, 830 kg, five gears; 955 kg with driver and fuel. The physics is the one of the racing cars (physics.js).
import { Car, Pilot } from './physics.js';
const speeds = [112, 162, 217, 277, 345], Rr = .355, cut = 9300; // km/h at the limiter in each gear
export const LM = {
  m: 955, Iz: 1280, Ip: 1120, Ir: 330, g: 9.81, a: 1.517, b: 1.145, span: 2.662, tf: .767, tr: .752, hcg: .34, Rf: .32, Rr, rho: 1.2, ClA: 4.6, CdA: .95, aeroF: .43, k: [215e3, 262e3], c: [6900, 7700], bump: .034, mu: 1.60, muT: 1.84, load0: 3400, sens: .055,
  ratios: speeds.map(v => cut / 9.549 * Rr / (v / 3.6)), rev: -11, idle: 1900, red: 9000, cut, Ie: .11, Iw: [1.5, 2.3], brake: 20500, bias: .60, nose: 2.497, tail: 2.285, half: .997, noseW: .80, tailW: .90,
  shift: [.11, .15], up: 9080, need: 5300, down: [8300, 5000], pick: 8200, crack: [5200, 7600, .9, .5], eb: [28, 50], free: 6900, hum: 300, lock: 3000, go: [6300, 60], bite: [1700, 2600], grab: 640, pops: [5200, .11], flame: 1.5, marks: [.30, .355], rear: true,
  plan: [1.50, .80, 94], // autopilot: grip in corners, share of it for the brakes, highest speed in m/s
  // Nm at the shaft; d, o: see makeEngine(); bar: revs at the left and right end of the display and where it flashes; lamps: shift lights from, over how many
  engine: { hp: 690, low: 0, cut, d: cut - 19250, o: 0, bar: [1000, 9300, 8950], lamps: [8000, 1000], tq: [[0, 160], [1500, 290], [2500, 380], [3500, 455], [4500, 525], [5500, 580], [6500, 608], [7500, 596], [8500, 567], [9000, 546], [9300, 518], [9800, 430]] }
};
export class LeMans extends Car { constructor(T) { super(T, { id: 'adamello' }, LM); } }
export { Pilot as LeMansPilot };
