"""Le Mans car "Adamello R4": the sizes that its body (body.py), its cabin (cabin.py) and js/car/lm.js share.
Metres; origin on the ground half way between the axles, x right, y up, -z forward (the frame of all vehicles of the game)."""
WB = 2.662; ZF, ZR = -WB / 2, WB / 2                         # axles
TF, TR = 1.534, 1.504; RF, RR = .320, .355; BF, BR = .300, .355   # track, radius and width of the tyres
NOSE, TAIL, HALF, TOP = -2.311, 2.471, .997, 1.003           # 4.782 m long, 1.994 m wide, 1.003 m high
CLEAR = .060                                                 # floor above the road at rest
# the driver sits on the right
EYE = (.270, .830, -.060); SWC = (.270, .610, -.430); SWT = -22.                 # eyes; middle of the steering wheel and its tilt in degrees
HIP, PEDALS = (.270, .230, .130), (.270, .300, -.950)
# the glasshouse on the centre line and beside the driver: foot and top of the windscreen, highest point of the roof, wall behind the seats
FOOT, HEAD, ROOF, WALL = (0, .655, -.920), (0, .955, -.300), (0, 1.003, .050), .360
SILL, SHOULDER, CROWN = (.620, .560), (.560, .720), (.360, .965)                # half width and height of the cabin at its sill, its shoulder and the edge of the roof, at z = 0
