"""endurance car "Adamello R4": the sizes that its body (body.py), its cabin (cabin.py) and js/car/lm.js share.
Metres; origin on the ground half way between the axles, x right, y up, -z forward (the frame of all vehicles of the game)."""
WB = 2.662; ZF, ZR = -WB / 2, WB / 2                         # axles
TF, TR = 1.500, 1.504; RF, RR = .320, .355; BF, BR = .300, .355   # track, radius and width of the tyres
NOSE, TAIL, HALF, TOP = -2.330, 2.485, .997, 1.003           # 4.815 m long, 1.994 m wide, 1.003 m high
CLEAR = .060                                                 # floor above the road at rest
# the inside (cabin.py) is made in a frame of its own; it lies CABIN metres behind the frame of the car
CABIN = -.300
SWT = -22.; C_EYE, C_SWC, C_WALL = (.270, .830, -.060), (.270, .610, -.430), .360          # there: the driver's eyes, the middle of the steering wheel and its tilt in degrees, the wall behind the seats
EYE, SWC, WALL = (C_EYE[0], C_EYE[1], C_EYE[2] + CABIN), (C_SWC[0], C_SWC[1], C_SWC[2] + CABIN), C_WALL + CABIN          # the same in the car; the driver sits on the right
FRONT = -1.400                                               # wall in front of the pedals
