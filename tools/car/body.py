"""Bodywork of the car as one implicit surface: nose, tub, cockpit, airbox, engine cover and side pods, all blended with C2 operators."""
import math
import numpy as np
from numba import njit
from geo import *

ROWS = {}
def row(name, *pts, s=.03): ROWS[name] = curve(*pts, s=s)

# ---- nose and tub: top line, belly line, half widths at the shoulder and at the lower edge, corner blends (2004-type: wide flat top, narrow keel side)
row('yT', (-2.26, .258), (-2.18, .283), (-2.05, .324), (-1.9, .372), (-1.75, .416), (-1.54, .470), (-1.3, .524), (-1.1, .564), (-.9, .600), (-.74, .624), (-.6, .636), (-.45, .645), (-.3, .658), (-.12, .684), (.05, .698), (.22, .682), (.45, .605), (.75, .485), (1.05, .375), (1.35, .315), (1.7, .28), s=.05)
row('yB', (-2.26, .206), (-2.1, .212), (-1.9, .234), (-1.7, .262), (-1.54, .284), (-1.3, .288), (-1.1, .258), (-.92, .203), (-.74, .130), (-.58, .080), (-.45, .084), (-.3, .097), (.8, .117), (1.2, .126), (1.5, .145), (1.7, .17), s=.04)
row('wU', (-2.26, .0745), (-2.1, .079), (-1.9, .087), (-1.7, .099), (-1.55, .111), (-1.3, .139), (-1.1, .170), (-.9, .206), (-.74, .236), (-.5, .270), (-.3, .287), (0, .292), (.22, .276), (.45, .230), (.75, .168), (1.05, .122), (1.35, .092), (1.7, .08), s=.05)
row('wL', (-2.26, .062), (-2.1, .066), (-1.9, .074), (-1.7, .084), (-1.54, .092), (-1.3, .102), (-1.1, .108), (-.9, .116), (-.74, .140), (-.55, .19), (-.3, .25), (0, .28), (.45, .22), (.8, .17), (1.1, .13), (1.4, .10), (1.7, .09), s=.05)
row('kU', (-2.26, .052), (-2.0, .050), (-1.54, .052), (-1.2, .056), (-.9, .058), (-.7, .054), (-.3, .055), (.3, .08), (1.7, .07))
row('kL', (-2.26, .046), (-2.0, .046), (-1.54, .050), (-1.2, .050), (-.9, .042), (-.6, .04), (1.7, .05))
row('cr', (-2.26, .010), (-1.9, .013), (-1.54, .016), (-1.2, .020), (-.9, .022), (-.7, .017), (-.4, .012), (.1, .012), (1.7, .02))
row('vb', (-2.26, .003), (-2.0, .006), (-1.7, .014), (-1.54, .020), (-1.2, .030), (-.9, .030), (-.6, .01), (1.7, .0))
row('bu', (-2.26, .000), (-1.9, -.001), (-1.54, -.003), (-1.1, -.006), (-.7, -.003), (-.3, .004), (1.7, .0))
# ---- airbox (rounded triangle) and engine cover spine (top line, half width at the ridge, half width and height of the base)
row('yc', (.10, .904), (.35, .904), (.5, .890), (.65, .850), (.8, .780), (.95, .69), s=.03)
row('hh', (.10, .088), (.35, .088), (.5, .076), (.65, .052), (.8, .026), (.95, .012), s=.03)
row('aw', (.10, .0650), (.25, .0680), (.4, .0660), (.55, .054), (.7, .036), (.85, .02), (1., .012), s=.03)
row('yS', (.10, .930), (.3, .960), (.45, .956), (.6, .930), (.8, .858), (1., .752), (1.2, .636), (1.4, .530), (1.6, .452), (1.8, .39), s=.05)
row('sT', (.10, .036), (.3, .038), (.5, .036), (.7, .031), (.9, .025), (1.2, .021), (1.7, .019), s=.05)
row('sB', (.10, .160), (.3, .176), (.5, .172), (.7, .152), (.9, .130), (1.1, .112), (1.3, .100), (1.5, .092), (1.7, .086), s=.05)
row('sY', (.10, .56), (.5, .53), (.8, .46), (1.1, .37), (1.4, .30), (1.7, .26), s=.05)
# ---- side pods: outer wall, height of the outer top edge, rise of the deck towards the middle, undercut depth and height, edge blend, waist line
row('xO', (-.60, .604), (-.46, .616), (-.35, .629), (-.2, .643), (0, .651), (.2, .648), (.4, .628), (.6, .580), (.8, .494), (1., .392), (1.2, .298), (1.4, .222), (1.6, .17), s=.06)
row('yP', (-.60, .600), (-.45, .603), (-.3, .598), (-.1, .574), (.1, .537), (.3, .493), (.5, .444), (.7, .394), (.9, .350), (1.1, .312), (1.3, .284), (1.5, .264), (1.7, .25), s=.06)
row('sl', (-.60, .03), (-.3, .05), (0, .10), (.3, .17), (.6, .24), (.9, .29), (1.2, .34), (1.7, .4), s=.06)
row('uc', (-.60, .27), (-.4, .262), (-.2, .225), (0, .165), (.2, .102), (.4, .052), (.6, .018), (.8, .0), (1.7, .0), s=.06)
row('yu', (-.60, .47), (-.3, .45), (0, .40), (.4, .32), (.8, .25), (1.7, .20), s=.06)
row('kP', (-.60, .055), (-.3, .062), (0, .072), (.4, .085), (.8, .090), (1.2, .085), (1.7, .07), s=.06)
row('fl', (-.60, 0), (-.25, 0), (.1, .006), (.35, .010), (.6, .008), (.85, 0), (1.7, 0), s=.06)
ZN = -2.262
NAMES = list(ROWS); R = {n: i for i, n in enumerate(NAMES)}; TAB = np.stack([ROWS[n] for n in NAMES])
yT, yB, wU, wL, kU, kL, cr, vb, bu, yc, hh, aw, yS, sT, sB, sY, xO, yP, sl, uc, yu, kP, fl = (R[n] for n in 'yT yB wU wL kU kL cr vb bu yc hh aw yS sT sB sY xO yP sl uc yu kP fl'.split())

