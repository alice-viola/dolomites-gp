"""The two cars of the highest rally class: which one (argument or R1_CAR: pasubio, zugna) and the sizes that body, parts and js/car/rally1.js share.
Metres; origin on the ground half way between the axles, x right, y up, -z forward (the frame of all vehicles of the game)."""
import os, sys
CAR = next((a for a in sys.argv[1:] if a in ('pasubio', 'zugna')), os.environ.get('R1_CAR', 'pasubio')); os.environ['R1_CAR'] = CAR; HY = CAR == 'pasubio'
WB = 2.630; ZF, ZR = -WB / 2, WB / 2                         # axles
TF = TR = 1.620; RF = RR = .325; BF = BR = .225             # track, radius and width of the tyres on tarmac: 18 inches
CABIN = (-.600, .225, .110) if HY else (-.590, .215, .090)   # the inside that moves, see tools/rally/dims.py
SWT = -20.; C_EYE, C_SWC, C_WALL = (.270, .830, -.060), (.270, .610, -.430), .360
