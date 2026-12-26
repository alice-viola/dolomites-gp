"""What sits between bodywork and mechanics: dash, filler cap, rain light, dark walls behind the openings. Returns [(group, mesh, bone, mirrored too)]."""
from mech import *
LAMP = np.array([0, .9440, .9010]); LN = np.array([0, .10, .995]); DASH = np.array([0, .9420, -.5640]); EYE = np.array([0, 1.135, -.30])
def glued(m, u): m.at['glow'] = np.full((len(m.v), 1), float(u)); return m
def lamp():
    """Rain light under the point of the tail: 64 x 31 mm of small lamps in a black housing, facing back and a little up."""
    m = box(.064, .031, .006, .003, 2); m.at['uv'] = region('gear', np.stack([m.v[:, 0] / .064 + .5, (m.v[:, 1] / .031 + .5) * 4 / 6], 1)); M = frame(LAMP, z=LN, y=(0, 1, 0)); return [glued(m, 5).xf(M), dye(box(.075, .041, .060, .005, 2).xf(M @ T4((0, 0, -.0325))), 'black')]
def dash():
    n = EYE - DASH; n /= np.linalg.norm(n); M = frame(DASH, z=n, y=(0, 1, 0)); w, h = .146, .080; q = np.array([(-w / 2, -h / 2, .0004), (w / 2, -h / 2, .0004), (w / 2, h / 2, .0004), (-w / 2, h / 2, .0004)])
    scr = Mesh(q, [[0, 1, 2], [0, 2, 3]], np.tile([0, 0, 1.], (4, 1)), uv=[[0, 0], [1, 0], [1, 1], [0, 1]]).xf(M); stay = [rod(DASH + (s * .030, -.012, .0), (s * .024, .835, -.500), .0060, seg=8, name='darkmetal') for s in (-1, 1)]; return join([dye(box(w + .014, h + .014, .022, .006, 2).xf(M @ T4((0, 0, -.0125))), 'black')] + stay), scr
def cap(z=-.165):
    """Filler cap on the slope of the tank."""
    y = np.linspace(.85, 1.02, 3401); i = np.nonzero(np.diff(np.sign(TANK.pts(np.stack([0 * y, y, 0 * y + z], 1), TAB))))[0][-1]; o = np.array([0, y[i], z]); n = grad(TANK, TAB, o[None] + (1e-4, 0, 0), 5e-4)[0] * (0, 1, 1); n /= np.linalg.norm(n); M = frame(o - n * .003, x=n, y=(0, 0, 1)); a = np.arange(6) * math.pi / 3 + .26
    return join([dye(lathe([(.0385, 0), (.0385, .0045), (.0385, .0045), (.0370, .0062), (.0225, .0062), (.0225, .0062), (.0215, .0046), (.0215, .0046), (0, .0046)], 36, axis='x').xf(M), 'black'), bolts([o - n * .003 + n * .0060 + (M[:3, 1] * math.cos(t) + M[:3, 2] * math.sin(t)) * .0298 for t in a], n, .0040)])
def parts():
    bx, scr = dash(); return [('trim', join(lamp()[1:] + [bx, cap()]), FRAME, False), ('trim', lamp()[0], FRAME, False), ('screen', scr, FRAME, False)]