@njit(inline='always')
def tub(x, y, z, T, i, f):
    X = sabs(x, .012); t, b = tv(T, yT, i, f), tv(T, yB, i, f); u, l = tv(T, wU, i, f), tv(T, wL, i, f); h = (y - b) / (t - b); h = clamp(h, -.3, 1.3)
    w = l + (u - l) * h + tv(T, bu, i, f) * 4 * h * (1 - h); q = min(X / u, 1.6)
    ds = (X - w) * .97; dt = (y - t + tv(T, cr, i, f) * q * q) * .965; db = (b + tv(T, vb, i, f) * min(X / l, 1.8) - y) * .95
    d = smax(ds, dt, tv(T, kU, i, f)); return smax(d, db, tv(T, kL, i, f))

@njit(inline='always')
def opening(x, z):
    """Cockpit opening outline in plan, signed distance like."""
    X = sabs(x, .01); u = (z + .275) / .475; W = .222 * (1 + .10 * u); a = X / W; q = abs(u); r = (a ** 2.5 + q ** 2.5) ** .4
    if r < 1e-4: return -.2
    gx = (a / r) ** 1.5 / W; gz = (q / r) ** 1.5 / .475; return (r - 1) / math.sqrt(gx * gx + gz * gz + 1e-9)

@njit(inline='always')
def egg(x, y, z, T, i, f, o):
    """Roll hoop and air intake: a triangle with round corners, narrow at the top."""
    a = tv(T, aw, i, f) - o; h = tv(T, hh, i, f) - o
    if a < .004 or h < .004: return .1
    v = (y - tv(T, yc, i, f)) / h; u = sabs(x, .006) / (a * (1 - .36 * clamp(v, -1.3, 1.3))); av = abs(v); r = (u ** 3 + av ** 3) ** (1 / 3.)
    if r < 1e-4: return -min(a, h)
    gx = (u / r) ** 2 / a; gy = (av / r) ** 2 / h; return (r - 1) / math.sqrt(gx * gx + gy * gy + 1e-9) * .95

