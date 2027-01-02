"""Sizes of the four-wheel-drive coupé of the eighties that body, parts and js/car/rally.js share. Metres; origin on the ground half way between the axles, x right, y up, -z forward (the frame of all vehicles of the game)."""
import os
CAR = 'marmolada'; HY = False
WB = 2.204; ZF, ZR = -WB / 2, WB / 2                         # axles: a very short car
TF = TR = 1.516; RF = RR = .312; BF = BR = .235             # track, radius and width of the tyres on tarmac: 16 inches
CABIN = (-.600, .225, .190)                                  # the inside that moves, see tools/rally/dims.py
SWT = -20.; C_EYE, C_SWC, C_WALL = (.270, .830, -.060), (.270, .610, -.430), .330
