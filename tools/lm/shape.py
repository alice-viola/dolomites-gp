"""Outer shape of the Le Mans car "Adamello R4" as implicit surfaces: hull with its arches, glasshouse and tail, plus the outlines of the windows.
Frame and sizes: dims.py. Curves are tables over z (tools/car/geo.py). cabin_in(P) and WINDOWS are what cabin.py builds against."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(HERE, '../car')) if p not in sys.path]
import numpy as np
from numba import njit, prange
from geo import *
import dims as D

ROWS = {}
def row(name, *pts, s=.03): ROWS[name] = curve(*pts, s=s)
# ---- hull over z: height on the centre line (bonnet, floor of the cabin area, rear deck) and how fast it falls to the side
row('hC', (-2.40, .235), (-2.28, .285), (-2.10, .352), (-1.90, .408), (-1.65, .462), (-1.40, .508), (-1.15, .555), (-.90, .610), (-.60, .640), (-.2, .600), (.40, .600), (.80, .640), (1.20, .668), (1.60, .676), (2.00, .668), (2.29, .654), s=.05)
row('hS', (-2.40, .10), (-1.90, .10), (-1.40, .13), (-.90, .16), (-.40, .10), (.60, .05), (1.40, .06), (2.29, .06), s=.06)
# arches and shoulders: height at x = .77, crown across, where the step up from the middle lies and how wide it is
row('hA', (-2.40, .215), (-2.27, .300), (-2.15, .412), (-2.00, .530), (-1.85, .626), (-1.68, .696), (-1.50, .733), (-1.331, .742), (-1.15, .729), (-.98, .698), (-.78, .653), (-.55, .620), (-.30, .606), (0, .606), (.30, .624), (.60, .672), (.85, .738), (1.08, .790), (1.331, .812), (1.60, .802), (1.90, .766), (2.29, .706), s=.045)
row('hK', (-2.40, .4), (-1.80, .55), (-1.331, .60), (-.80, .40), (-.20, .25), (.50, .30), (1.331, .55), (2.29, .50), s=.06)
row('hX', (-2.40, .52), (-1.90, .505), (-1.40, .500), (-1.00, .515), (-.60, .56), (0, .60), (.60, .56), (1.10, .515), (1.60, .500), (2.29, .500), s=.06)
row('hT', (-2.40, .17), (-1.80, .150), (-1.30, .140), (-.80, .15), (0, .15), (.80, .15), (1.40, .145), (2.29, .15), s=.06)
row('hW', (-2.40, .86), (-2.20, .925), (-2.00, .962), (-1.70, .984), (-1.331, .992), (-.95, .980), (-.55, .962), (0, .956), (.50, .968), (.95, .988), (1.331, .997), (1.80, .990), (2.29, .965), s=.05)
row('hR', (-2.40, .09), (-1.90, .115), (-1.331, .125), (-.80, .085), (0, .060), (.50, .075), (1.10, .115), (1.40, .125), (2.29, .095), s=.06)       # rounding of the upper edge
# ---- glasshouse over z: roof line on the centre, half width and lean of the sides (at y = .56), joint with the hull
row('cR', (-1.60, .330), (-1.25, .495), (-.92, .655), (-.70, .762), (-.50, .860), (-.34, .934), (-.20, .977), (-.06, .998), (.08, 1.003), (.26, .996), (.48, .974), (.80, .925), (1.15, .862), (1.50, .794), (1.85, .727), (2.29, .640), s=.035)
row('cW', (-1.60, .600), (-.60, .610), (-.20, .622), (.10, .624), (.34, .610), (.60, .566), (.90, .490), (1.20, .415), (1.60, .325), (2.00, .255), (2.29, .21), s=.05)
row('cL', (-1.60, .36), (-.40, .38), (0, .40), (.35, .43), (.80, .52), (1.20, .66), (1.60, .85), (2.00, 1.05), (2.29, 1.2), s=.06)
row('cJ', (-1.60, .030), (-.50, .030), (.10, .035), (.45, .060), (.80, .120), (1.20, .190), (1.60, .230), (2.29, .24), s=.06)
R = {n: i for i, n in enumerate(ROWS)}; TAB = np.stack([ROWS[n] for n in ROWS])
hC, hS, hA, hK, hX, hT, hW, hR, cR, cW, cL, cJ = range(len(R))
tab = lambda n: (lambda q: np.interp(q, Z0 + DZ * np.arange(NZ), TAB[R[n]]))
@njit
def at(T, r, q): i, f = tix(q); return tv(T, r, i, f)
XA = .77                                                       # middle of the arches

@njit
def top(X, z, T):
    """Upper surface of the hull without the glasshouse."""
    i, f = tix(z); b = tv(T, hX, i, f); t = tv(T, hT, i, f); q = X - XA; u = sst(b - t, b + t, X); return (tv(T, hC, i, f) - tv(T, hS, i, f) * X * X) * (1 - u) + (tv(T, hA, i, f) - tv(T, hK, i, f) * q * q) * u
@njit
def nose_z(X, y):
    """Front line of the nose: rounded in plan, leaning back above and below its lip (y = .20)."""
    q = X / .97; u = max(y - .20, 0.); v = max(.20 - y, 0.); return -2.262 + .30 * q ** 4.2 + .06 * q * q + 1.9 * u * u + .8 * v * v
@njit
def side_x(y, z, T):
    i, f = tix(z); w = tv(T, hW, i, f); u = max(y - .47, 0.); v = max(.30 - y, 0.); return w - .85 * u * u - .55 * v * v
@njit
def tail(y, z):
    """Cut-off of the bodywork at the rear, leaning forward towards the bottom."""
    return (z - 2.235 + .22 * (.66 - y)) * .97
@njit
def hull(x, y, z, T):
    X = sabs(x, .002); i, f = tix(z); d = smax((y - top(X, z, T)) * .84, (X - side_x(y, z, T)) * .96, tv(T, hR, i, f)); d = smax(d, (nose_z(X, y) - z) * .78, .075); d = smax(d, tail(y, z), .012); return smax(d, .075 - y, .02)
@njit
def canopy(x, y, z, T):
    """Glasshouse and engine cover: the roof line moves back towards the sides (windscreen bent in plan), the sides lean in."""
    X = sabs(x, .002); q = min(X / .66, .97); s = z - .50 * (1 - math.sqrt(1 - q * q)) * sst(.55, -.25, z); r = at(T, cR, s) - .16 * X * X - .55 * X ** 4; i, f = tix(z); w = tv(T, cW, i, f); l = tv(T, cL, i, f)
    d = smax((y - r) * .88, (X - w + l * (y - .56)) * (1 / math.sqrt(1 + l * l)), .125); return max(d, -1.24 - z, tail(y, z))
@njit
def _body(x, y, z, T): i, f = tix(z); return smin(hull(x, y, z, T), canopy(x, y, z, T), tv(T, cJ, i, f))
BODY, HULL, CANOPY = vec(_body), vec(hull), vec(canopy)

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
PILLAR = ((-.440, .585), (-.105, .925))                        # front edge of the pillar beside the driver, side view (z, y)
_p = line(PILLAR[1], PILLAR[0])
def screen(P):
    """Windscreen: in front of the pillar, below the edge of the roof, above its foot on the bonnet."""
    T = np.interp(Z(P), Z0 + DZ * np.arange(NZ), TAB[hC]) - np.interp(Z(P), Z0 + DZ * np.arange(NZ), TAB[hS]) * X(P) ** 2
    return mn(_p(P), (-.318 + .42 * X(P) ** 2 - Z(P)) * .9, (Y(P) - T - .020) * .9, (.012 - CANOPY.pts(np.ascontiguousarray(P), TAB)) * np.where(X(P) > .42, 1., 9.), .640 - X(P) + .55 * np.minimum(Z(P) + .44, 0) + .10 * np.minimum(Z(P) + .75, 0))
SIDE = shape2((-.345, .612, .030), (-.060, .902, .050), (.170, .922, .060), (.335, .800, .070), (.330, .640, .040))
def side_window(P): return mn(np.where(X(P) > .30, SIDE(P), -1.), .012 - CANOPY.pts(np.ascontiguousarray(P), TAB))
WINDOWS = dict(screen=screen, side=side_window)
FRAME = .012                                                   # the inner skin lies this far inside

def cabin_in(P):
    """Signed distance to the inner skin of the cabin, negative inside: inner side of the glasshouse, below it the walls of the tub, floor, front and rear wall."""
    P = np.ascontiguousarray(np.asarray(P, float).reshape(-1, 3)); g = CANOPY.pts(P, TAB) + FRAME; low = (X(P) - .600 + .30 * np.maximum(.50 - Y(P), 0)) * .95; return np.maximum.reduce([g, low, .098 - Y(P), -1.080 - Z(P), Z(P) - D.WALL])
