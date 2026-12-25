"""Bodywork of the car as one implicit surface: nose, tub, cockpit, airbox, engine cover and side pods, all blended with C2 operators."""
import math
import numpy as np
from numba import njit
from geo import *

ROWS = {}
def row(name, *pts, s=.03): ROWS[name] = curve(*pts, s=s)

# ---- nose and tub: top line, belly line, half widths at the shoulder and at the lower edge, corner blends
row('yT', (-2.45, .286), (-2.35, .320), (-2.2, .369), (-2.0, .427), (-1.8, .473), (-1.54, .521), (-1.3, .560), (-1.1, .592), (-.9, .621), (-.74, .640), (-.6, .642), (-.45, .647), (-.3, .667), (-.12, .698), (.05, .706), (.22, .680), (.45, .590), (.75, .470), (1.05, .370), (1.35, .315), (1.7, .28), s=.05)
row('yB', (-2.45, .214), (-2.3, .220), (-2.1, .240), (-1.9, .265), (-1.7, .287), (-1.54, .294), (-1.3, .280), (-1.1, .248), (-.92, .195), (-.74, .125), (-.58, .078), (-.45, .084), (-.3, .097), (.8, .117), (1.2, .126), (1.5, .145), (1.7, .17), s=.04)
row('wU', (-2.45, .084), (-2.3, .092), (-2.1, .104), (-1.9, .119), (-1.7, .139), (-1.54, .157), (-1.3, .189), (-1.1, .217), (-.9, .245), (-.74, .266), (-.5, .288), (-.3, .298), (0, .298), (.22, .276), (.45, .222), (.75, .160), (1.05, .118), (1.35, .092), (1.7, .08), s=.05)
row('wL', (-2.45, .070), (-2.3, .076), (-2.1, .086), (-1.9, .096), (-1.7, .106), (-1.54, .112), (-1.3, .120), (-1.1, .124), (-.9, .130), (-.74, .145), (-.55, .19), (-.3, .25), (0, .28), (.45, .22), (.8, .17), (1.1, .13), (1.4, .10), (1.7, .09), s=.05)
row('kU', (-2.45, .070), (-2.2, .072), (-1.9, .070), (-1.54, .066), (-1.2, .064), (-.9, .060), (-.7, .050), (-.3, .048), (.3, .07), (1.7, .07))
row('kL', (-2.45, .060), (-2.2, .060), (-1.9, .060), (-1.54, .055), (-1.2, .050), (-.9, .042), (-.6, .04), (1.7, .05))
row('cr', (-2.45, .012), (-2.2, .014), (-1.9, .016), (-1.54, .019), (-1.2, .024), (-.9, .028), (-.7, .02), (-.4, .012), (.1, .012), (1.7, .02))
row('vb', (-2.45, .004), (-2.1, .012), (-1.7, .034), (-1.54, .044), (-1.2, .055), (-.9, .040), (-.6, .01), (1.7, .0))
row('bu', (-2.45, .000), (-1.9, .003), (-1.54, .004), (-1.1, .008), (-.7, .010), (-.3, .005), (1.7, .0))
# ---- airbox egg and engine cover spine (top line, half width at the ridge, half width and height of the base)
row('yc', (.10, .860), (.3, .862), (.45, .850), (.6, .815), (.75, .755), (.95, .64), s=.03)
row('hh', (.10, .074), (.3, .074), (.45, .070), (.6, .056), (.75, .036), (.95, .012), s=.03)
row('aw', (.10, .108), (.25, .113), (.4, .104), (.55, .080), (.7, .050), (.85, .026), (1., .012), s=.03)
row('yS', (.10, .895), (.3, .913), (.45, .905), (.6, .874), (.8, .802), (1., .712), (1.2, .618), (1.4, .532), (1.6, .462), (1.8, .40), s=.05)
row('sT', (.10, .056), (.3, .056), (.5, .048), (.7, .035), (.9, .026), (1.2, .021), (1.7, .019), s=.05)
row('sB', (.10, .155), (.3, .168), (.5, .158), (.7, .138), (.9, .118), (1.1, .104), (1.3, .096), (1.5, .090), (1.7, .086), s=.05)
row('sY', (.10, .50), (.5, .46), (.8, .40), (1.1, .34), (1.4, .29), (1.7, .26), s=.05)
# ---- side pods: outer wall, top line, outward slope of the deck, undercut depth and height, edge blend, waist line
row('xO', (-.60, .604), (-.46, .620), (-.35, .642), (-.2, .667), (0, .684), (.2, .684), (.4, .662), (.6, .610), (.8, .520), (1., .410), (1.2, .305), (1.4, .222), (1.6, .17), s=.06)
row('yP', (-.60, .512), (-.45, .522), (-.3, .531), (-.1, .533), (.1, .524), (.3, .499), (.5, .455), (.7, .399), (.9, .344), (1.1, .300), (1.3, .272), (1.5, .256), (1.7, .25), s=.06)
row('sl', (-.60, .03), (-.3, .035), (0, .05), (.3, .09), (.6, .15), (.9, .22), (1.2, .32), (1.7, .4), s=.06)
row('uc', (-.60, .215), (-.4, .205), (-.2, .180), (0, .145), (.2, .100), (.4, .056), (.6, .022), (.8, .0), (1.7, .0), s=.06)
row('yu', (-.60, .335), (-.3, .330), (0, .315), (.4, .28), (.8, .24), (1.7, .20), s=.06)
row('kP', (-.60, .042), (-.3, .046), (0, .055), (.4, .070), (.8, .085), (1.2, .085), (1.7, .07), s=.06)
row('fl', (-.60, 0), (-.25, 0), (.1, .010), (.35, .013), (.6, .010), (.85, 0), (1.7, 0), s=.06)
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
    a = tv(T, aw, i, f) - o; h = tv(T, hh, i, f) - o
    if a < .004 or h < .004: return .1
    v = (y - tv(T, yc, i, f)) / h; u = sabs(x, .006) / (a * (1 + .15 * clamp(v, -1.5, 1.5))); r = (u ** 2.5 + abs(v) ** 2.5) ** .4
    if r < 1e-4: return -min(a, h)
    gx = (u / r) ** 1.5 / a; gy = (abs(v) / r) ** 1.5 / h; return (r - 1) / math.sqrt(gx * gx + gy * gy + 1e-9)

