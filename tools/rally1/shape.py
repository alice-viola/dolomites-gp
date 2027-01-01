"""Bodies of the two cars of the highest rally class: hatchbacks with box-shaped wings round the wheels. Made after photos: the cameras of five or six views and the points seen in them were solved together, with the known wheelbase and width; the curves below go through those points. One implicit surface, two sets of curves, on the kernel of tools/car/geo.py."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]; sys.path += [os.path.normpath(os.path.join(HERE, p)) for p in ('../rally', '../car')]
import numpy as np
from numba import njit
from geo import *
import dims as D
ZF, ZR, RF, RR, HY = D.ZF, D.ZR, D.RF, D.RR, D.HY
ROWS = {}
def row(n, hy, zu, s=.03): ROWS[n] = curve(*(hy if HY else zu), s=s)                     # along the car
def prof(n, hy, zu, s=3.):                                                               # over a height or a half width, 0 to 5 m in steps of 5 mm
    p = np.array(hy if HY else zu, float); ROWS[n] = gaussian_filter1d(PchipInterpolator(p[:, 0], p[:, 1])(np.clip((np.arange(NZ) - 1) * .005, p[0, 0], p[-1, 0])), s, mode='nearest')
# lower body: height in the middle and at x = .74, crease along the flank: its height, half width there
row('hC', [(-2.4, .50), (-2.10, .600), (-2.03, .655), (-1.92, .712), (-1.75, .768), (-1.50, .826), (-1.25, .873), (-1.05, .903), (-.8, .918), (0, .925), (1.0, .93), (2.2, .93)],
          [(-2.4, .48), (-2.20, .585), (-2.12, .632), (-2.00, .692), (-1.80, .760), (-1.50, .822), (-1.25, .868), (-1.05, .905), (-.8, .940), (0, .955), (1.0, .96), (2.2, .96)], s=.035)
row('hE', [(-2.4, .36), (-2.05, .470), (-1.90, .560), (-1.70, .648), (-1.50, .712), (-1.25, .788), (-1.02, .856), (-.8, .886), (-.3, .902), (.3, .915), (.9, .930), (1.2, .925), (1.45, .880), (1.65, .835), (2.2, .82)],
          [(-2.4, .36), (-2.10, .490), (-1.95, .575), (-1.75, .675), (-1.50, .772), (-1.25, .840), (-1.02, .893), (-.8, .925), (-.3, .950), (.3, .978), (.9, 1.000), (1.2, .960), (1.45, .880), (1.65, .810), (2.2, .78)], s=.05)
row('yK', [(-2.2, .66), (-1.2, .715), (-.6, .738), (.3, .772), (1.1, .812), (1.9, .83)], [(-2.2, .68), (-1.2, .74), (-.6, .765), (.3, .800), (.9, .835), (1.3, .83), (1.9, .80)], s=.10)
row('wK', [(-2.2, .850), (-1.0, .856), (-.3, .862), (.4, .862), (1.0, .852), (1.4, .832), (1.7, .805), (2.1, .77)], [(-2.2, .850), (-1.0, .850), (-.3, .856), (.3, .852), (.7, .828), (1.1, .800), (1.4, .778), (1.7, .745), (2.1, .70)], s=.10)
# glasshouse: roof in the middle, half width at the belt, lean of the sides
row('cR', [(-1.60, .46), (-1.34, .765), (-1.10, .915), (-.88, 1.034), (-.64, 1.160), (-.46, 1.245), (-.32, 1.300), (-.12, 1.342), (.15, 1.366), (.45, 1.374), (.80, 1.365), (1.10, 1.346), (1.35, 1.318), (1.55, 1.288), (1.9, 1.22)],
          [(-1.60, .50), (-1.36, .795), (-1.12, .945), (-.90, 1.060), (-.68, 1.168), (-.50, 1.244), (-.36, 1.288), (-.16, 1.328), (.10, 1.351), (.38, 1.354), (.70, 1.338), (1.00, 1.300), (1.25, 1.250), (1.45, 1.195), (1.9, 1.02)], s=.045)
row('cW', [(-1.4, .705), (-.95, .742), (-.4, .772), (.2, .780), (.8, .772), (1.1, .758), (1.3, .738), (1.46, .706), (1.62, .645), (1.78, .55), (2.0, .42)], [(-1.4, .700), (-.95, .738), (-.4, .768), (.15, .772), (.5, .752), (.8, .716), (1.05, .672), (1.25, .628), (1.42, .578), (1.60, .505), (1.9, .38)], s=.06)
row('cL', [(-1.2, .50), (0, .50), (1.0, .48), (1.8, .50)], [(-1.2, .50), (0, .52), (.7, .50), (1.8, .46)], s=.08)
# wings round the wheels: height of the edge on top, half width
row('fT', [(-2.1, .30), (-1.80, .520), (-1.66, .640), (-1.54, .712), (-1.40, .758), (-1.16, .796), (-.90, .832), (-.6, .86)], [(-2.2, .36), (-1.95, .560), (-1.78, .690), (-1.64, .772), (-1.46, .828), (-1.25, .854), (-1.00, .866), (-.80, .868), (-.5, .86)], s=.02)
row('rT', [(.7, .50), (.92, .735), (1.04, .782), (1.25, .802), (1.50, .805), (1.75, .800), (2.1, .790)], [(.55, .30), (.80, .480), (.93, .640), (1.06, .745), (1.22, .792), (1.42, .788), (1.62, .758), (1.9, .725)], s=.025)
row('rW', [(.6, .83), (.88, .905), (1.02, .9375), (1.72, .9375), (1.86, .925), (2.1, .88)], [(.35, .80), (.70, .852), (.92, .905), (1.10, .9345), (1.58, .9375), (1.76, .922), (1.90, .88), (2.0, .84)], s=.03)
# front and rear face: plan, then how far it leans, in the middle and at the corner
prof('nP', [(0, -2.055), (.35, -2.038), (.50, -1.998), (.62, -1.945), (.74, -1.880), (.82, -1.822), (.88, -1.768), (.92, -1.712), (1.0, -1.52)], [(0, -2.115), (.25, -2.098), (.42, -2.050), (.58, -1.985), (.72, -1.922), (.80, -1.872), (.87, -1.815), (.92, -1.755), (1.0, -1.55)])
prof('nA', [(0, .10), (.16, .035), (.26, .0), (.45, .0), (.56, .010), (.64, .035), (.72, .08), (.80, .16), (1.0, .42)], [(0, .12), (.16, .055), (.25, .030), (.36, .024), (.47, .010), (.53, .0), (.60, .004), (.66, .024), (.72, .065), (.80, .16), (1.0, .42)], 4.)
prof('nB', [(0, .02), (.16, .0), (.24, .012), (.34, .060), (.46, .068), (.54, .078), (.64, .155), (.74, .260), (.9, .46)], [(0, .05), (.17, .0), (.24, .012), (.34, .060), (.46, .085), (.56, .105), (.66, .165), (.76, .270), (.9, .44)], 4.)
prof('tP', [(0, 1.985), (.40, 1.980), (.60, 1.965), (.74, 1.930), (.84, 1.880), (.90, 1.825), (.935, 1.750), (1.0, 1.48)], [(0, 1.930), (.35, 1.924), (.55, 1.900), (.70, 1.860), (.80, 1.808), (.88, 1.735), (.93, 1.650), (1.0, 1.40)])
prof('tA', [(0, -.16), (.18, -.050), (.28, -.010), (.38, .0), (.56, .0), (.66, -.012), (.71, -.045), (.76, -.090), (.82, -.118), (.92, -.130), (1.05, -.20), (1.3, -.45)], [(0, -.16), (.18, -.060), (.28, -.020), (.38, .0), (.62, .0), (.685, -.004), (.705, -.040), (.735, -.100), (.79, -.132), (.86, -.155), (.96, -.170), (1.06, -.245), (1.3, -.52)], 2.4)
prof('hT', [(.80, 1.848), (.94, 1.840), (1.00, 1.800), (1.10, 1.712), (1.20, 1.618), (1.30, 1.520), (1.40, 1.42)], [(.78, 1.735), (.96, 1.725), (1.02, 1.668), (1.10, 1.570), (1.20, 1.438), (1.30, 1.305), (1.40, 1.17)], 4.)          # hatch: where it ends at a height
TAB = np.stack([ROWS[n] for n in ROWS]); hC, hE, yK, wK, cR, cW, cL, fT, rT, rW, nP, nA, nB, tP, tA, hT = range(len(ROWS))
YB, WF, FEND, FLEAN, FR, RRD, LOW = (.920, .9375, -.895, -.02, .020, .020, .150) if HY else (.965, .9375, -.860, .10, .016, .012, .165)      # belt, half width over the wings, where the front ones end and how that edge leans, rounding of their upper edges, underside
@njit(inline='always')
def at(T, r, z): i, f = tix(z); return tv(T, r, i, f)
@njit(inline='always')
def pr(T, r, v): t = max(v, 0.) / .005 + 1; i = min(max(int(t), 1), NZ - 3); return tv(T, r, i, t - i)
@njit(inline='always')
def pos(t, r):
    """max(t, 0) with a soft corner of half width r"""
    if t <= -r: return 0.
    if t >= r: return t
    u = (t + r) / (2 * r); return 2 * r * u * u * u * (1 - .5 * u)
@njit
def nose(X, y, T): s = sst(.38, .78, X); return pr(T, nP, min(X, 1.)) + pr(T, nA, y) * (1 - s) + pr(T, nB, y) * s
@njit
def tail(X, y, T): return pr(T, tP, min(X, 1.)) + pr(T, tA, y)
@njit
def htop(X, z, T): c = at(T, hC, z); e = at(T, hE, z); q = X / .74; return c + (e - c) * q * q * (.50 + .50 * q * q)
@njit
def flank(y, z, T):
    """Half width of the body: crease along the doors, a hollow below it, full again above the sill."""
    k = at(T, yK, z); u = k - y; m = sst(-1.1, -.7, z) * (1 - sst(.55, 1.05, z)); h = .024 if HY else .034; return at(T, wK, z) - .62 * pos(-u, .012) - h * sst(-.01, .09, u) * (1 - sst(.16, .42, u)) * m - .30 * pos(.27 - y, .05)
@njit(inline='always')
def under(X, z):
    """Lower edge of the rear bumper, above the diffuser."""
    return (.10 + .105 * sst(1.60, 1.78, z)) if HY else (.10 + (.235 + .125 * (1 - min(X / .9, 1.) ** 2)) * sst(1.62, 1.82, z))
@njit
def fus(x, y, z, T):
    X = sabs(x, .002); t = htop(X, z, T); g = (htop(X, z + .004, T) - t) / .004; d = smax((y - t) / math.sqrt(1 + g * g), X - flank(y, z, T), .050); d = smax(d, (nose(X, y, T) - z) * .90, .035); d = smax(d, (z - tail(X, y, T)) * .90, .035); return smax(d, max(LOW - .060 * sst(-1.62, -1.80, z), under(X, z)) - y, .010)
@njit
def ff(x, y, z, T):
    """Front wing: a box round the wheel, flat on top, that runs out into the bumper and ends in an upright edge before the door."""
    X = abs(x); t = at(T, fT, z); w = WF - .20 * pos(.20 - y, .03); d = smax(X - w, y - t - .02 * (WF - X), FR * 2.2); d = smax(d, (nose(X, y, T) + .006 - z) * .85, .030); d = smax(d, z - FEND - FLEAN * (y - .5), .008); d = smax(d, .55 - X, .03); return smax(d, LOW - .060 * sst(-1.62, -1.80, z) - y, .010)
@njit
def rf(x, y, z, T):
    """Rear wing: grows out of the door, flat shelf on top, runs round the corner into the bumper."""
    X = abs(x); t = at(T, rT, z); w = at(T, rW, z) - .12 * pos(.28 - y, .04); d = smax(X - w, (y - t - (.16 if HY else .13) * (WF - X)) * .97, RRD * 2.2); q = .62 * sst(.74, .84, X) if HY else 0.; d = smax(d, (z - tail(X, y, T) + q * pr(T, tA, y) * sst(.56, .66, y) - .002) * .85, .030); d = smax(d, .55 - X, .03); d = smax(d, (.70 if HY else .45) - z, .03); return smax(d, max(.165, under(X, z)) - y, .012)
@njit
def cab(x, y, z, T):
    X = sabs(x, .002); s = z - .48 * X * X * (1 - sst(-.55, .25, z)); r = at(T, cR, s) - .090 * X * X; g = (at(T, cR, s + .01) - at(T, cR, s - .01)) / .02; w = at(T, cW, z); l = at(T, cL, z)
    d = smax((y - r) / math.sqrt(1 + 1.4 * g * g), (X - w + l * (y - YB)) / math.sqrt(1 + l * l), .095 if HY else .120); return max(smax(d, (z - pr(T, hT, y) + .20 * X * X) * .76, .045), .70 - y)
def poly(*p):
    """Convex outline as half planes (a, b, c): a u + b v + c, positive outside."""
    p = np.array(p, float); c = p.mean(0); q = np.roll(p, -1, 0); d = q - p; n = np.stack([d[:, 1], -d[:, 0]], 1); n /= np.linalg.norm(n, axis=1)[:, None]; s = np.sign(((p - c) * n).sum(1)); n *= s[:, None]; return np.c_[n, -(n * p).sum(1)]
@njit(inline='always')
def cvx(P, u, v, k):
    d = -1e9
    for i in range(P.shape[0]):
        e = P[i, 0] * u + P[i, 1] * v + P[i, 2]; d = e if d < -1e8 else smax(d, e, k)
    return d
# openings round the wheels (z, y); the one behind the silver car's front wheel stays open down to the sill
ARCH_F = poly((-1.716, -.1), (-1.718, .240), (-1.690, .400), (-1.615, .560), (-1.500, .664), (-1.330, .705), (-1.180, .688), (-1.070, .612), (-1.000, .500), (-.948, .360), (-.935, .250), (-.935, -.1)) if HY else poly((-1.700, -.1), (-1.712, .270), (-1.690, .420), (-1.625, .580), (-1.505, .710), (-1.350, .770), (-1.180, .780), (-1.030, .742), (-.935, .640), (-.880, .480), (-.850, .300), (-.850, -.1))
ARCH_R = poly((.905, -.1), (.912, .300), (.955, .500), (1.030, .640), (1.140, .716), (1.290, .735), (1.430, .718), (1.560, .635), (1.655, .490), (1.705, .320), (1.710, -.1)) if HY else poly((.900, -.1), (.905, .280), (.965, .450), (1.045, .610), (1.150, .708), (1.290, .740), (1.430, .724), (1.560, .640), (1.650, .490), (1.690, .330), (1.692, -.1))
@njit
def whole(x, y, z, T): d = smin(fus(x, y, z, T), cab(x, y, z, T), .026); d = smin(d, ff(x, y, z, T), .018 if HY else .034) if z < -.3 else d; return smin(d, rf(x, y, z, T), .035 if HY else .038) if z > .2 else d
@njit
def holes(x, y, z, T):
    """Wheel wells: the opening one sees, and behind it more room for the steered or rising wheel."""
    X = abs(x); e = cvx(ARCH_F if z < 0 else ARCH_R, z, y, .03); return min(max(e, .575 - X), max(e - .028, .520 - X, X - .800))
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
