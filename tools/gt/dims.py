"""GT car "Carega": the sizes that its body (body.py), its cabin and js/car/gt.js share.
Metres; origin on the ground half way between the axles, x right, y up, -z forward (the frame of all vehicles of the game)."""
WB = 2.500; ZF, ZR = -WB / 2, WB / 2                         # axles
TF, TR = 1.676, 1.684; RF, RR = .342, .355; BF, BR = .300, .325   # track, radius and width of the tyres: 300/680-18 and 310/710-18
CLEAR = .066                                                 # floor above the road at rest
# the inside (inside.py) is made in the frame of the endurance car's cabin; it lies CABIN metres behind and LIFT metres above the one of the car
CABIN, LIFT = .140, .150
SWT = -20.; C_EYE, C_SWC, C_WALL = (.270, .830, -.060), (.270, .610, -.430), .360          # there: the driver's eyes, the middle of the steering wheel and its tilt in degrees, the wall behind the seats. The driver sits on the right
