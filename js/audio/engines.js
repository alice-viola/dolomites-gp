// The engines of the game, one description each. Everything the sound code has to know about an engine stands here; engine-dsp.js, voice-dsp.js and mixer-dsp.js hold only the method.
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
};