@njit(inline='always')
def pod(x, y, z, T, i, f, o):
    """Side pod envelope shrunk by o (used again for the duct)."""
    xo = tv(T, xO, i, f); U = tv(T, uc, i, f); h = tv(T, yu, i, f); w = xo - U * (1 - sst(.075, h, y)) - .034 * sst(h, .60, y) - tv(T, fl, i, f) * math.exp(-((y - .335) / .055) ** 2); s = tv(T, sl, i, f); d1 = (x - w + o) * .90; d2 = (y - tv(T, yP, i, f) - s * (xo - x) + o) / math.sqrt(1 + s * s)
    return smax(d1, d2, tv(T, kP, i, f))

@njit(inline='always')
def chimney(x, y, z, o):
    yy = y - .46; px = x - (.505 - .16 * yy); pz = z - (.33 + .42 * yy); a, b = .040 - o, .098 - o; r = math.sqrt((px / a) ** 2 + (pz / b) ** 2)
    if r < 1e-3: return -a
    return (r - 1) * r / math.sqrt((px / (a * a)) ** 2 + (pz / (b * b)) ** 2)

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
    c = -2.412 + 2.6 * x * x + 3.6 * (y - .256) ** 2; d = smax(d, (c - z) * .9, .080)          # blunt nose tip
    if z < -2.0:                                                                                  # front wing pylons
        q = clamp((.27 - y) / .19, 0., 1.); px = x - (.060 + .015 * q); m = -2.277 - .045 * q; hl = .066 + .016 * q * q; u = (z - m) / hl; th = .0080 * math.sqrt(max(1 - u * u, .0)) if abs(u) < 1 else 0.; p = smax((abs(px) - th) * .98, abs(z - m) - hl, .004); p = smax(p, .086 - y, .004); p = smax(p, y - .245, .02); d = smin(d, p, .022)
    if z > -.75:
        p = pod(x, y, z, T, i, f, 0.); e = -.462 + .40 * (.53 - y) * sst(.56, .30, y) + .9 * max(x - .33, 0.) ** 2 + .10 * sst(.30, .08, y)
        p = smax(p, (e - z) * .92, .040); p = smax(p, .1035 + .016 * z - y, .003); d = smin(d, p, .045 + .030 * sst(-.1, .6, z))
    if z > -.05:
        ys = tv(T, yS, i, f); wt = tv(T, sT, i, f); wb = tv(T, sB, i, f); yb = tv(T, sY, i, f); s = clamp((ys - y) / (ys - yb), 0., 1.7); w = wt + (wb - wt) * s ** 1.45; X = sabs(x, .009); sp = smax((X - w) * .94, (y - ys) * .93, wt * 1.4 + .010); sp = smax(sp, .20 - z, .05); sp = smax(sp, .108 + .016 * z - y, .01); d = smin(d, sp, .060 + .02 * sst(.3, .9, z))
        if z < .95:
            g = egg(x, y, z, T, i, f, 0.); g = smax(g, .175 + .30 * max(y - .79, -.05) - z, .012); d = smin(d, g, .045)
    if .6 < z < 1.5:                                                                              # exhaust fairing
        r, t = exh(x, y, z); w = .0585 - .0055 * sst(-.02, .10, t); q = smax(r - w, t - .075, .02); q = smax(q, -.32 - t, .10); d = smin(d, q, .055)
    if .0 < z < .7:                                                                               # chimney
        ch = chimney(x, y, z, 0.); ch = smax(ch, y - .640 - .12 * (z - .35), .0075); ch = smax(ch, .35 - y, .02); d = smin(d, ch, .035)
    return d