@njit(inline='always')
def pod(x, y, z, T, i, f, o):
    """Side pod envelope shrunk by o (used again for the duct)."""
    xo = tv(T, xO, i, f); U = tv(T, uc, i, f); h = tv(T, yu, i, f); w = xo - U * (1 - sst(.075, h, y)) - .034 * sst(h, .60, y) - tv(T, fl, i, f) * math.exp(-((y - .335) / .055) ** 2); s = tv(T, sl, i, f); d1 = (x - w + o) * .90; d2 = (y - tv(T, yP, i, f) - s * (xo - x) + o) / math.sqrt(1 + s * s)
    return smax(d1, d2, tv(T, kP, i, f))

KT = (.232, .246)      # tip of the keel fins, where the lower wishbones are fixed
@njit(inline='always')
def keel(x, y, z):
    """Twin keel: the flanks of the nose run down and outwards into two fins that carry the lower wishbones."""
    s = clamp((.420 - y) / (.420 - .238), 0., 1.1); xc = .072 + .160 * s ** 1.35; th = .0075 + .030 * (1 - min(s, 1.)) ** 1.6
    d = (abs(x - xc) - th) * .72; d = smax(d, .240 - y, .008); d = smax(d, y - .385, .040); return smax(d, abs(z + 1.470 - .02 * s) - .330 + .035 * s - .05 * (1 - s) ** 2, .020)

@njit(inline='always')
def PY(z): return .128 + .10 * clamp((z + 2.2) / .16, 0., 1.)      # foot of the pylons on the wing
EXP, EXD = np.array([.200, .470, 1.060]), np.array([.03, .20, 1.]) / math.sqrt(.03 ** 2 + .2 ** 2 + 1)      # exhaust: point and direction of the bore axis
@njit(inline='always')
def exh(x, y, z):
    """(radius from, distance along) the exhaust axis"""
    px, py, pz = x - EXP[0], y - EXP[1], z - EXP[2]; t = px * EXD[0] + py * EXD[1] + pz * EXD[2]; return math.sqrt((px - t * EXD[0]) ** 2 + (py - t * EXD[1]) ** 2 + (pz - t * EXD[2]) ** 2), t

