"""Outer shape of the endurance car "Adamello R4" as implicit surfaces: hull with nose, fenders, doors and tail, the glasshouse with the engine cover, the air inlets in the side, plus the outlines of the windows.
Measured in eight photos of the real car of 1991 that this one follows (cameras and points solved together, about 1 cm). Frame and sizes: dims.py. Curves are tables over z (tools/car/geo.py). cabin_in(P) and WINDOWS are what cabin.py builds against."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(HERE, '../car')) if p not in sys.path]
import numpy as np
from numba import njit, prange
from geo import *
import dims as D

ROWS = {}
def row(name, *pts, s=.03): ROWS[name] = curve(*pts, s=s)
# ---- upper side of the hull: a line of straight pieces with soft corners at every z: middle (0, y0), foot of the fender's inner wall (x1, y1), its crest (x2, y2), begin of the shoulder (x3, y3)
_z = (-2.40, -2.24, -2.10, -1.90, -1.85, -1.755, -1.715, -1.665, -1.615, -1.52, -1.45, -1.35, -1.25, -1.15, -1.00, -.80, -.60, -.30, .00, .20, .40, .70, 1.00, 1.20, 1.30, 1.45, 1.55, 1.65, 1.75, 1.84)
def rows(names, *cols, s): [row(n, *zip(_z, c), s=s) for n, c in zip(names, cols)]
rows(('hC', 'hX1', 'hA1', 'hX2', 'hA2', 'hX3', 'hA3'),
    (.117, .198, .269, .371, .396, .444, .428, .452, .477, .523, .553, .588, .604, .610, .620, .620, .620, .620, .620, .630, .650, .700, .752, .772, .757, .718, .688, .652, .618, .583),
    (.360, .360, .360, .360, .355, .350, .350, .355, .365, .385, .400, .420, .460, .510, .550, .555, .535, .500, .455, .430, .420, .430, .420, .400, .400, .400, .400, .400, .400, .400),
    (.117, .198, .269, .371, .397, .446, .436, .462, .488, .537, .572, .610, .636, .653, .663, .668, .678, .715, .755, .765, .757, .748, .757, .766, .756, .735, .706, .668, .626, .584),
    (.500, .500, .500, .500, .500, .485, .470, .465, .470, .500, .515, .530, .550, .585, .630, .650, .650, .640, .620, .620, .620, .620, .620, .620, .620, .620, .620, .620, .620, .620),
    (.092, .205, .303, .443, .478, .526, .555, .586, .606, .653, .678, .698, .698, .688, .670, .658, .658, .683, .722, .740, .750, .762, .781, .791, .786, .764, .733, .690, .641, .590),
    (.860, .860, .860, .860, .855, .850, .835, .825, .815, .805, .805, .815, .835, .865, .885, .890, .890, .890, .905, .915, .922, .922, .912, .895, .885, .875, .870, .865, .860, .860),
    (.092, .202, .302, .448, .482, .531, .554, .580, .603, .651, .676, .697, .698, .692, .676, .657, .650, .664, .699, .722, .745, .771, .785, .790, .785, .767, .737, .693, .642, .588), s=.014)
row('hW', (-2.40, .955), (-1.95, .955), (-1.75, .943), (-1.50, .952), (-1.331, .957), (-1.15, .950), (-1.00, .944), (-.70, .944), (-.20, .944), (.00, .954), (.21, .968), (.30, .973), (.74, .980), (1.03, .991), (1.331, .997), (1.60, .980), (1.76, .952), (1.84, .938), s=.04)
row('hR', (-2.40, .10), (-1.90, .14), (-1.65, .17), (-1.40, .16), (-1.15, .120), (-.80, .080), (.20, .055), (.80, .050), (1.10, .070), (1.45, .110), (1.84, .11), s=.05)       # rounding between the upper side and the side
# ---- glasshouse and engine cover: height in the middle, half width (at y = .56) and lean of the sides, rounding of the roof's edge, joint with the hull
row('cR', (-1.60, .445), (-1.33, .588), (-1.23, .637), (-1.058, .722), (-.873, .810), (-.70, .883), (-.579, .929), (-.488, .960), (-.396, .985), (-.31, .999), (-.22, 1.003), (-.10, 1.003), (.042, .997), (.17, .975), (.30, .943), (.50, .901), (.70, .869), (.90, .842), (1.08, .820), (1.18, .804), (1.40, .745), (1.60, .640), (1.80, .52), s=.022)
row('cW', (-1.60, .600), (-.60, .602), (-.20, .592), (.07, .564), (.21, .505), (.50, .420), (.80, .330), (1.10, .240), (1.30, .17), s=.03)
row('cL', (-1.60, .59), (.10, .59), (.30, .62), (.50, .75), (.90, 1.10), (1.20, 1.40), s=.05)
row('cK', (-1.60, .20), (.07, .20), (.21, .15), (1.20, .15), s=.05)
row('cJ', (-1.60, .012), (-.60, .020), (.05, .030), (.30, .060), (.80, .110), (1.20, .130), (1.60, .12), s=.05)
# ---- front edge of the nose in plan: row over x (x = .005 * column)
_f = np.array([(0, -2.243), (.20, -2.241), (.40, -2.236), (.50, -2.229), (.55, -2.222), (.60, -2.211), (.67, -2.185), (.72, -2.156), (.77, -2.113), (.81, -2.067), (.84, -2.022), (.87, -1.968), (.90, -1.895), (.925, -1.80), (.940, -1.715), (.952, -1.60), (1.0, -1.15)])
ROWS['nF'] = gaussian_filter1d(PchipInterpolator(_f[:, 0], _f[:, 1])(np.clip((np.arange(NZ) - 1) * .005, 0, 1.)), 2., mode='nearest')
R = {n: i for i, n in enumerate(ROWS)}; TAB = np.stack([ROWS[n] for n in ROWS])
hC, hX1, hA1, hX2, hA2, hX3, hA3, hW, hR, cR, cW, cL, cK, cJ, nF = range(len(R))
tab = lambda n: (lambda q: np.interp(q, Z0 + DZ * np.arange(NZ), TAB[R[n]]))
@njit
def at(T, r, q): i, f = tix(q); return tv(T, r, i, f)

@njit(inline='always')
def ramp(t, r):
    """0 before t = 0, t after it, with a soft corner of half width r."""
    if t <= -r: return 0.
    if t >= r: return t
    u = (t + r) / (2 * r); return 2 * r * u * u * u * (1 - .5 * u)
@njit
def top(X, z, T):
    """Upper surface of the hull without the glasshouse."""
    i, f = tix(z); y0, x1, y1, x2, y2, x3, y3 = tv(T, hC, i, f), tv(T, hX1, i, f), tv(T, hA1, i, f), tv(T, hX2, i, f), tv(T, hA2, i, f), tv(T, hX3, i, f), tv(T, hA3, i, f); a, b, c = (y1 - y0) / x1, (y2 - y1) / (x2 - x1), (y3 - y2) / (x3 - x2)
    return y0 + a * ramp(X - .06, .06) + (b - a) * ramp(X - x1, .050) + (c - b) * ramp(X - x2, .045) + (-.16 - c) * ramp(X - x3, .06)
@njit
def side_x(y, z, T):
    """Half width: door and fenders, below y = .343 the sill panel, a little further in."""
    i, f = tix(z); w = tv(T, hW, i, f); u = max(y - .48, 0.); return w - .62 * u * u - (.010 + (.006 + .07 * (.343 - y)) * sst(-.10, .25, z)) * sst(.350, .338, y) * sst(-1.05, -.95, z) * sst(1.10, 1.00, z)
@njit
def nose_z(X, y, T):
    """Front line of the nose in plan, leaning back above its lip (y = .21); second value: its slope over x."""
    t = min(X, .99) / .005 + 1; i = min(max(int(t), 1), NZ - 3); f = t - i; z = tv(T, nF, i, f); return z + .42 * max(y - .21, 0.), (T[nF, i + 1] - T[nF, i - 1]) / .010
@njit
def tail(X, y, z):
    """Rear end of the bodywork: bowed in plan, leaning forward."""
    u = clamp((X - .50) / .43, 0., 1.); return (z - 1.823 + .034 * u * u + .10 * (y - .33)) * .985
@njit
def hull(x, y, z, T):
    X = sabs(x, .002); i, f = tix(z); t = top(X, z, T); gx, gz = (top(X + .004, z, T) - t) / .004, (top(X, z + .004, T) - t) / .004
    d = smax((y - t) / math.sqrt(1 + gx * gx + gz * gz), X - side_x(y, z, T), tv(T, hR, i, f))
    if z < -1.2: q, m = nose_z(X, y, T); d = smax(d, (q - z) / math.sqrt(1 + m * m + .1), .030 + .13 * sst(.50, .86, X))
    d = smax(d, tail(X, y, z), .045); d = smax(d, .075 - y, .012); return smax(d, min(.306 - y, z - 1.56), .030) if z > 1.3 else d          # behind the rear wheels the body ends 30 cm above the road
@njit
def canopy(x, y, z, T):
    """Windscreen bent round in plan, roof, sides that lean in, engine cover."""
    X = sabs(x, .002); q = min(X / .60, .97); s = z - .40 * (1 - math.sqrt(1 - q * q)) * (1 - sst(-.95, -.05, z)); r = at(T, cR, s) - .08 * X * X; g = (at(T, cR, s + .01) - at(T, cR, s - .01)) / .02; i, f = tix(z); w = tv(T, cW, i, f); l = tv(T, cL, i, f)
    return max(smax((y - r) / math.sqrt(1 + 1.6 * g * g), (X - w + l * (y - .56)) / math.sqrt(1 + l * l), tv(T, cK, i, f)), -1.45 - z, z - 1.62)
@njit
def air(x, y, z, T):
    """The two inlets in the side, negative inside: the skin turns inwards and the air goes on behind the rear edge. Upper one behind the door, lower one behind the front wheel."""
    X = abs(x); w = side_x(y, z, T)
    a = max(abs(y - .5175) - .1675, w - .215 * sst(-.02, .235, z) - X, min(z - .212, X - w + .022), z - .46)
    b = max(abs(y - .213) - .117, w - .150 * sst(-.43, -.12, z) - X, min(z + .126, X - w + .016), z - .08); return min(a, b)
@njit
def _whole(x, y, z, T): i, f = tix(z); return smin(hull(x, y, z, T), canopy(x, y, z, T), tv(T, cJ, i, f))
@njit
def cuts(x, y, z, T):
    """What is taken out of the skin besides the inlets, negative inside: the open bay between the two boxes at the tail, the outlet on the deck behind the door (deep under its front edge, running out to the rear), the small sunk inlet in the middle of the deck."""
    X = abs(x)
    if z < .45: return 1.
    d = max(X - .512, y - .566, 1.30 - z); q = (z - .56 - .27 * (X - .58)) / .56
    if q < 1.2 and y > .55: d = min(d, max(abs(X - .748) - .167, -q * .56, (q - 1) * .56, top(X, z, T) - .050 * max(1 - q, 0.) - y))
    if z > 1.2 and y > .55 and X < .2: u = clamp((z - 1.262) / .216, 0., 1.); w = .018 + .084 * u * u * (3 - 2 * u); d = min(d, max(X - w, z - 1.478, 1.262 - z, top(X, z, T) - .046 * u - y))
    return d
@njit
def _body(x, y, z, T): return smax(smax(_whole(x, y, z, T), -air(x, y, z, T), .010), -cuts(x, y, z, T), .006)
BODY, HULL, CANOPY, WHOLE, AIR, CUTS = vec(_body), vec(hull), vec(canopy), vec(_whole), vec(air), vec(cuts)

# ------------------------------------------------------------------ windows: positive inside, metres; for points on the glasshouse
X, Y, Z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2]); mn = lambda *a: np.minimum.reduce([np.broadcast_to(q, np.shape(a[0])) for q in a])
def line(p, q):
    """Signed distance in the side view (z, y) to the line p -> q, positive on its right-hand side seen with z to the right and y up."""
    p, q = np.array(p, float), np.array(q, float); d = (q - p) / np.linalg.norm(q - p); return lambda P: (Z(P) - p[0]) * d[1] - (Y(P) - p[1]) * d[0]
@njit(parallel=True)
def _psd(Q, P):
    """Signed distance to a closed outline, positive inside."""
    out = np.empty(len(P))
    for i in prange(len(P)):
        a, b = P[i, 0], P[i, 1]; d = 1e9; c = False
        for j in range(len(Q)):
            x0, y0, x1, y1 = Q[j - 1, 0], Q[j - 1, 1], Q[j, 0], Q[j, 1]; ex, ey = x1 - x0, y1 - y0; t = clamp(((a - x0) * ex + (b - y0) * ey) / (ex * ex + ey * ey + 1e-18), 0., 1.); d = min(d, (a - x0 - t * ex) ** 2 + (b - y0 - t * ey) ** 2)
            if (y0 > b) != (y1 > b) and a < x0 + (b - y0) * ex / ey: c = not c
        out[i] = math.sqrt(d) if c else -math.sqrt(d)
    return out
def shape2(*p, r=.005, axes=(2, 1)):
    """Closed outline from points (a, b[, corner radius]) in the plane of two axes; axis 0 counts to both sides."""
    O = outline(p, r, .006); f = lambda P: _psd(O, np.ascontiguousarray(np.stack([np.abs(P[:, a]) if a == 0 else P[:, a] for a in axes], 1))); f.outline = O; return f
# ---- plan (x, z) of the windscreen: outer edge of its black band and the clear glass inside it, with the orange strip above
def plan(*p, r=.03): return shape2(*[(*q, r) if len(q) == 2 else q for q in p], axes=(0, 2))
_mir = lambda p: [(-x, *q) for x, *q in p[::-1] if x > 1e-6]
_band = [(0, -1.322), (.105, -1.312), (.21, -1.284), (.31, -1.243), (.40, -1.189), (.475, -1.122), (.530, -1.040), (.562, -.940), (.570, -.830), (.558, -.735), (.528, -.640), (.462, -.535), (.404, -.468), (.350, -.434), (.262, -.408), (.130, -.374), (0, -.360)]
_glas = [(0, -1.212), (.10, -1.194), (.20, -1.150), (.30, -1.077), (.39, -.985), (.455, -.885), (.494, -.785), (.487, -.690), (.462, -.622), (.425, -.602), (.366, -.640), (.255, -.668), (.13, -.682), (0, -.686)]
_strp = [(0, -.686), (.13, -.682), (.255, -.668), (.366, -.640), (.425, -.602), (.440, -.566), (.404, -.524), (.363, -.503), (.296, -.479), (.206, -.447), (.10, -.424), (0, -.418)]
_on = lambda P: .012 - CANOPY.pts(np.ascontiguousarray(P), TAB)                    # only points of the glasshouse itself
_top = lambda f, r=.012: (lambda g: lambda P: mn(g(P), Y(P) - .56))(plan(*f, *_mir(f), r=r))
_view = _glas[:8] + [(.470, -.618), (.442, -.562)] + _strp[6:]          # all one can look through from inside: glass, strip and the black corner beside each end of the strip
BAND, screen, STRIP, VIEW = _top(_band), _top(_glas), _top(_strp, .006), _top(_view)
# side window: black frame and the glass in it, side view (z, y)
_side = lambda f: lambda P: mn(np.where(X(P) > .16, f(P), -1.), _on(P))
SIDE = _side(shape2((-.632, .679, .016), (-.505, .806, .20), (-.395, .934, .10), (-.330, .985, .030), (.055, .982, .040), (.083, .925, .035), (.072, .762, .030), (.020, .738, .030), (-.250, .713, .30)))
side_window = _side(shape2((-.480, .727, .020), (-.402, .830, .10), (-.326, .928, .034), (-.014, .926, .040), (.020, .895, .040), (.014, .795, .040), (-.100, .764, .060), (-.330, .744, .20)))
WINDOWS = dict(screen=screen, side=side_window)
PILLAR = ((-.726, .585), (-.340, .965))                        # front edge of the side window's frame, side view (z, y)
EDGE = np.array(_strp[6:][::-1])                               # rear edge of the orange strip above the glass (x, z): a film that one can look through from inside
FRAME = .012                                                   # the inner skin lies this far inside

def cabin_in(P):
    """Signed distance to the inner skin of the cabin, negative inside: inner side of the glasshouse, below it the walls of the tub, floor, front and rear wall."""
    P = np.ascontiguousarray(np.asarray(P, float).reshape(-1, 3)); g = CANOPY.pts(P, TAB) + FRAME; low = (X(P) - .600 + .30 * np.maximum(.50 - Y(P), 0)) * .95; return np.maximum.reduce([g, low, .098 - Y(P), D.FRONT - Z(P), Z(P) - D.WALL])