@njit
def body(x, y, z, T):
    x = abs(x); i, f = tix(z); d = outer(x, y, z, T)
    if -.95 < z < -.2:                                                                            # deflector lip around the front of the cockpit
        o = opening(x, z); top = tv(T, yT, i, f); h = -.016 + .050 * sst(-.34, -.68, z); lp = smax(abs(o - .012 - .10 * (top - y)) - .0036, y - top - h, .004); lp = smax(lp, top - .04 - y, .01); d = smin(d, lp, .024)
    if -.95 < z < .4:                                                                             # cockpit
        o = opening(x, z); top = tv(T, yT, i, f); o = o - .022 * sst(.0, .07, top - y); o = smax(o, .20 - y, .10); d = smax(d, -o, .018)
    if .05 < z < .75:                                                                             # airbox duct
        g = egg(x, y, z, T, i, f, .0095); g = smax(g, z - .62, .05); d = smax(d, -g, .009)
    if -.8 < z < .1:                                                                              # radiator inlet
        p = pod(x, y, z, T, i, f, .012); bt = .212 + .05 * (x - .45); xi = .338 + .10 * (z + .4) + .06 * (y - .4); p = smax(p, (bt - y), .05); p = smax(p, xi - x, .05); p = smax(p, z + .06, .02); d = smax(d, -p, .010)
    if .05 < z < .65 and y > .42: ch = smax(chimney(x, y, z, .0075), .50 - y, .02); d = smax(d, -ch, .0075)
    if .9 < z < 1.45: r, t = exh(x, y, z); d = smax(d, -smax(r - .0455, -.10 - t, .02), .007)
    if .38 < z < .86 and x > .3:                                                                  # cooling gills: five slanted slots in the rear deck
        for k in range(5):
            zz = .515 + .060 * k; cx = .480 - .030 * k; q = z - zz - .22 * (x - cx) + .55 * (y - .45); s = math.sqrt(max(abs(x - cx) - .062 + .006 * k, 0.) ** 2 + q * q) - .0070; s = smax(s, -(outer(x, y, z, T) + .030), .006); s = smax(s, y - .505, .006); d = smax(d, -s, .002)      # the last term keeps the slots out of the chimney
    if z > 1.0:                                                                                   # tail: cut and hollow
        e = z - 1.505 - .32 * (y - .30); s = smax(outer(x, y, z, T) + .0085, 1.12 - z, .02); s = smax(s, .11 - y, .02); d = smax(d, e, .004); d = smax(d, -s, .004)
    return d

@njit
def duct(P):
    """Distance to the inner wall of the chimney (large elsewhere): what lies on it belongs to the dark interior."""
    o = np.ones(len(P))
    for i in range(len(P)):
        x, y, z = abs(P[i, 0]), P[i, 1], P[i, 2]
        if .05 < z < .65 and y > .5 and x > .38: o[i] = chimney(x, y, z, .0075)
    return o
F = vec(body)
OUT = vec(outer)
def build(h=.0028, err=1.3e-4):
    return sdf_mesh(F, TAB, (-.012, .03, -2.46), (.76, .96, 1.62), h, err=err, maxlen=.055, sym=True, lip=2.2)