@njit
def outer(x, y, z, T):
    """Closed body without openings."""
    x = abs(x); i, f = tix(z)
    d = tub(x, y, z, T, i, f)
    c = -2.258 + 9. * x * x + 7. * (y - .232) ** 2; d = smax(d, (c - z) * .9, .042)            # blunt nose tip
    if -1.95 < z < -.95 and y > .2: d = smin(d, keel(x, y, z), .055)
    if z < -1.9:                                                                                  # front wing pylons
        q = clamp((.235 - y) / .10, 0., 1.); m = -2.115 - .050 * q; hl = .078 + .010 * q * q; u = (z - m) / hl; th = .0062 * math.sqrt(max(1 - u * u, .0)) if abs(u) < 1 else 0.; p = smax((abs(x - .0625) - th) * .98, abs(z - m) - hl, .004); p = smax(p, PY(z) - y, .003); p = smax(p, y - .235, .02); d = smin(d, p, .012)
    if z > -.75:
        p = pod(x, y, z, T, i, f, 0.); e = -.462 + .12 * (.56 - y) * sst(.56, .30, y) + .55 * max(x - .40, 0.) ** 2 + .10 * sst(.30, .08, y)
        p = smax(p, (e - z) * .95, .030); p = smax(p, .1035 + .016 * z - y, .003); d = smin(d, p, .150 - .020 * sst(-.1, .6, z))
    if z > -.05:
        ys = tv(T, yS, i, f); wt = tv(T, sT, i, f); wb = tv(T, sB, i, f); yb = tv(T, sY, i, f); s = clamp((ys - y) / (ys - yb), 0., 1.7); w = wt + (wb - wt) * s ** 1.45; X = sabs(x, .009); sp = smax((X - w) * .94, (y - ys) * .93, wt * 1.4 + .010); sp = smax(sp, .20 - z, .05); sp = smax(sp, .108 + .016 * z - y, .01); d = smin(d, sp, .060 + .02 * sst(.3, .9, z))
        if z < .95:
            g = egg(x, y, z, T, i, f, 0.); g = smax(g, .185 + .22 * max(y - .82, -.05) - z, .010); d = smin(d, g, .040)
    if .6 < z < 1.5:                                                                              # exhaust fairing
        r, t = exh(x, y, z); w = .0585 - .0055 * sst(-.02, .10, t); q = smax(r - w, t - .075, .02); q = smax(q, -.32 - t, .10); d = smin(d, q, .055)
    return d

@njit
def body(x, y, z, T):
    x = abs(x); i, f = tix(z); d = outer(x, y, z, T)
    if -.95 < z < -.2:                                                                            # deflector lip around the front of the cockpit
        o = opening(x, z); top = tv(T, yT, i, f); h = -.016 + .050 * sst(-.34, -.68, z); lp = smax(abs(o - .013 - .10 * (top - y)) - .0066, y - top - h, .011); lp = smax(lp, top - .04 - y, .01); d = smin(d, lp, .024)
    if -.95 < z < .4:                                                                             # cockpit
        o = opening(x, z); top = tv(T, yT, i, f); o = o - .022 * sst(.0, .07, top - y); o = smax(o, .20 - y, .10); d = smax(d, -o, .018)
    if .05 < z < .75:                                                                             # airbox duct
        g = egg(x, y, z, T, i, f, .0095); g = smax(g, z - .62, .05); d = smax(d, -g, .009)
    if -.8 < z < .1:                                                                              # radiator inlet
        p = pod(x, y, z, T, i, f, .012); bt = .236 + .05 * (x - .45); xi = .292 + .10 * (z + .4) + .10 * (y - .4); p = smax(p, (bt - y), .06); p = smax(p, xi - x, .07); p = smax(p, z + .06, .02); d = smax(d, -p, .009)
    if .9 < z < 1.45: r, t = exh(x, y, z); d = smax(d, -smax(r - .0455, -.10 - t, .02), .007)
    if .38 < z < .86 and x > .3:                                                                  # cooling gills: five slanted slots in the rear deck
        for k in range(5):
            zz = .515 + .060 * k; cx = .480 - .030 * k; q = z - zz - .22 * (x - cx) + .55 * (y - .45); s = math.sqrt(max(abs(x - cx) - .062 + .006 * k, 0.) ** 2 + q * q) - .0070; s = smax(s, -(outer(x, y, z, T) + .030), .006); s = smax(s, y - .505, .006); d = smax(d, -s, .002)
    if z > 1.0:                                                                                   # tail: cut and hollow
        e = z - 1.505 - .32 * (y - .30); s = smax(outer(x, y, z, T) + .0085, 1.12 - z, .02); s = smax(s, .11 - y, .02); d = smax(d, e, .004); d = smax(d, -s, .004)
    return d

F = vec(body)
OUT = vec(outer)
def build(h=.0028, err=1.3e-4):
    return sdf_mesh(F, TAB, (-.012, .03, ZN - .03), (.76, 1.03, 1.62), h, err=err, maxlen=.055, sym=True, lip=2.2)
