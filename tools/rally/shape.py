"""Body of the rally car: a small five-door hatchback with wide arches, made after a photo: its camera was fitted to the wheels and to pairs of points, then the outlines were measured on it. Implicit surfaces on the kernel of tools/car/geo.py.
Metres, x right, y up, -z forward, origin on the ground half way between the axles."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(HERE, '../car')) if p not in sys.path]
import numpy as np
from numba import njit
from geo import *
import dims as D
ZF, ZR, RF, RR = D.ZF, D.ZR, D.RF, D.RR
ROWS = {}
def row(n, *p, s=.03): ROWS[n] = curve(*p, s=s)
# lower body: height in the middle and at x = .72, height and half width of the crease along the flank
row('hC', (-2.3, .50), (-1.95, .612), (-1.85, .648), (-1.656, .702), (-1.45, .760), (-1.25, .812), (-1.10, .842), (-.9, .862), (0, .870), (1.0, .872), (2.2, .872), s=.05)
row('hE', (-2.3, .40), (-1.95, .500), (-1.80, .566), (-1.60, .640), (-1.40, .702), (-1.15, .764), (-.9, .815), (-.5, .842), (0, .852), (.8, .868), (1.10, .856), (1.30, .806), (1.50, .752), (1.75, .735), (2.2, .73), s=.05)
row('yK', (-2.2, .640), (-1.5, .676), (-.9, .706), (0, .742), (1.15, .786), (1.9, .806), s=.10)
row('wK', (-2.2, .860), (-1.5, .865), (-.9, .862), (-.3, .862), (.4, .862), (1.0, .856), (1.5, .835), (1.9, .805), s=.10)
# glasshouse: roof line in the middle, half width at the belt (y = .86), lean of the sides, rounding of the roof edge
row('cR', (-1.60, .40), (-1.35, .720), (-1.13, .846), (-.90, .964), (-.65, 1.092), (-.45, 1.190), (-.30, 1.252), (-.10, 1.300), (.15, 1.322), (.45, 1.326), (.80, 1.312), (1.10, 1.286), (1.35, 1.252), (1.8, 1.17), s=.05)
row('cW', (-1.3, .700), (-.9, .735), (-.4, .758), (.2, .762), (.8, .752), (1.1, .741), (1.3, .722), (1.42, .698), (1.55, .642), (1.70, .550), (1.9, .43), s=.06)
row('cL', (-1.2, .48), (0, .47), (1.0, .47), (1.8, .50), s=.08)
_f = np.array([(0, -1.964), (.20, -1.956), (.36, -1.928), (.50, -1.868), (.60, -1.800), (.70, -1.712), (.76, -1.650), (.81, -1.592), (.845, -1.545), (.88, -1.48), (1.0, -1.15)]); ROWS['nF'] = gaussian_filter1d(PchipInterpolator(_f[:, 0], _f[:, 1])(np.clip((np.arange(NZ) - 1) * .005, 0, 1.)), 4., mode='nearest')
TAB = np.stack([ROWS[n] for n in ROWS]); hC, hE, yK, wK, cR, cW, cL, nF = range(len(ROWS))
@njit(inline='always')
def at(T, r, z): i, f = tix(z); return tv(T, r, i, f)
@njit(inline='always')
def pos(t, r):
    """max(t, 0) with a soft corner of half width r"""
    if t <= -r: return 0.
    if t >= r: return t
    u = (t + r) / (2 * r); return 2 * r * u * u * u * (1 - .5 * u)
@njit
def nose(X, y, T):
    """Front face: leans back above the lower intake, the chin sticks out."""
    t = min(X, .99) / .005 + 1; i = min(max(int(t), 1), NZ - 3); f = t - i; return T[nF, i] * (1 - f) + T[nF, i + 1] * f + .41 * pos(y - .44, .05) - .24 * pos(.33 - y, .05) * (1 - sst(.20, .70, X)) + .15 * pos(.40 - y, .06) * sst(.50, .80, X)
@njit
def tail(X, y): u = max(X - .42, 0.); return 1.850 - 1.6 * u * u - .40 * pos(y - .60, .11) - .20 * pos(.36 - y, .05)
@njit
def htop(X, z, T): c = at(T, hC, z); e = at(T, hE, z); q = X / .72; return c + (e - c) * q * q * (.55 + .45 * q * q)
@njit
def flank(y, z, T):
    """Half width of the body: a crease along the doors, a hollow below it, full again above the sill."""
    k = at(T, yK, z); u = k - y; return at(T, wK, z) - .60 * pos(-u, .009) - .030 * sst(-.002, .060, u) * (1 - sst(.09, .33, u)) * sst(-1.1, -.7, z) * (1 - sst(.75, 1.15, z)) - .22 * pos(.30 - y, .05)
@njit
def fus(x, y, z, T):
    X = sabs(x, .002); t = htop(X, z, T); g = (htop(X, z + .004, T) - t) / .004; d = smax((y - t) / math.sqrt(1 + g * g), X - flank(y, z, T), .045); d = smax(d, (nose(X, y, T) - z) * .90, .045); d = smax(d, (z - tail(X, y)) * .90, .04); return smax(d, .150 - .034 * sst(-1.50, -1.62, z) - y, .010)
@njit
def ff(x, y, z, T):
    """Front arch: a wide box round the wheel that runs out into the bumper and ends in a step before the door."""
    X = abs(x); w = .898 - 1.5 * pos(y - .690 - .10 * (z + 1.1), .040) - .80 * pos(-1.45 - z, .06); d = smax(X - w, (nose(X, y, T) + .035 - z) * .80, .04); d = smax(d, z + .800 - .20 * (y - .50) - .30 * pos(.40 - y, .03), .008); d = smax(d, y - htop(X, z, T) + .035, .04); d = smax(d, .55 - X, .03); return smax(d, .150 - y, .012)
@njit
def rf(x, y, z, T):
    """Rear arch: swells out of the rear door, flat shelf on top, tapers towards the tail."""
    X = abs(x); w = .906 - 1.8 * pos(y - .728, .022) - .30 * pos(1.05 - z, .10) - .80 * pos(z - 1.45 + .5 * (y - .58), .10) - 1.3 * pos(.390 - y, .03) * sst(1.20, 1.30, z); d = X - w; d = smax(d, (z - tail(X, y) + .02) * .80, .05); d = smax(d, .55 - X, .03); d = smax(d, .60 - z, .03); return smax(d, .150 + .25 * pos(.95 - z, .05) - y, .012)
@njit
def hatch(X, y): return 1.700 - .64 * (y - .860) - .18 * X * X
@njit
def cab(x, y, z, T):
    X = sabs(x, .002); s = z - .50 * X * X * (1 - sst(-.55, .25, z)); r = at(T, cR, s) - .085 * X * X; g = (at(T, cR, s + .01) - at(T, cR, s - .01)) / .02; w = at(T, cW, z); l = at(T, cL, z)
    d = smax((y - r) / math.sqrt(1 + 1.4 * g * g), (X - w + l * (y - .860)) / math.sqrt(1 + l * l), .085); return max(smax(d, (z - hatch(X, y)) * .84, .05), .64 - y)
def poly(*p):
    """Convex outline as half planes (a, b, c): a u + b v + c, positive outside."""
    p = np.array(p, float); c = p.mean(0); q = np.roll(p, -1, 0); d = q - p; n = np.stack([d[:, 1], -d[:, 0]], 1); n /= np.linalg.norm(n, axis=1)[:, None]; s = np.sign(((p - c) * n).sum(1)); n *= s[:, None]; return np.c_[n, -(n * p).sum(1)]
@njit(inline='always')
def cvx(P, u, v, k):
    d = -1e9
    for i in range(P.shape[0]):
        e = P[i, 0] * u + P[i, 1] * v + P[i, 2]; d = e if d < -1e8 else smax(d, e, k)
    return d
# openings round the wheels (z, y): no circles, flat on top with a corner behind (front) and a long slope in front (rear)
ARCH_F = poly((-1.580, -.1), (-1.602, .300), (-1.516, .540), (-1.428, .628), (-1.300, .672), (-1.170, .686), (-.985, .678), (-.925, .632), (-.845, .470), (-.790, .330), (-.790, -.1))
ARCH_R = poly((.835, -.1), (.835, .270), (.890, .455), (.950, .560), (1.030, .634), (1.130, .682), (1.240, .703), (1.400, .692), (1.460, .645), (1.540, .470), (1.600, .300), (1.600, -.1))
@njit
def lip(x, y, z):
    """Flat band round the openings, with an edge where it meets the body."""
    X = abs(x); f = z < 0; e = cvx(ARCH_F if f else ARCH_R, z, y, .03); c = .030 if f else .038; w = (.902 if f else .910) - .25 * max(e, 0.) - 2.2 * pos(e - c, .006)
    w -= .80 * pos(-1.43 - z, .06) + 1.1 * pos(.50 - y, .06) * sst(-1.20, -1.30, z) if f else 1.3 * pos(.390 - y, .03) * sst(1.20, 1.30, z) + 1.3 * pos(.25 - y, .03)
    return max((X - w) * .8, -.03 - e, (e - c - .035) * .9, .70 - X, .150 - y, (z + .800 - .20 * (y - .50)) if f else -1.)
@njit
def whole(x, y, z, T): d = smin(fus(x, y, z, T), cab(x, y, z, T), .022); d = smin(d, ff(x, y, z, T), .035) if z < -.3 else d; d = smin(d, rf(x, y, z, T), .045) if z > .3 else d; return smin(d, lip(x, y, z), .008) if abs(x) > .6 else d
@njit
def holes(x, y, z, T):
    """Wheel wells: the opening one sees, and behind it more room for the steered or rising wheel."""
    X = abs(x); e = cvx(ARCH_F if z < 0 else ARCH_R, z, y, .03); return min(max(e, .560 - X), max(e - .030, .505 - X, X - .775))
@njit
def body(x, y, z, T): return smax(whole(x, y, z, T), -holes(x, y, z, T), .010)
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
