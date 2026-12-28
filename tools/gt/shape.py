"""The GT car "Carega", an own design: a narrow fuselage with a teardrop cabin and four wings that stand off it. Implicit surfaces on the kernel of tools/car/geo.py.
Metres, x right, y up, -z forward, origin on the ground half way between the axles."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../car')]
import numpy as np
from numba import njit
from geo import *
import dims as D
ZF, ZR, RF, RR = -1.25, 1.25, .342, .355; WF, WR = .300, .325; XF, XR = .838, .842          # axles, radius, width and middle of the tyres
ROWS = {}
def row(n, *p, s=.03): ROWS[n] = curve(*p, s=s)
# fuselage: height in the middle and at x = .75, half width at y = .5
row('hC', (-2.3, .420), (-2.12, .515), (-1.9, .585), (-1.6, .652), (-1.25, .712), (-.95, .765), (-.7, .802), (0, .820), (.5, .830), (.9, .845), (1.3, .858), (1.7, .866), (2.2, .862), s=.05)
row('hE', (-2.3, .395), (-2.12, .475), (-1.9, .520), (-1.6, .562), (-1.25, .602), (-.95, .652), (-.7, .700), (0, .742), (.5, .768), (.9, .792), (1.3, .806), (1.7, .812), (2.2, .806), s=.05)
row('hW', (-2.3, .960), (-1.75, .960), (-1.4, .890), (-1.0, .820), (-.6, .826), (0, .848), (.5, .840), (.9, .820), (1.5, .800), (2.2, .800), s=.05)
# front wing: crest, half width
row('fT', (-2.3, .355), (-2.18, .462), (-2.05, .568), (-1.9, .652), (-1.7, .726), (-1.5, .776), (-1.25, .800), (-1.0, .792), (-.80, .768), (-.5, .72), s=.04)
row('fW', (-2.3, .955), (-2.0, .975), (-1.7, .992), (-1.25, 1.000), (-.95, .996), (-.6, .985), s=.05)
# rear wing
row('rT', (.30, .752), (.55, .806), (.80, .858), (1.05, .896), (1.3, .912), (1.6, .908), (1.9, .888), (2.2, .856), s=.05)
row('rW', (.30, .955), (.60, .984), (.95, 1.004), (1.25, 1.010), (1.7, 1.002), (2.0, .985), (2.2, .965), s=.05)
# cabin: roof line, half width at y = .82, lean of the sides, rounding of the edge
row('cR', (-1.10, .680), (-.92, .762), (-.75, .858), (-.55, .966), (-.35, 1.062), (-.15, 1.130), (.02, 1.160), (.18, 1.170), (.35, 1.166), (.60, 1.142), (.90, 1.094), (1.2, 1.036), (1.5, .975), (1.8, .915), (2.05, .870), (2.2, .84), s=.05)
row('cW', (-1.1, .610), (-.70, .680), (-.35, .728), (0, .738), (.30, .706), (.60, .600), (.90, .478), (1.2, .360), (1.5, .262), (1.8, .195), (2.2, .150), s=.06)
row('cL', (-1.1, .46), (0, .44), (.6, .46), (1.0, .55), (1.6, .60), (2.2, .6), s=.06)
row('cK', (-1.1, .16), (.2, .17), (.9, .13), (1.6, .08), (2.2, .06), s=.06)
_f = np.array([(0, -2.235), (.2, -2.232), (.4, -2.214), (.6, -2.172), (.75, -2.115), (.85, -2.055), (.93, -1.97), (1.0, -1.84)]); ROWS['nF'] = gaussian_filter1d(PchipInterpolator(_f[:, 0], _f[:, 1])(np.clip((np.arange(NZ) - 1) * .005, 0, 1.)), 3., mode='nearest')
R = {n: i for i, n in enumerate(ROWS)}; TAB = np.stack([ROWS[n] for n in ROWS]); hC, hE, hW, fT, fW, rT, rW, cR, cW, cL, cK, nF = range(len(R))
@njit(inline='always')
def at(T, r, z): i, f = tix(z); return tv(T, r, i, f)
@njit(inline='always')
def pos(t, r):
    """max(t, 0) with a soft corner of half width r"""
    if t <= -r: return 0.
    if t >= r: return t
    u = (t + r) / (2 * r); return 2 * r * u * u * u * (1 - .5 * u)
def poly(*p):
    """Convex outline as half planes (a, b, c): a u + b v + c, positive outside."""
    p = np.array(p, float); c = p.mean(0); q = np.roll(p, -1, 0); d = q - p; n = np.stack([d[:, 1], -d[:, 0]], 1); n /= np.linalg.norm(n, axis=1)[:, None]; s = np.sign(((p - c) * n).sum(1)); n *= s[:, None]; return np.c_[n, -(n * p).sum(1)]
@njit(inline='always')
def cvx(P, u, v, k):
    d = -1e9
    for i in range(P.shape[0]):
        e = P[i, 0] * u + P[i, 1] * v + P[i, 2]; d = e if d < -1e8 else smax(d, e, k)
    return d
@njit
def nose(X, y, T):
    t = min(X, .99) / .005 + 1; i = min(max(int(t), 1), NZ - 3); f = t - i; return T[nF, i] * (1 - f) + T[nF, i + 1] * f + .30 * pos(y - .37, .04) + .12 * pos(.30 - y, .04)
@njit
def tail(X, y): u = max(X - .55, 0.); return 2.110 - .22 * u * u + .30 * pos(y - .800, .02) - .14 * pos(.800 - y, .02)
@njit
def htop(X, z, T): c = at(T, hC, z); e = at(T, hE, z); q = X / .75; return c + (e - c) * q * q
@njit
def fus_x(y, z, T): k = sst(-1.05, -.75, z); c = .600 + .05 * z; u = clamp((c - y) / .38, 0., 1.); return at(T, hW, z) + .022 * k - .30 * pos(y - c, .018) - k * .085 * math.sin(math.pi * u ** .75) ** 1.3 + k * .030 * sst(.26, .16, y)
@njit
def fus(x, y, z, T):
    X = sabs(x, .002); t = htop(X, z, T); g = (htop(X, z + .004, T) - t) / .004; d = smax((y - t) / math.sqrt(1 + g * g), X - fus_x(y, z, T), .05); d = smax(d, (nose(X, y, T) - z) * .93, .05); d = smax(d, (z - tail(X, y)) * .96, .03); return smax(d, .085 - y, .012)
@njit
def fw(x, y, z, T):
    """Front wing: sharp crest, falls to the bonnet inside, ends behind the wheel with a slanting edge."""
    X = abs(x); t = at(T, fT, z); g = (at(T, fT, z + .004) - t) / .004; t -= .62 * pos(.800 - X, .022) + .10 * pos(X - .800, .022); w = at(T, fW, z) - .24 * pos(y - .60, .05) - .10 * pos(.42 - y, .06)
    d = smax((y - t) / math.sqrt(1 + g * g + .05), X - w, .055); d = smax(d, (nose(X, y, T) - z) * .90, .05); d = smax(d, (z + .765 - .20 * (y - .40)) * .98, .012); d = smax(d, .56 - X, .05); return smax(d, .100 - y, .012)
@njit
def rw(x, y, z, T):
    """Rear wing: starts as a blade beside the door, full over the wheel, cut off at the tail."""
    X = abs(x); t = at(T, rT, z); g = (at(T, rT, z + .004) - t) / .004; t -= .30 * pos(.800 - X, .022) + .16 * pos(X - .800, .022); w = at(T, rW, z) - .26 * pos(y - .66, .05) - .10 * pos(.42 - y, .06)
    d = smax((y - t) / math.sqrt(1 + g * g + .03), X - w, .055); d = smax(d, (.455 + .42 * (.80 - y) - z) * .92, .012); d = smax(d, (z - tail(X, y)) * .96, .025); d = smax(d, .58 - X, .05); d = smax(d, .100 - y, .012); return smax(d, min(.405 - y, z - 1.40), .02) if z > 1.2 else d
@njit
def cab(x, y, z, T):
    X = sabs(x, .002); q = min(X / .72, .97); s = z - .46 * (1 - math.sqrt(1 - q * q)) * (1 - sst(-.80, .10, z)); r = at(T, cR, s) - .10 * X * X; g = (at(T, cR, s + .01) - at(T, cR, s - .01)) / .02; w = at(T, cW, z); l = at(T, cL, z)
    return max(smax((y - r) / math.sqrt(1 + 1.5 * g * g), (X - w + l * (y - .82)) / math.sqrt(1 + l * l), at(T, cK, z)), .70 - y, z - 2.10)
@njit
def whole(x, y, z, T): d = smin(fus(x, y, z, T), cab(x, y, z, T), .035); return smin(smin(d, fw(x, y, z, T), .030), rw(x, y, z, T), .030)
# ---- openings
MOUTH = poly((-.60, .130), (.60, .130), (.44, .372), (-.44, .372)); DUCT = poly((.665, .130), (.900, .150), (.925, .400), (.560, .372)); BON = poly((.055, -1.180), (.440, -1.330), (.500, -1.560), (.085, -1.440)); EXIT = poly((-.70, .470), (.70, .470), (.800, .770), (-.800, .770)); BACK = poly((.806, .462), (.940, .462), (.945, .690), (.880, .690))
@njit
def holes(x, y, z, T):
    """What is taken out of the body, negative inside."""
    X = abs(x); d = 1.
    if z < -.5:
        n = nose(X, y, T); d = min(d, max(cvx(MOUTH, x, y, .02), z - n - .26)); d = min(d, max(cvx(DUCT, X, y, .02), z - n - .22))
        t = htop(X, z, T); d = min(d, max(cvx(BON, X, z, .02), t - .085 * sst(-1.20, -1.50, z + .28 * X * 0) - .006 - y, y - t - .05))          # radiator outlet on the bonnet: deep in front, runs out towards the windscreen
        u, v = z - ZF, y - RF; r = math.hypot(u, v); d = min(d, max(r - RF - .044, .585 - X)); d = min(d, max(X - .968, .868 - X, abs(y - .43) - .27, abs(z + .90) - .22))          # wheel arch; its outlet behind the wheel
        if y > .6 and X > .66:
            for k in range(5):
                zc = -1.42 + .068 * k; d = min(d, max(abs(z - zc - .14 * (X - .8)) - .0170, abs(X - .790) - .078, at(T, fT, z) - .055 - y))
    else:
        u, v = z - ZR, y - RR; r = math.hypot(u, v); d = min(d, max(r - RR - .044, .590 - X, y - 2.)); w = at(T, rW, z) - .26 * pos(y - .66, .05)
        d = min(d, smax(smax(smax(X - w + .020, fus_x(y, z, T) + .004 - X, .02), abs(y - .600) - .190 + .30 * max(z - .6, 0.), .03), max(z - .92, .30 - z), .01))          # air inlet between door and rear wing
        if z > 1.3:
            q = tail(X, y); d = min(d, max(cvx(EXIT, x, y, .02), q - .12 - z)); d = min(d, max(cvx(BACK, X, y, .015), q - .30 - z))
            if y > .7 and X > .2:
                for k in range(8):
                    zc = 1.40 + .075 * k; d = min(d, max(abs(z - zc) - .021, abs(X - .505) - .175 + .02 * k * 0, htop(X, z, T) - .06 - y))
    return d
@njit
def body(x, y, z, T): return smax(whole(x, y, z, T), -holes(x, y, z, T), .015)
BODY, WHOLE, CAB, FUS = vec(body), vec(whole), vec(cab), vec(fus)
X, Y, Z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2]); mn, mx = (lambda *a: np.minimum.reduce(np.broadcast_arrays(*a))), (lambda *a: np.maximum.reduce(np.broadcast_arrays(*a)))
def inpoly(p, r=.02):
    """Signed distance to a closed rounded outline, positive inside."""
    O = outline(p, r, .008); A, B = O, np.roll(O, -1, 0); lo, hi = O.min(0) - .05, O.max(0) + .05
    def f(Q):
        full = np.full(len(Q), -.05); I = np.nonzero(((Q > lo) & (Q < hi)).all(1))[0]; q = Q[I]; out = np.empty(len(q))
        for s in range(0, len(q), 4000):
            k = q[s:s + 4000, None]; e = B - A; t = np.clip(((k - A) * e).sum(2) / (e * e).sum(1), 0, 1); d = np.sqrt((((k - A) - t[..., None] * e) ** 2).sum(2).min(1)); y0, y1 = A[:, 1], B[:, 1]; c = ((y0 > k[:, :, 1]) != (y1 > k[:, :, 1])) & (k[:, :, 0] < A[:, 0] + (k[:, :, 1] - y0) * e[:, 0] / np.where(e[:, 1] == 0, 1e-12, e[:, 1])); out[s:s + 4000] = np.where(c.sum(1) % 2, d, -d)
        full[I] = out; return full
    return f
# ---- glass, positive inside
pts = lambda f: (lambda P: f.pts(np.ascontiguousarray(P), TAB))
on_cab = lambda P: .010 - pts(CAB)(P)
_scr = inpoly([(-.72, -.95), (-.60, -.66), (-.545, -.42), (-.50, -.22), (0, -.13), (.50, -.22), (.545, -.42), (.60, -.66), (.72, -.95), (0, -1.10)], .05)
_sid = inpoly([(-.80, .800), (-.36, 1.075), (-.14, 1.190), (.22, 1.200), (.52, 1.130), (.92, .945), (.74, .895), (.10, .845)], .03)
def base(P): u = np.clip((X(P) - .12) / .50, 0, 1); return Y(P) - (.846 - .058 * u * u * (3 - 2 * u) + .050 * np.clip(Z(P) + .75, 0, 1))
screen = lambda P: mn(_scr(np.stack([P[:, 0], Z(P)], 1)), base(P), on_cab(P)); _top = lambda P: .7 * (X(P) - Y(P) + .592 + .16 * np.maximum(-Z(P) - .02, 0) ** 1.2 + .10 * np.maximum(Z(P) - .30, 0))          # upper edge: where the roof turns into the side, so that it runs smoothly
_side = lambda P: mn(_sid(np.stack([Z(P), Y(P)], 1)), _top(P), X(P) - .20, on_cab(P)); post = lambda P: -.045 - _scr(np.stack([P[:, 0], Z(P)], 1))          # front post: from the edge of the windscreen
side = lambda P: mn(_side(P), post(P), np.abs(Z(P) - .52 + .30 * (Y(P) - .95)) - .024); frame_ = lambda P: mn(_side(P) + .012, post(P) + .07)          # door window and rear window with a post between them, black frame round both
strip = lambda P: mn(on_cab(P), -.125 - .42 * X(P) ** 2 - Z(P), Z(P) + .335 - .10 * X(P) ** 2)          # strip: band along the top of the windscreen
glass = lambda P: mn(mx(screen(P), side(P)), -strip(P)); VIEW = lambda P: mx(screen(P), mn(strip(P), _scr(np.stack([P[:, 0], Z(P)], 1)) + .02)); visor = lambda P: mn(on_cab(P), base(P), -.125 - .42 * X(P) ** 2 - Z(P))          # windscreen and front posts are one dark band
# ---- for the cabin (inside.py), in the frame of the car
FRAME = .012                                                   # the inner skin lies this far inside
PILLAR = ((-.609, .800), (-.284, 1.040))                       # edge of the windscreen beside the front post, side view (z, y)
EDGE = np.array([(x, -.125 - .42 * x * x) for x in np.linspace(0, .56, 15)])          # rear edge of the band above the glass (x, z): a film that one can look through from inside
def cabin_in(P):
    """Signed distance to the inner skin of the cabin, negative inside: glasshouse and fuselage, in them the walls of the tub, floor, front and rear wall."""
    P = np.ascontiguousarray(np.asarray(P, float).reshape(-1, 3)); y = Y(P) - D.LIFT; t = np.clip((y - .545) / .083, 0, 1); g = np.minimum(CAB.pts(P, TAB), FUS.pts(P, TAB)) + FRAME; low = (X(P) - .600 - .125 * t * t * (3 - 2 * t) + .30 * np.maximum(.50 - y, 0)) * .95; return np.maximum.reduce([g, low, .098 - y, D.CABIN - 1.10 - Z(P), Z(P) - D.C_WALL - D.CABIN])
