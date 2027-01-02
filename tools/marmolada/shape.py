"""Body of the Marmolada 4: a short coupé with a flat windscreen, plane sides and wings of plate set onto it. Made after six photos: their cameras and the points seen in them were solved together, with the known wheelbase, width and height; the curves below go through those points. One implicit surface on the kernel of tools/car/geo.py."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]; sys.path += [os.path.normpath(os.path.join(HERE, p)) for p in ('../rally', '../car')]
import numpy as np
from numba import njit
from geo import *
import dims as D
ZF, ZR, RF, RR = D.ZF, D.ZR, D.RF, D.RR
ROWS = {}
def row(n, *p, s=.02): ROWS[n] = curve(*p, s=s)                                          # along the car
def prof(n, *p, s=2.):                                                                   # over a height or a half width, 0 to 5 m in steps of 5 mm
    p = np.array(p, float); ROWS[n] = gaussian_filter1d(PchipInterpolator(p[:, 0], p[:, 1])(np.clip((np.arange(NZ) - 1) * .005, p[0, 0], p[-1, 0])), s, mode='nearest')
# bonnet: height in the middle, at its edge (x = .62) and at the shoulder of the wing (x = .735)
row('hC', (-2.1, .60), (-1.945, .742), (-1.915, .764), (-1.88, .777), (-1.80, .806), (-1.60, .850), (-1.40, .882), (-1.20, .905), (-1.00, .923), (-.80, .935), (-.60, .943), (2.2, .943), s=.010)
row('hS', (-2.1, .60), (-1.93, .735), (-1.90, .751), (-1.858, .764), (-1.74, .801), (-1.60, .830), (-1.40, .858), (-1.20, .878), (-1.00, .893), (-.80, .904), (-.60, .912), (2.2, .912), s=.010)
row('hE', (-2.1, .60), (-1.90, .715), (-1.81, .743), (-1.62, .771), (-1.41, .789), (-1.22, .804), (-.95, .823), (-.70, .841), (-.50, .860), (0, .875), (2.2, .875), s=.02)
# flank of the tub at the nose and at the doors, by height
prof('sN', (.30, .815), (.45, .786), (.57, .758), (.70, .732), (.745, .720), (.80, .690), (.90, .62))
prof('sD', (.18, .770), (.313, .785), (.395, .801), (.48, .813), (.57, .819), (.66, .820), (.72, .817), (.750, .806), (.80, .778), (.84, .755), (.88, .733), (.93, .71), (1.0, .68))
# glasshouse: line of the roof in the middle
row('cR', (-1.20, .56), (-.66, .940), (-.40, 1.120), (-.20, 1.258), (-.13, 1.304), (-.07, 1.328), (.02, 1.338), (.30, 1.344), (.70, 1.344), (.95, 1.340), (1.06, 1.326), (1.16, 1.297), (1.35, 1.222), (1.60, 1.108), (1.80, 1.016), (1.96, .940), (2.3, .78), s=.022)
# front wings: height of the ridge, half width
row('fT', (-2.25, .16), (-2.06, .285), (-2.00, .336), (-1.92, .388), (-1.857, .437), (-1.793, .493), (-1.724, .552), (-1.64, .618), (-1.567, .670), (-1.46, .719), (-1.344, .748), (-1.247, .760), (-.984, .767), (-.84, .768), (-.5, .768), s=.025)
row('fW', (-2.3, .74), (-2.10, .798), (-2.06, .815), (-2.00, .834), (-1.92, .860), (-1.80, .876), (-1.70, .884), (-1.55, .890), (-1.30, .898), (-1.00, .898), (-.5, .898), s=.03)
# rear wings: height and half width of the crease, slope of the shelf above it
row('rY', (.3, .722), (.68, .732), (.96, .733), (1.43, .738), (1.63, .747), (1.90, .756), (2.2, .76), s=.05)
row('rW', (.3, .924), (.70, .922), (.95, .908), (1.40, .902), (1.55, .896), (1.72, .878), (1.90, .853), (2.2, .80), s=.05)
row('rS', (.5, .46), (.75, .50), (1.1, .72), (1.4, .86), (2.2, .86), s=.06)
# plan of the nose with lamps and grille, of the bumper, of the lip; how the nose leans
prof('nP', (0, -1.938), (.50, -1.920), (.62, -1.909), (.665, -1.898), (.700, -1.862), (.720, -1.812), (.745, -1.72), (.82, -1.45), (1.0, -1.0), s=1.6)
prof('nA', (.3, 0), (.60, 0), (.70, .010), (.745, .022), (.80, .060), (1.0, .30), s=1.6)
prof('bP', (0, -2.026), (.40, -2.014), (.60, -1.996), (.66, -1.966), (.734, -1.890), (.786, -1.806), (.83, -1.72), (1.0, -1.4), s=2.)
prof('lP', (0, -2.212), (.26, -2.211), (.46, -2.196), (.60, -2.182), (.72, -2.152), (.78, -2.126), (.85, -2.085), (1.0, -1.98), s=3.)
# tail: plan, lean
prof('tP', (0, 1.987), (.56, 1.981), (.62, 1.974), (.740, 1.940), (.790, 1.931), (.851, 1.903), (.90, 1.873), (1.1, 1.75), s=1.2)
prof('tA', (.20, -.095), (.32, -.058), (.416, -.032), (.50, -.029), (.545, -.025), (.560, -.012), (.60, -.010), (.917, 0), (1.05, .0), s=1.0)
TAB = np.stack([ROWS[n] for n in ROWS]); hC, hS, hE, sN, sD, cR, fT, fW, rY, rW, rS, nP, nA, bP, lP, tP, tA = range(len(ROWS))
BELT, LEAN, LOW = .880, .444, .175                           # the sides of the glasshouse are planes: height where they begin, lean; underside
@njit(inline='always')
def at(T, r, z): i, f = tix(z); return tv(T, r, i, f)
@njit(inline='always')
def pr(T, r, v): t = max(v, 0.) / .005 + 1; i = min(max(int(t), 1), NZ - 3); return tv(T, r, i, t - i)
@njit
def nose(X, y, T): return pr(T, nP, X) + pr(T, nA, y)
@njit
def tail(X, y, T): return pr(T, tP, X) + pr(T, tA, y)
@njit
def htop(X, z, T): c, s, e = at(T, hC, z), at(T, hS, z), at(T, hE, z); return smin(c + (s - c) * (X / .62) ** 2, s + (e - s) * (X - .62) / .115, .012) + .026 * math.exp(-((X - .42) / .075) ** 2 - ((z + .86) / .095) ** 2)
@njit
def flank(y, z, T): s = sst(-1.85, -.75, z); return pr(T, sN, y) * (1 - s) + pr(T, sD, y) * s - .020 * sst(1.45, 1.95, z)
@njit(inline='always')
def under(X, z): return LOW + .103 * sst(1.28, 1.46, z) + (.205 - .020 * (1 - min(X / .85, 1.) ** 2)) * max(z - 1.485, 0.) - .045 * (1 - min(X / .85, 1.) ** 2) * sst(1.5, 1.9, z)
@njit
def fus(x, y, z, T):
    X = sabs(x, .002); t = htop(X, z, T); g = (htop(X, z + .004, T) - t) / .004; d = smax((y - t) / math.sqrt(1 + g * g), (X - flank(y, z, T)) * .97, .022); d = smax(d, (nose(X, y, T) - z) * .92, .012); d = smax(d, (z - tail(X, y, T)) * .95, .010); return smax(d, under(X, z) - y, .010)
@njit
def bump(x, y, z, T):
    """White bumper under the lamps: stands out from the grille by eight centimetres."""
    X = sabs(x, .002); d = smax((pr(T, bP, X) - z) * .90, y - .5465, .014); d = smax(d, X - flank(y, z, T) - .002, .012); return max(smax(d, .25 - y, .01), z + 1.60)
@njit
def side(y, z, T): return at(T, fW, z) + .038 * sst(.62, .24, y) * (1 - sst(-1.35, -1.0, z))
@njit
def ramp(x, y, z, T):
    """Deep spoiler: an upright edge, then a plane that climbs to the bumper and on, past the nose, to the top of the wings."""
    X = sabs(x, .002); l = pr(T, lP, X); d = smax((l - z) * .95, (y - .2625 - .70 * (z - l)) * .82, .006); d = smax(d, X - side(y, z, T) + .004, .030); d = smax(d, y - at(T, fT, z) - .010, .040); return max(smax(d, .1845 - y, .006), z + 1.45)
@njit
def ff(x, y, z, T):
    """Front wing: a plate that rises from the corner of the lip in a long curve over the wheel; its ridge stands a little above the valley beside the nose."""
    X = abs(x); w = side(y, z, T); t = at(T, fT, z); g = (at(T, fT, z + .004) - t) / .004; u = max(w - X, 0.); a = 1 - sst(-1.62, -1.35, z); t += .24 * u * (1 - a) - .020 * a * sst(.012, .060, u); d = smax(X - w, (y - t) / math.sqrt(1 + g * g), .030); d = smax(d, (pr(T, lP, X) - z) * .92, .050)
    d = smax(d, (X - .902) * .818 + (z + .748) * .575, .016); return smax(smax(d, .56 - X, .03), .1845 - y, .006)
@njit
def rf(x, y, z, T):
    """Rear wing: begins with a slanting opening behind the door, sharp crease, shelf that climbs to the window."""
    X = abs(x); w = at(T, rW, z) - .012 * sst(.50, .28, y); r = at(T, rY, z); s = at(T, rS, z); d = smax(X - w, (y - r - s * (w - X)) / math.sqrt(1 + s * s), .012); d = smax(d, (z - tail(X, y, T)) * .93, .010); zf = .676 - .042 * (.735 - y); d = smax(d, ((zf - z) - 1.02 * (w - X)) * .70, .010); d = smax(d, .55 - X, .03); return smax(d, max(under(X, z), .20) - y, .010)
@njit
def sill(x, y, z, T):
    X = abs(x); q = (z + .733) / 1.50; b = .236 - .023 * q; t = .303 - .022 * q + .17 * (.912 - X); d = smax(X - .911 - .006 * q, y - t, .012); d = smax(d, b - y, .010); d = smax(d, -.738 - z, .008); return max(max(d, z - 1.0), .60 - X)
def poly(*p):
    """Convex outline as half planes (a, b, c): a u + b v + c, positive outside."""
    p = np.array(p, float); c = p.mean(0); q = np.roll(p, -1, 0); d = q - p; n = np.stack([d[:, 1], -d[:, 0]], 1); n /= np.linalg.norm(n, axis=1)[:, None]; s = np.sign(((p - c) * n).sum(1)); n *= s[:, None]; return np.c_[n, -(n * p).sum(1)]
@njit(inline='always')
def cvx(P, u, v, k):
    d = -1e9
    for i in range(P.shape[0]):
        e = P[i, 0] * u + P[i, 1] * v + P[i, 2]; d = e if d < -1e8 else smax(d, e, k)
    return d
# side windows (z, y): door, rear quarter
DOORW = [(-.540, .893), (-.062, 1.262), (-.010, 1.279), (.548, 1.283), (.540, .886)]; QUARTW = [(.606, .890), (.612, 1.262), (.640, 1.279), (.880, 1.279), (.915, 1.262), (1.262, .890)]
W1, W2 = poly(*DOORW), poly(*QUARTW)
@njit
def cab(x, y, z, T):
    X = sabs(x, .002); s = z - (.24 - .14 * sst(.90, 1.30, y)) * X * X * (1 - sst(-.10, .30, z)); r = at(T, cR, s) - (.055 + .050 * sst(1.0, 1.25, z)) * X * X; g = (at(T, cR, s + .01) - at(T, cR, s - .01)) / .02
    w = .731 - LEAN * (y - BELT) - .028 * sst(1.45, 1.95, z); q = min(cvx(W1, z, y, .02), cvx(W2, z, y, .02)); w -= .009 * sst(.007, -.007, q)
    d = smax((y - r) / math.sqrt(1 + 1.1 * g * g), (X - w) * .914, .040); return max(smax(d, (z - tail(X, y, T)) * .95, .010), .74 - y)
# openings round the wheels (z, y)
ARCH_F = poly((-1.500, -.1), (-1.497, .185), (-1.480, .317), (-1.432, .447), (-1.355, .562), (-1.262, .630), (-1.15, .664), (-1.04, .666), (-.93, .634), (-.848, .577), (-.782, .487), (-.743, .37), (-.732, .24), (-.732, -.1))
ARCH_R = poly((.772, -.1), (.773, .21), (.786, .338), (.806, .435), (.848, .517), (.918, .580), (1.008, .621), (1.10, .634), (1.208, .624), (1.304, .585), (1.385, .511), (1.44, .415), (1.471, .317), (1.488, .28), (1.50, -.1))
@njit
def whole(x, y, z, T):
    d = smin(fus(x, y, z, T), cab(x, y, z, T), .012)
    if z < -.3: d = smin(min(d, bump(x, y, z, T)), smin(ff(x, y, z, T), ramp(x, y, z, T), .020), .030)
    if z > .2: d = smin(d, rf(x, y, z, T), .016)
    return smin(d, sill(x, y, z, T), .010)
@njit
def holes(x, y, z, T):
    """Wheel wells: the opening one sees, and behind it more room for the steered or rising wheel."""
    X = abs(x); e = cvx(ARCH_F if z < 0 else ARCH_R, z, y, .03); return min(max(e, .555 - X), max(max(e - .040, .500 - X), X - (.870 - 1.2 * max(z + .775, 0.) if z < 0 else .880)))
@njit
def body(x, y, z, T): return smax(whole(x, y, z, T), -holes(x, y, z, T), .006)
BODY, WHOLE, CAB, FUS = vec(body), vec(whole), vec(cab), vec(fus)
X, Y, Z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2]); mn, mx = (lambda *a: np.minimum.reduce(np.broadcast_arrays(*a))), (lambda *a: np.maximum.reduce(np.broadcast_arrays(*a)))
pts = lambda f: (lambda P: f.pts(np.ascontiguousarray(P), TAB))
def inpoly(p, r=.02):
    """Signed distance to a closed rounded outline, positive inside."""
    O = outline(p, r, .008); A, B = O, np.roll(O, -1, 0); lo, hi = O.min(0) - .05, O.max(0) + .05
    def f(Q):
        full = np.full(len(Q), -.05); I = np.nonzero(((Q > lo) & (Q < hi)).all(1))[0]; q = Q[I]; out = np.empty(len(q))
        for s in range(0, len(q), 4000):
            k = q[s:s + 4000, None]; e = B - A; t = np.clip(((k - A) * e).sum(2) / (e * e).sum(1), 0, 1); d = np.sqrt((((k - A) - t[..., None] * e) ** 2).sum(2).min(1)); y0, y1 = A[:, 1], B[:, 1]; c = ((y0 > k[:, :, 1]) != (y1 > k[:, :, 1])) & (k[:, :, 0] < A[:, 0] + (k[:, :, 1] - y0) * e[:, 0] / np.where(e[:, 1] == 0, 1e-12, e[:, 1])); out[s:s + 4000] = np.where(c.sum(1) % 2, d, -d)
        full[I] = out; return full
    return f
