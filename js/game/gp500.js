// The 500 cc two-stroke Grand Prix bike of 1994, with the figures of a real one: 177 hp at the rear wheel at 12,500 rpm, 130 kg dry, 216 kg with rider and fuel.
// Below 9,000 rpm the engine is weak, above it everything comes at once. In first gear the clutch slips to keep it there, as a rider does it out of slow corners. Hardly any engine braking.
import { makeMoto } from './moto.js';
const speeds = [112, 150, 188, 228, 270, 318], Rr = .315, cut = 13300; // km/h at the limiter in each gear
export const GP500 = {
  m: 216, g: 9.81, Ip: 32, a: .685, b: .685, h: .61, hb: .545, Rf: .30, Rr, rho: 1.2, CdA: [.42, .29], k: [15.6e3, 22e3], pre: [.034, .020], c: [1430, 1760], top: [.112, .105],
  mu: 1.56, lat: 1.45, room: [1.12, 24, .4], brake: 1.3, Rmin: 3.5, ratios: speeds.map(v => cut / 9.549 * Rr / (v / 3.6)), idle: 2700, cut, Ie: .0042, Iw: .95, eta: .93, half: .33, reach: .57,
  hp: 177, past: 30, tq: [[0, 8], [3000, 22], [5000, 33], [6500, 42], [7600, 53], [8400, 68], [9100, 87], [9800, 98], [10700, 106], [11600, 109.5], [12500, 108.5], [12900, 101], [13300, 86], [13900, 46]], // Nm at the crank
  over: 250, pick: 12000, shift: [.042, .066], crack: null, up: [13000, 12850], need: 9500, down: [11600, 10700, 7600], key: [.11, .31],
  tc: { grip: [1.6, 1.08, .97], lift: [.25, .10, .025], spin: [.46, .16, .045], out: [.36, .13, .035] }, lean: [11.4, 6.8, 4.6, 2.2],
  free: 6900, hum: 32, eb: [2, 5], go: [10300, 22], lock: 4800, bite: 3200, slip: 9300, work: 9800, fast: 92,
  haze: 1, // smoke of the two-stroke
  show: { bar: [3000, 13300, 12750], lamps: [10500, 2300] } // display: revs at the left and right end of the bar and where it flashes; shift lights: from, over how many
};
export const { Moto: Gp, Pilot: GpPilot, plan: gpPlan, torque: gpTorque } = makeMoto(GP500);
