"""Rally car: the sizes that its body (body.py), its parts (parts.py) and js/car/rally.js share.
Metres; origin on the ground half way between the axles, x right, y up, -z forward (the frame of all vehicles of the game)."""
WB = 2.477; ZF, ZR = -WB / 2, WB / 2                         # axles
TF = TR = 1.560; RF = RR = .315; BF = BR = .225             # track, radius and width of the tyres on tarmac: 18 inches
CLEAR = .105                                                 # skirt above the road at rest
# the inside that moves (inside.py) is made in the frame of the endurance car's cabin, with the driver at x = .270; CABIN carries it to the left seat of this car
CABIN = (-.600, .200, .080)
SWT = -20.; C_EYE, C_SWC, C_WALL = (.270, .830, -.060), (.270, .610, -.430), .360          # there: the driver's eyes, the middle of the steering wheel and its tilt in degrees, the wall behind the seats
