// The engines of the game, one description each. Everything the sound code has to know about an engine stands here; engine-dsp.js, voice-dsp.js and mixer-dsp.js hold only the method.
// kind: 'stroke' (two-stroke) or 'rotor': an engine that fires every turn, see engine-dsp.js; without it a four-stroke with valves.
// Lengths in metres, areas in m2, volumes in m3, angles in tenths of a degree of the crank. Lists with one value per cylinder go bank by bank.
export const ENGINES = {
  // ---- the car: 3.0 litre 72-degree V10, 97 x 40.6 mm, compression 13.2, 950 hp, limiter near 19,250 rpm
  v10: {
    banks: 2, per: 5, fires: [0, 1440, 2880, 4320, 5760, 720, 2160, 3600, 5040, 6480],       // cylinders per exhaust, and when each one fires
    crank: 20.3, rod: 108, vc: 1 / 12.2, evo: 1020, evd: 3020, ivo: 2100, ivd: 3020,         // crank radius and rod in mm, dead volume; exhaust opens 102 deg after firing for 302 deg; intake opens 48 BTDC for 302 deg
    swept: 3e-4, port: 1.735e-3, throat: 2.1e-3, runner: .235,                               // one cylinder; exhaust pipe, throttle body, length of the intake
    spread: [.05, -.07, .03, .075, -.045, -.055, .065, -.02, .045, -.075],                   // fixed cylinder differences: strength
    skew: [6, -10, 13, -5, -8, 9, -12, 3, 10, -6],                                           // valve timing
    reach: [0, .014, -.012, .022, -.017, .008, -.019, .013, .018, -.01],                     // primary length
    seat: [0, 1, 2, 3, 4, 0, 1, 2, 3, 4], seats: 5, side: [1, 1, 1, 1, 1, -1, -1, -1, -1, -1],  // place under the airbox, left or right half
    box: [[95, 2, .5], [238, 4, .5], [472, 3.5, -.8], [860, 3.5, -.7], [985, 3.5, .9], [1720, 3, .6], [1510, 3, -1.1], [2650, 3, -.4], [2350, 3, .8], [3500, 2.5, .3], [3600, 2.5, -.6]],
    // tunables, see dev/audio.html
    k: { vary: 1, noise: .5, hiss: .6, steep: 1.1, look: 1.6e-4, smear: 3600, back: .50, echo: 1, blow: 9.6, valve: .53, prim: .40, tail: .56, rt: 2.8, spread: 3.2, uneven: 3, low: .35, scatter: 1, flutter: .08, drift: .004, turb: .07, wide: .3, pop: 1, whine: 1, rattle: 1, rock: 1 },
    miss: .3, ve: [4000, 16500], up: [8500, 14500], bite: 1.25,                              // misfires at idle, filling over the revs, where the cylinder differences grow, overload of the airbox
    shake: [18500, 1, .4], teeth: [58, 116, 24, 17], mesh: [15, 15, 17, 19, 21, 23, 24, 25], roll: 2.073,      // rocking couple: full at, first and second order; teeth at the wheel and at the crank; teeth of each gear; metres per turn of the wheel
    idle: 4500, over: 6200, low: [7000, 5200], rest: [.15, .06], torque: 330, cuts: 10, dim: 0, hard: 0, crack: 9000,           // over-run above, idle below, throttle at idle and its hunting, full torque in Nm, steps of the traction control and what is left of a cylinder that it cuts (0 = silent), the same at the limiter, an upshift cracks above
    scale: 1, form: [1480, 1.5, 1480], pres: [3000, 1.1], deep: 4.5, firm: 0, open: 0, lag: .05, blip: .8, quick: 0, slip: 0, sway: [.3, .45], thin: .45, mute: 1,                      // the voice's curves are drawn for 19,250 rpm; its two resonances (Hz, width, and where the first one has moved to near the limiter); dB below 620 Hz in the middle of the range and at the top; bark of the intake when the throttle opens; seconds until the load is heard; throttle of the blip on a down-shift; 1 = changes down without an ignition cut; how much the revs shake while the clutch slips
    tin: [[1850, 7, 1], [2900, 9, 1], [4150, 9, .9], [5700, 8, .7]], cab: [[78, 2.5, 1], [138, 3, .9], [226, 3.5, .8], [352, 4, .6]],
    level: [[0, -40], [3000, -28.5], [4500, -24.5], [7000, -18], [10000, -15.6], [13000, -13.8], [16000, -12.2], [18000, -11.2], [20000, -10.8]],
    views: {},
  },
  // ---- the motorbike: 600 cc inline four, 67.0 x 42.5 mm, compression 12.8, 119 hp at 14,250 rpm, 63 Nm, limiter 16,000 rpm. Flat crank, one cylinder every 180 degrees (1 2 4 3); 1 + 4 and 2 + 3 share a pipe
  four: {
    banks: 2, per: 2, fires: [0, 3600, 1800, 5400],
    crank: 21.25, rod: 91.5, vc: 1 / 11.8, evo: 1140, evd: 2840, ivo: 2040, ivd: 2900,
    swept: 1.498e-4, port: 9.9e-4, throat: 1.32e-3, runner: .25,
    spread: [.08, -.035, -.055, .015], skew: [7, -9, -4, 8], reach: [.006, -.014, .015, -.008],
    seat: [0, 3, 1, 2], seats: 4, side: [1, -1, 1, -1],
    box: [[310, 1.9, .48], [420, 3, .3], [1080, 3, .5], [790, 3.5, -.4], [1620, 3, -.4], [1330, 3, .4], [585, 2.6, -1], [2100, 3, -.35], [900, 3.5, .9], [3100, 2.5, .3], [2450, 2.5, .7]],
    k: { vary: 1, noise: .5, hiss: .6, steep: 1.1, look: 1.6e-4, smear: 3000, back: .25, echo: .5, blow: 8, valve: .55, prim: .46, tail: .45, rt: 2, spread: 2.2, uneven: 3.6, low: .9, scatter: .9, flutter: .09, drift: .004, turb: .08, wide: .3, pop: .8, whine: 1, rattle: 1, rock: 1 },
    miss: .1, ve: [3000, 13000], up: [6500, 12500], bite: 1.5,
    shake: [15500, .15, 1], teeth: [41, 82, 36, 17], mesh: [6.2, 6.2, 7.6, 8.5, 8.5, 10.9, 11.4], roll: 2.0,
    idle: 2000, over: 4800, low: [4200, 2700], rest: [.16, .04], torque: 60, cuts: 8, dim: .45, hard: .1, crack: 8000,
    scale: 19250 / 16000, form: [760, 1, 2000], pres: [2600, 1.1], deep: 0, firm: 7.5, open: 1, lag: .022, blip: .75, quick: 1, slip: .02, sway: [.12, .12], thin: 0, mute: .85,
    tin: [[2150, 7, 1], [3300, 9, 1], [4700, 9, .9], [6300, 8, .7]], cab: [[92, 2.5, .8], [165, 3, 1], [270, 3.5, .9], [430, 4, .6]],
    level: [[0, -40], [1500, -29], [2500, -26], [4000, -22.5], [6000, -19.5], [8000, -17.8], [9500, -16.4], [11000, -14.9], [12500, -13.9], [14000, -12.8], [16000, -11.6], [17000, -11.4]],
    // the rider sits in the open air right above the airbox: more of its howl, more wind, hardly any bodywork around the ears; the second pair of cylinders is a little weaker (far), and that leaves the growl of order 1 under the scream
    views: {
      chase: { far: .68, lag: .03, width: .16, corner: 2600, form: 5, weight: 3, inn: .5, inC: 3600, refl: .28, body: .10, car: .7 },
      tcam: { far: .56, lag: .02, width: .16, corner: 2600, form: 5.5, weight: 0, inn: .6, inC: 5200, refl: .30, body: .14, mech: .16, lf: .60, hf: .50, car: .6 },
      cockpit: { far: .56, lag: .02, width: .14, corner: 2000, form: 5.5, weight: 0, air: 1.1, top: 13500, inn: .72, inC: 4600, refl: .18, body: .15, mech: .22, lf: .85, hf: .42, wet: .55, car: .6 },
      trackside: { far: .72, lag: .02, corner: 2800, inn: .22, car: .6 },
      menu: { far: .80, lag: .03, inn: .30, inC: 1600 },
    },
  },
  // ---- the 500: two-stroke V4, 498 cc, 80 degrees, 56 x 50.6 mm, 177 hp at the wheel at 12,500 rpm, limiter 13,300. Every cylinder fires every turn, all four within 68 degrees, then nothing for the rest of the turn ("big bang": a drone at rpm / 60 with hard harmonics, no clean scream).
  // Each cylinder has its own expansion chamber; the two that fire together share a bank here, with the belly twice as wide. The narrow end of the chamber throws the wave back with its sign (echo below 0), and at 11,500 rpm it arrives just before the port closes
  gp: {
    kind: 'stroke', turns: 1, banks: 2, per: 2, fires: [0, 0, 680, 680],
    crank: 25.3, rod: 110, vc: 1 / 13.5, evo: 820, evd: 1960, ivo: 1640, ivd: 1900, casing: 2.2,      // the port opens 82 degrees after firing for 196 degrees; the crankcase draws from 164 degrees after that for 190; its volume in strokes
    swept: 1.246e-4, port: 1.2e-3, throat: 1.02e-3, runner: .14, hot: [470, 95],
    spread: [.07, -.05, -.065, .045], skew: [0, 46, -30, 24], reach: [.008, -.012, .014, -.009],
    seat: [0, 3, 1, 2], seats: 4, side: [1, -1, 1, -1],
    box: [[265, 2, .5], [390, 3, .4], [820, 3, .6], [610, 3.5, -.4], [1450, 3, -.5], [1180, 3, .5], [520, 2.6, -1], [2300, 3, -.5], [980, 3.5, .8], [3400, 2.5, .5], [2700, 2.5, .7]],
    k: { vary: 1, noise: .6, hiss: .8, steep: 1.35, look: 1.6e-4, smear: 3200, back: .82, echo: -.92, end: 1500, blow: 7.5, valve: .85, prim: .33, tail: .37, rt: 10, spread: 2.4, uneven: 2, low: 1, scatter: 1, flutter: .06, drift: .004, turb: .1, wide: .4, pop: .8, whine: .7, rattle: 1.2, plates: 18, rock: .8 },
    pull: [[1500, .24], [4000, .30], [6000, .40], [8000, .54], [8600, .62], [9400, .88], [10500, .97], [11500, 1], [12800, .97], [13400, .86]],      // what a cylinder burns over the revs: the jump is the moment the chambers begin to help
    wash: [.10, .92, .60], gas: .9, pops: [1.4, 9, .2, 2.0], after: .6,                                      // how well it cleans itself: closed, more at full throttle; the share of old gas that puts the fire out. Seconds the fuel film lasts; crackle on the over-run: always, with film, strength
    wake: { rpm: [8450, 9450], miss: .16, even: .45, air: [.45, 1.35], pres: [-6, 2.5], top: [.26, 1] }, ease: .12, calm: [3200, 5200], head: .06, lull: .95, raise: 20,      // where the chambers begin to help: share of strokes that fail below it even at full throttle; treble, presence (dB) and roll-off below and above. Seconds the microphone needs to open up again
    dry: .012, ring: [[640, 14, 1], [985, 18, -1], [1420, 20, .9], [2130, 24, -.8], [2890, 26, .8], [3950, 28, .6]],      // dry clutch; sheet metal of the chambers
    ve: [3000, 11000], up: [5000, 9000], bite: 1.6, miss: .1, taps: 1,
    shake: [13300, .8, .3], teeth: [40, 80, 34, 17], mesh: [6.4, 6.4, 7.4, 8.3, 9.1, 9.8, 10.4], roll: 2.0,
    idle: 2800, over: 5000, low: [4400, 3000], rest: [.13, .05], torque: 100, cuts: 8, dim: .4, hard: .1, crack: 8000, gap: .042, bangs: 0,
    scale: 19250 / 13300, form: [900, 1, 1900], pres: [3000, 1], deep: 3, firm: 3, open: .8, lag: .018, blip: .8, quick: 1, slip: .03, sway: [.12, .12], thin: 0, mute: 1,
    tin: [[1900, 9, 1], [2750, 11, 1], [3900, 12, .9], [5600, 12, .8]], cab: [[90, 2.5, .8], [160, 3, 1], [280, 3.5, .9], [450, 4, .6]],
    level: [[0, -40], [1500, -30], [2600, -26.5], [4000, -24.4], [6000, -21.6], [8000, -19], [8600, -18], [9400, -14.2], [10500, -13.3], [11500, -11.9], [12500, -11.3], [13300, -10.9], [14200, -10.7]],
    views: {
      chase: { far: .80, lag: .03, width: .16, corner: 3000, form: 3, weight: 3, inn: .30, inC: 3600, refl: .28, body: .10, car: .7 },
      tcam: { far: .74, lag: .02, width: .16, corner: 3000, form: 3, weight: 1, inn: .42, inC: 5200, refl: .30, body: .14, mech: .12, lf: .60, hf: .50, car: .6 },
      cockpit: { far: .74, lag: .02, width: .14, corner: 2300, form: 3, weight: 1, air: 1.1, top: 13500, inn: .52, inC: 4600, refl: .18, body: .15, mech: .16, lf: .85, hf: .42, wet: .55, car: .6 },
      trackside: { far: .84, lag: .02, corner: 3200, inn: .16, car: .6 },
      menu: { far: .86, lag: .03, inn: .20, inC: 1600, shell: .7 },
    },
  },
  // ---- the endurance car: four rotors of 654 cc with ports in the housing, 690 hp at 9,000 rpm, 608 Nm at 6,500, limiter 9,300, open pipe. One rotor fires every 90 degrees of the shaft: a pure tone at 4 x rpm / 60, 600 Hz at 9,000 rpm; what the rotors differ gives the growl of orders 1 and 2
  rotary: {
    kind: 'rotor', turns: 1, banks: 1, per: 4, fires: [0, 1800, 900, 2700],
    vc: 1 / 9, evo: 1950, evd: 3300, ivo: 100, ivd: 3300, snap: 260,                          // the port opens 75 degrees before the end of the stroke, within 26 degrees, and is hardly ever closed
    swept: 6.54e-4, port: 2.1e-3, throat: 2.4e-3, runner: .32, hot: [560, 130],
    spread: [.07, -.055, -.03, .05], skew: [10, -14, 8, -6], reach: [.012, -.018, .02, -.012],
    seat: [0, 2, 1, 3], seats: 4, side: [1, -1, 1, -1],
    box: [[180, 2, .5], [310, 3, .5], [640, 2.6, .8], [480, 3.5, -.5], [1150, 2.8, -.6], [900, 3, .6], [400, 2.6, -.8], [1900, 3, -.5], [760, 3.5, .7], [2800, 2.5, .4], [2300, 2.5, .6]],
    k: { vary: 1, noise: .7, hiss: .8, steep: .85, look: 1.6e-4, smear: 3600, back: .30, echo: .6, blow: 4.5, valve: 1, prim: .56, tail: 1.1, rt: 2.4, spread: 3, uneven: 2.4, low: 1, scatter: .3, flutter: .07, drift: .004, turb: .12, wide: .45, pop: 1.3, whine: 1, rattle: .15, rock: .6 },
    pull: [[1000, .5], [2500, .62], [4000, .80], [5500, .94], [6500, 1], [8000, .97], [9000, .92], [9500, .84]], wash: [.30, .72, .66], gas: 1.6, pops: [2.2, 13, .04, .08], after: .06, bang: [.0009, .0024],
    ease: .15, shut: .3, calm: [2600, 4200], head: .015, part: [4.2, .4, .16], lull: .92, raise: 14, chop: [2600, 4600, .105, .075, 1.6],                                                           // below the first and gone above the second: how long the rotors run together and how long they are down, in seconds
    ve: [2000, 6500], up: [3000, 6500], bite: 1.4, miss: .1, taps: 1,
    shake: [9300, .5, .25], teeth: [47, 94, 31, 19], mesh: [11.4, 11.4, 13.7, 16.6, 19.3, 21.7], roll: 2.23,
    idle: 2000, over: 3600, low: [3600, 2300], rest: [.34, .05], torque: 610, cuts: 4, dim: .2, hard: .05, crack: 4500, gap: .108, late: .2, foot: { close: .003, open: .006, load: .016, miss: .15, raise: 15, gate: .55, kick: .3, crack: .04 },      // up-shift by hand, seconds the throttle takes to close and to open, for the load to come back, share of strokes that fail meanwhile, dB more exhaust, overload left, kick of the next gear, seconds until the crack that the game sends with it is heard
    bangs: 0, boom: 1.4,
    scale: 19250 / 9300, form: [1200, 1.2, 1800], pres: [3000, 1], deep: 3, firm: 0, open: .6, lag: .035, blip: .85, quick: 1, slip: .015, sway: [.2, .2], thin: .2, mute: 1.05,
    tin: [[1500, 7, 1], [2300, 9, 1], [3300, 9, .9], [4700, 8, .7]], cab: [[62, 2.5, 1], [104, 3, 1], [171, 3, .9], [288, 3.5, .7]],
    level: [[0, -40], [1000, -29], [1800, -24.5], [2600, -22.6], [4000, -18.8], [5500, -15.4], [7000, -12.8], [8000, -11.5], [9000, -10.1], [9500, -9.8]],
    views: {
      chase: { width: .18, corner: 3000, air: .15, top: 13000, form: 2, pres: 1, weight: 4, clat: .06, inn: .26, inC: 3200, refl: .34, body: .06, shell: 0 },
      tcam: { width: .18, corner: 3000, air: .25, top: 14000, form: 2, pres: 1.5, weight: 3, clat: .08, inn: .36, inC: 4600, refl: .40, body: .12, mech: .14, lf: .45, hf: .40, shell: 0 },
      cockpit: { width: .08, corner: 750, air: .12, top: 3000, form: 1, pres: -2, weight: 7, inn: .34, inC: 1500, refl: .55, body: .42, mech: .2, clat: .25, roar: .2, lf: .30, hf: .05, wet: .25, car: 1.1, out: .12, pat: 1, gain: 1.2, shell: 0 },
      trackside: { corner: 3400, air: .3, top: 14000, pres: 1.5, weight: 2, clat: .05, inn: .12, gain: 1.7, shell: 0 },
      menu: { inn: .12, inC: 1200, shell: 0 },
    },
  },
  // ---- the GT car: 4.0 litre flat six, 102 x 81.5 mm, compression 13.3, 530 hp at 8,500 rpm, 474 Nm at 6,250, limiter 9,250. Seven-bearing crank, one cylinder every 120 degrees (1 6 2 4 3 5): each side of three fires evenly by itself every 240 degrees and sings orders 1.5, 3, 4.5, 6; both together give the howl of order 3, 450 Hz at 9,000 rpm, and what is left of 1.5 and 4.5 is the rasp in it
  flat6: {
    banks: 2, per: 3, fires: [0, 2400, 4800, 3600, 6000, 1200],
    crank: 40.75, rod: 130, vc: 1 / 12.3, evo: 1130, evd: 2880, ivo: 2060, ivd: 2900,
    swept: 6.66e-4, port: 1.72e-3, throat: 1.96e-3, runner: .31,
    spread: [.065, -.05, .02, -.06, .045, -.025], skew: [8, -9, 5, -7, 10, -5], reach: [.010, -.016, .013, -.012, .018, -.009],
    seat: [0, 1, 2, 0, 1, 2], seats: 3, side: [1, 1, 1, -1, -1, -1],
    box: [[125, 2, .5], [236, 3, .35], [455, 2.8, .8], [350, 3.5, -.5], [820, 3, -.6], [640, 3, .6], [1240, 3, .5], [1010, 3, -.7], [1720, 3, -.4], [2650, 2.5, .3], [2150, 2.5, .5]],
    k: { vary: 1, noise: .6, hiss: .7, steep: 1.05, look: 1.6e-4, smear: 3400, back: .36, echo: .8, blow: 7.5, valve: .5, prim: .62, tail: .92, rt: 2.4, spread: 2, uneven: 1.5, low: .6, scatter: .8, flutter: .08, drift: .004, turb: .09, wide: .35, pop: 1.1, whine: 1.5, rattle: .7, rock: .25 },
    miss: .24, ease: .15, ve: [2200, 7200], up: [3600, 7800], bite: 1.4,
    shake: [9250, .1, .1], teeth: [46, 92, 30, 17], mesh: [11.6, 11.6, 14.1, 16.9, 19.6, 22.6, 25.3], roll: 2.23,
    idle: 1500, over: 3200, low: [3000, 1900], rest: [.17, .05], torque: 474, cuts: 6, dim: .3, hard: .06, crack: 4500, gap: .06, bangs: .7,
    scale: 19250 / 9250, form: [980, 1.2, 1500], pres: [2900, 1], deep: 2, firm: 2, open: .8, lag: .03, blip: .85, quick: 1, slip: .015, sway: [.18, .2], thin: .1, mute: 1,
    tin: [[1600, 7, 1], [2450, 9, 1], [3500, 9, .9], [4900, 8, .7]], cab: [[66, 2.5, 1], [112, 3, 1], [184, 3, .9], [335, 3.5, .5]],
    level: [[0, -40], [900, -31], [1500, -27.5], [2600, -24.2], [4000, -19.2], [5500, -16], [7000, -13.4], [8000, -12], [9000, -10.8], [9500, -10.5]],
    views: {
      chase: { far: .66, lag: .04, width: .18, corner: 2800, air: .5, top: 14000, form: 3, pres: 3, weight: 3, clat: .06, inn: .21, inC: 3200, refl: .32, body: .08, shell: .1 },
      tcam: { far: .60, lag: .03, width: .18, corner: 2800, air: .6, top: 14500, form: 3, pres: 3, weight: 2, clat: .08, inn: .26, inC: 4800, refl: .36, body: .13, mech: .16, lf: .45, hf: .40, shell: .1 },
      cockpit: { far: .62, lag: .02, width: .08, corner: 900, air: .12, top: 3400, form: 2, pres: -1, weight: 5, inn: .25, inC: 1700, refl: .50, body: .40, mech: .34, clat: .22, roar: .2, lf: .30, hf: .05, wet: .25, car: 1.1, out: .12, pat: 1, gain: 1, shell: 0 },
      trackside: { far: .74, lag: .03, corner: 3200, air: .7, top: 14500, form: 2, pres: 3, weight: 1, clat: .05, inn: .14, gain: 1.7, shell: .1 },
      menu: { far: .80, lag: .03, inn: .16, inC: 1300, shell: .1 },
    },
  },
  // ---- the rally car: two litre turbo four, 84 x 90 mm, 300 hp, limiter 7,600 rpm, anti-lag. One cylinder every 180 degrees (1 3 4 2), all into one turbine
  rally: {
    banks: 2, per: 2, fires: [0, 3600, 1800, 5400],
    crank: 45, rod: 145, vc: 1 / 7, evo: 1210, evd: 2620, ivo: 2140, ivd: 2700,
    swept: 4.99e-4, port: 1.5e-3, throat: 1.05e-3, runner: .34,
    // anti-lag: fill, last: seconds of full boost until the manifold is hot, and with the throttle closed until it is cold; gain: of its bangs. pipe: what the length of the exhaust lifts and swallows (Hz, Q, dB)
    lag2: { fill: 2.2, last: .5, gain: .5 }, pipe: [[126, 1, 1.7], [270, 1.85, -12.5], [442, 2.1, 6.6], [726, 2.8, 3.5]],
    // straight-cut gears. order: teeth that meet per turn of the crank in each gear (they grow with the speed of the car); fix: the pair on the input shaft; db: how far each gear sings above the engine, from third on louder than it; on: revs where the teeth begin to sing
    cogs: { order: [0, 3.34, 4.81, 6.38, 8.03, 9.90, 12.0], fix: 22.82, db: [-40, -15, -11.5, 4, 5, 3.5, 2], on: [4400, 5600], low: -12, coast: -23 },
    lid: [2050, .54], // the turbine and the silencer leave little above this
    spread: [.10, -.05, -.075, .03], skew: [9, -12, -6, 11], reach: [-.031, .065, .076, -.012],
    seat: [0, 3, 1, 2], seats: 4, side: [1, -1, 1, -1],
    box: [[165, 2, .6], [240, 3, .4], [520, 3, .55], [390, 3.5, -.45], [840, 3, -.4], [690, 3, .4], [310, 2.6, -.9], [1250, 3, -.35], [480, 3.5, .8], [2100, 2.5, .3], [1600, 2.5, .6]],
    k: { vary: 1, noise: .6, hiss: .7, steep: .93, look: 1.6e-4, smear: 2300, back: .35, echo: .7, blow: 7, valve: .55, prim: .58, tail: 1.17, rt: 2, spread: 5, uneven: 5.1, low: 1, scatter: 1, flutter: .10, drift: .005, turb: .11, wide: .3, pop: .5, whine: .8, rattle: 1.2, rock: 1 },
    miss: .16, ve: [1500, 6200], up: [3200, 6000], bite: 1.5,
    shake: [7300, .2, 1], teeth: [41, 82, 17, 36], mesh: [6.2, 6.2, 7.6, 8.5, 9.6, 10.9, 11.4], roll: 2.04,
    idle: 1100, over: 2700, low: [2400, 1700], rest: [.18, .06], torque: 380, cuts: 6, dim: .3, hard: .05, crack: 3800, gap: .15,
    scale: 19250 / 7600, form: [420, 1.46, 900], pres: [1900, 1.1], deep: 4.95, firm: 5, open: 1, lag: .05, blip: .7, quick: 1, slip: .03, sway: [.14, .16], thin: 0, mute: .55, bangs: 0, boom: .45, crackle: .2, // crackle: share of the small pops with the throttle closed, the anti-lag has its own
    tin: [[1450, 7, 1], [2300, 9, 1], [3300, 9, .9], [4700, 8, .7]], cab: [[74, 2.5, 1], [128, 3, 1], [214, 3.5, .9], [340, 4, .7]],
    level: [[0, -40], [900, -27], [1500, -24], [2500, -20.5], [3500, -17.5], [4500, -15.5], [5500, -14], [6500, -12.8], [7600, -11.8], [8200, -11.6]],
    views: {
      chase: { far: .86, lag: .04, width: .2, corner: 2360, form: 1.8, weight: 5.6, inn: .41, inC: 3000, refl: .3, body: .14, mech: .14 },
      tcam: { far: .8, lag: .03, width: .18, corner: 2360, form: 1.8, weight: 4.5, inn: .5, inC: 3800, refl: .34, body: .2, mech: .3 },
      cockpit: { far: .8, lag: .03, width: .16, corner: 1700, form: 2, weight: 4.5, top: 9000, inn: .42, inC: 2600, refl: .3, body: .30, mech: .5, wet: .4 },
      trackside: { far: .86, lag: .03, corner: 2400, inn: .2 },
      menu: { gain: .5, far: .8, lag: .04, inn: .25, inC: 1400 },
    },
  },
  // ---- the rally car of today: 1.62 litre turbocharged inline four, 285 hp, limiter at 7,500 rpm. The displacement is the one of the class, bore, stroke and rod are estimates.
  // All four blow into one turbine, which takes the edge off the strokes (steep, smear, tail): a flat drone of orders 2 and 4 instead of a scream. Over it lie the whistle of the turbo, the straight-cut gears and, with the throttle closed, the bangs of the anti-lag system, which keeps the turbine turning.
  turbo4: {
    banks: 2, per: 2, fires: [0, 3600, 1800, 5400],
    crank: 41.5, rod: 145, vc: 1 / 9.5, evo: 1220, evd: 2560, ivo: 2130, ivd: 2560,
    swept: 4.05e-4, port: 1.25e-3, throat: 1.5e-3, runner: .29,
    spread: [.07, -.05, -.04, .055], skew: [7, -8, -5, 9], reach: [.012, -.016, .018, -.010],
    seat: [0, 3, 1, 2], seats: 4, side: [1, -1, 1, -1],
    box: [[118, 2, .5], [212, 3, .4], [330, 3, .2], [455, 3, .5], [760, 3, .6], [980, 3, -.6], [1380, 3, .2], [1700, 3, -.4], [2300, 2.5, .3], [2900, 2.5, .3]],
    k: { vary: 1, noise: .7, hiss: .5, steep: .95, look: 1.6e-4, smear: 2600, back: .42, echo: .6, blow: 7, valve: .5, prim: .55, tail: .8, rt: 2.2, spread: 2, uneven: 1.4, low: .7, scatter: .8, flutter: .08, drift: .004, turb: .11, wide: .3, pop: 1.3, whine: 3, rattle: .8, rock: .5 },
    miss: .38, ease: .15, calm: [2100, 3300], head: .02, lull: .9, ve: [1800, 5200], up: [3200, 6600], bite: 1.3,
    turbo: { rev: [1900, 4600], held: .62, tone: [3100, 8800], up: .22, down: .9, level: .030, dump: .10 },      // the turbine: blows from, fully from; what the anti-lag keeps of it with the throttle closed; its tone (Hz); seconds to speed up and to run down; loudness of the whistle, of the air let off when the throttle closes
    shake: [7500, 0, .8], teeth: [44, 88, 30, 15], mesh: [12.1, 12.1, 15.4, 18.3, 21.0, 23.2], roll: 1.98,
    idle: 1700, over: 2700, low: [2900, 1900], rest: [.18, .05], torque: 420, cuts: 4, dim: .3, hard: .06, crack: 3600, gap: .055, bangs: 1, boom: 1.3,
    scale: 19250 / 7500, form: [720, 1.1, 1150], pres: [2500, 1], deep: 2.5, firm: 2, open: .5, lag: .045, blip: .8, quick: 1, slip: .015, sway: [.16, .18], thin: .05, mute: 1,
    tin: [[1450, 7, 1], [2250, 9, 1], [3300, 9, .9], [4600, 8, .7]], cab: [[72, 2.5, 1], [124, 3, 1], [205, 3, .9], [360, 3.5, .5]],
    level: [[0, -40], [1000, -30.5], [1700, -27], [2500, -23.8], [3500, -19.4], [4500, -16], [5500, -13.8], [6500, -12], [7500, -10.7], [7900, -10.5]],
    views: {
      chase: { far: .80, lag: .03, width: .16, corner: 2400, air: .5, top: 13000, form: 4, pres: 3, weight: 3, clat: .08, inn: .16, inC: 3000, refl: .34, body: .10, mech: .10, shell: 0 },
      tcam: { far: .76, lag: .03, width: .16, corner: 2400, air: .5, top: 13500, form: 4, pres: 3, weight: 2, clat: .08, inn: .22, inC: 4200, refl: .36, body: .13, mech: .22, lf: .45, hf: .40, shell: 0 },
      cockpit: { far: .78, lag: .02, width: .08, corner: 1000, air: .15, top: 4600, form: 2, pres: 0, weight: 4, inn: .20, inC: 1700, refl: .50, body: .40, mech: .50, clat: .22, roar: .2, lf: .30, hf: .05, wet: .25, car: 1.2, out: .12, pat: 1, gain: 1, shell: 0 },
      trackside: { far: .84, lag: .03, corner: 2900, air: .6, top: 13500, form: 3, pres: 3, weight: 1, clat: .05, inn: .12, mech: .08, gain: 1.7, shell: 0 },
      menu: { far: .86, lag: .03, inn: .14, inC: 1200, shell: 0 },
    },
  },
};
// ---- the rally car of the eighties: 2.11 litre turbocharged inline five, 79.5 x 85 mm, 476 hp, limiter at 8,400 rpm. One cylinder every 144 degrees (1 2 4 5 3), all into one pipe and one large turbine: orders 2.5 and 5 instead of 2 and 4, and because two strokes always overlap in part, the half orders 0.5 to 2 between them beat. That is the warble of a five. Over it the whistle of the turbine, which comes late and dies away slowly, and the bangs when the throttle closes
ENGINES.turbo5 = { ...ENGINES.turbo4, banks: 1, per: 5, fires: [0, 1440, 5760, 2880, 4320],
  crank: 42.5, rod: 144, vc: 1 / 6.5, evo: 1160, evd: 2720, ivo: 2100, ivd: 2760, swept: 4.22e-4, port: 1.45e-3, throat: 1.6e-3, runner: .30,
  spread: [.13, -.09, .05, -.12, .06], skew: [12, -14, 9, -10, 6], reach: [-.020, .012, .030, .008, -.024], seat: [0, 1, 2, 3, 4], seats: 5, side: [1, -1, 1, -1, 1],
  box: [[112, 2, .5], [196, 3, .4], [318, 3, .5], [455, 3, .5], [640, 3, .6], [905, 3, -.6], [1290, 3, .4], [1760, 3, -.4], [2350, 2.5, .3], [2950, 2.5, .3]],
  k: { ...ENGINES.turbo4.k, steep: .96, smear: 2700, uneven: 1.6, scatter: 1, pop: .9, whine: 1.4, tail: 1.05, turb: .10 }, calm: [1900, 3000], ve: [2200, 6200], up: [3600, 7200], turbo: { rev: [3000, 5600], held: .35, tone: [2400, 7600], up: .30, down: 1.1, level: .038, dump: .07 }, miss: .38, lull: .8, head: .035, rise: 1100, views: { ...ENGINES.turbo4.views, cockpit: { ...ENGINES.turbo4.views.cockpit, mech: .36, body: .38 } },
  shake: [8400, .3, .7], teeth: [44, 88, 30, 15], mesh: [10.6, 10.6, 13.1, 15.8, 18.2, 20.4, 22.6], roll: 1.96, idle: 1300, over: 2800, low: [2600, 1700], torque: 480, crack: 3900, gap: .09, bangs: 1, boom: 1.2, scale: 19250 / 8400, form: [640, 1.2, 1250], pres: [2400, 1], deep: 3, firm: 2, open: .5, lag: .06,
  level: [[0, -40], [800, -31], [1300, -28], [2200, -25], [3200, -21], [4200, -17.4], [5200, -14.9], [6200, -13], [7200, -11.7], [8300, -10.7], [8800, -10.5]]
};
// ---- the two cars of the highest rally class: the same kind of four with a wider restrictor, 450 and 430 Nm, limiter at 8,500 rpm. motor: the electric motor of the hybrid one, heard only when the game sends it: its tone in Hz per m/s on the road, loudness when it pushes and when it charges. rise: how quickly a bang rises (Hz)
ENGINES.rally1 = { ...ENGINES.turbo4,
  k: { ...ENGINES.turbo4.k, pop: .8, steep: .87, whine: 3.4 }, calm: [2300, 3500], ve: [2000, 5600], up: [3600, 7200], turbo: { rev: [2000, 4700], held: .68, tone: [2900, 8300], up: .20, down: 1, level: .032, dump: .10 },
  shake: [8500, 0, .8], mesh: [11.7, 11.7, 15.1, 18.4, 21.3, 23.6], roll: 2.04, idle: 1800, over: 2900, low: [3000, 2000], torque: 450, crack: 3900, rise: 1100, scale: 19250 / 8500,
  level: [[0, -40], [1000, -30.5], [1800, -26.8], [2500, -24], [3500, -20], [4500, -16.9], [5500, -14.8], [6500, -13.1], [7500, -11.8], [8500, -10.7], [8900, -10.5]],
  motor: { tone: 66, push: .020, charge: .011 }
};
