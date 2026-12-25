"""Wheels, brakes, uprights and suspension. Wheel geometry is authored in the wheel frame (axle = x, outside = +x)."""
import math
import numpy as np
from numba import njit
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from geo import *
from trim import sw, region

WB, TF, TR, RAD = 3.08, 1.47, 1.42, .330
CF, CR = np.array([TF / 2, RAD, -WB / 2]), np.array([TR / 2, RAD, WB / 2])
CAMBER_F, CAMBER_R = math.radians(-2.6), math.radians(-1.0)
# half widths: tread, overall
WF, WR = (.133, .165), (.158, .190)
B = dict(root=0, cFL=1, cFR=2, cRL=3, cRR=4, uFL=5, uFR=6, wFL=7, wFR=8, wRL=9, wRR=10, tFL=11, tFR=12, wheel=13, head=14, uaL=15, uaR=16, faL=17, faR=18, uRL=19, uRR=20, sFL=21, sFR=22, sRL=23, sRR=24)

def bone(m, a, b=None, w=0.):
    w = np.broadcast_to(np.asarray(w, float), (len(m.v),)); m.at['bone'] = np.stack([np.full(len(m.v), a, float), np.full(len(m.v), a if b is None else b, float), w], 1); return m

# ------------------------------------------------------------------ tyre
def tyre(half, seg=72, lod=0):
    """Outside = +x. v in the tyre texture: 0..0.46 sidewall from the tread edge to the bead, 0.5..1 across the tread."""
    wt, wb = half; crown = lambda x: RAD - .0034 * (x / wt) ** 2 - .0012 * (x / wt) ** 6
    side = CubicSpline(range(9), np.array([(crown(wt), wt), (.3205, wt + .0125), (.307, wt + .0215), (.288, wb - .0035), (.262, wb), (.236, wb - .0025), (.212, wb - .009), (.193, wb - .0175), (.1815, wb - .0225)]))
    P = [(r, -x) for r, x in side([0, 1.7, 4, 8] if lod else [0, 1.2, 2.8, 4.6, 6.4, 8])[::-1]]; e = -wt      # inner wall, coarser: hardly seen
    for c in () if lod else (-.075, -.025, .025, .075):    # tread up to the groove, groove; repeated points give hard edges
        a, b = c - .007, c + .007; t = (e + a) / 2; P += ([(crown(t), t)] if e == -wt else []) + [(crown(a), a)] * 2 + [(crown(a) - .0032, a + .0018)] * 2 + [(crown(b) - .0032, b - .0018)] * 2 + [(crown(b), b)] * 2; e = b
    P += [(crown(x), x) for x in ((-.55 * wt, .55 * wt) if lod else ((e + wt) / 2,))] + [tuple(p) for p in side([0, 1.7, 4, 8] if lod else [0, .7, 1.7, 2.8, 4, 5.2, 6.3, 7.2, 8])]; m = lathe(P, seg)
    r = np.hypot(m.v[:, 1], m.v[:, 2]); x = m.v[:, 0]; ax = np.abs(x); dense = side(np.linspace(0, 8, 400)); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))]; _, i = cKDTree(dense).query(np.stack([r, ax], 1)); on = (r > .31) & (ax <= wt + 1e-9); v = np.where(on, .5 + .5 * (x + wt) / (2 * wt), l[i] / l[-1] * .46); m.at['uv'][:, 1] = v
    # the shoulder vertex exists twice: tread side and sidewall side
    f = m.f; t = on[f].all(1); k = np.unique(f[~t][on[f[~t]]]); new = np.arange(len(m.v)); new[k] = len(m.v) + np.arange(len(k)); return Mesh(np.r_[m.v, m.v[k]], np.r_[f[t], new[f[~t]]], np.r_[m.n, m.n[k]], uv=np.r_[m.at['uv'], np.stack([m.at['uv'][k, 0], np.zeros(len(k))], 1)]).trim()

# ------------------------------------------------------------------ rim face (Y spokes), hub and nut
@njit
def _rim(x, y, z, T):
    N, xr, xh, dr, dh = T[0], T[1], T[2], T[3], T[4]; r = math.sqrt(y * y + z * z) + 1e-9; a = math.atan2(z, y); s = 6.283185307179586 / N; a = a - s * math.floor(a / s + .5); t = abs(math.sin(a)) * r
    u = clamp((r - .045) / .120, 0., 1.); xf = xh + (xr - xh) * (.35 * u + .65 * u * u); dp = dh + (dr - dh) * u; sp = .0165 * sst(.088, .172, r); w = .0062 - .0022 * u
    q1 = abs(t - sp) - w; q2 = abs(x - xf + dp / 2) - dp / 2; d = smax(q1, q2, .006); d = smax(d, r - .172, .002); d = smax(d, .03 - r, .002)
    hub = smax(r - .050, abs(x - xh + .011) - .017, .010); d = smin(d, hub, .014)
    ring = smax(abs(r - .1705) - .0045, abs(x - xr + .012) - .017, .005); d = smin(d, ring, .010)
    d = smax(d, .031 - r, .004)
    # pocket milled into the hub face between the spokes
    pk = math.sqrt((r - .0635) ** 2 + (r * math.sin(abs(a) - s / 2)) ** 2) - .0052; return smax(d, -pk, .003)
RIM = vec(_rim)

@njit
def _nut(x, y, z, T):
    r = math.sqrt(y * y + z * z); a = math.atan2(z, y); s = 6.283185307179586 / 6; a = a - s * math.floor(a / s + .5); hexd = r * math.cos(a) - .0265
    d = smax(smax(hexd, r - .0288, .002), abs(x - .010) - .016, .004); fl = smax(r - .036, abs(x + .002) - .005, .003); d = smin(d, fl, .003); d = smax(d, -smax(r - .0165, -x + .002, .003), .003)
    pin = smax(r - .0085, abs(x - .010) - .014, .004); return min(d, pin)
NUT = vec(_nut)

def rim(rear, seg=48):
    """Returns the spokes (hidden at speed, replaced by blur_disc) and barrel + lip + nut."""
    half = WR if rear else WF; xo = half[1] - .021; T = np.array([10., xo - .012, .062 if rear else .092, .013, .022])
    f = sdf_mesh(RIM, T, (T[2] - .045, -.18, -.18), (xo + .01, .18, .18), .0019, err=6.2e-4, maxlen=.07); f.set('uv', sw('magnesium'))
    # barrel and outer lip
    b = lathe([(.1765, -.120), (.1700, -.112), (.1660, -.100), (.1655, xo - .040), (.1700, xo - .020), (.1712, xo - .006), (.1735, xo - .0005), (.1770, xo + .0025), (.1810, xo + .0015), (.1828, xo - .003), (.1828, xo - .010)][::-1], seg); b.set('uv', sw('magnesium'))
    acc = lathe([(.1722, xo - .0028), (.1737, xo + .0002), (.1772, xo + .0031), (.1800, xo + .0025)][::-1], seg); acc.set('uv', sw('yellow'))
    n = sdf_mesh(NUT, T, (-.015, -.04, -.04), (.032, .04, .04), .0011, err=3.2e-4, maxlen=.03).xf(T4((T[2] + .006, 0, 0))); n.set('uv', sw('nut'))
    return f, join([b, acc, n])

def blur_disc(rear, seg=30):
    """Radially shaded stand-in for the spokes at speed. alpha = angular coverage of the spokes, stored in `ao`."""
    half = WR if rear else WF; xo = half[1] - .021; xh, xr = (.062 if rear else .092), xo - .012; rr = np.array([.034, .053, .0545, .075, .098, .1, .130, .168]); u = np.clip((rr - .045) / .120, 0, 1); xf = xh + (xr - xh) * (.35 * u + .65 * u * u)
    cov = np.minimum(1, 10 * 2 * (np.where(rr < .1, 1., 2.) * (.0062 - .0022 * u)) / (2 * math.pi * rr)); cov[rr < .054] = 1.; m = lathe(np.stack([rr, xf], 1)[::-1], seg); r = np.hypot(m.v[:, 1], m.v[:, 2]); m.at['cov'] = np.interp(r, rr, cov)[:, None]; m.set('uv', sw('magnesium')); return m

def brake(rear):
    """Non spinning parts: carbon drum and scoop, caliper; spinning disc is returned separately."""
    s = -.012 if rear else .012; ro = .139
    disc = lathe([(.084, s - .014), (ro, s - .014), (ro, s - .014), (ro, s + .014), (ro, s + .014), (.084, s + .014), (.084, s + .014), (.084, s - .014)], 56); disc.set('uv', region('disc', np.stack([disc.at['uv'][:, 0] * 6 % 1.0001, (np.hypot(disc.v[:, 1], disc.v[:, 2]) - .08) / .062], 1)))
    bell = lathe([(.032, s + .050), (.060, s + .046), (.078, s + .020), (.086, s + .012), (.086, s - .010)][::-1], 36); bell.set('uv', sw('darkmetal'))
    drum = lathe([(.060, s - .062), (.118, s - .064), (.148, s - .056), (.1555, s - .040), (.1555, s + .008), (.1535, s + .012), (.1505, s + .008), (.1505, s - .038), (.145, s - .050), (.118, s - .058), (.06, s - .056)], 34)
    drum.at['uv'] = drum.at['uv'] * [.95, 1.]
    @njit
    def cal(x, y, z, T):
        r = math.sqrt(y * y + z * z); a = math.atan2(y, z - 0.); w = (abs(a - T[1]) - .62) * r; d = smax(smax(r - .1475, .092 - r, .008), smax(abs(x - T[0]) - .036, w, .012), .010); g = smax(abs(x - T[0]) - .0165, r - .1415, .004); d = smax(d, -g, .004)
        for i in range(3):
            c = T[1] + (i - 1) * .37; q = math.sqrt((y - .117 * math.sin(c)) ** 2 + (z - .117 * math.cos(c)) ** 2) - .0165; q = smax(q, abs(x - T[0]) - .041, .004); d = smin(d, q, .006)
        return d
    c = sdf_mesh(vec(cal), np.array([s, .35 if not rear else 2.8]), (s - .05, -.16, -.16), (s + .05, .16, .16), .0022, err=5e-4, maxlen=.04); c.set('uv', sw('caliper'))
    return disc, bell, drum, c

@njit
def _upright(x, y, z, T):
    """Wheel frame. T: upper ball joint, lower ball joint, steering or toe link end, disc offset."""
    r = math.sqrt(y * y + z * z); d = capsule(x, y, z, T[0], T[1], T[2], -.105, .05, 0., .0165, .024); d = smin(d, capsule(x, y, z, T[3], T[4], T[5], -.105, -.05, 0., .0175, .026), .02); hub = smax(r - .047, abs(x + .085) - .030, .010); d = smin(d, hub, .024)
    a = capsule(x, y, z, -.112, .02 * (1 if T[7] > .03 else -1), .3 * T[8], T[6], T[7], T[8], .015, .0125); d = smin(d, a, .018); fl = smax(r - .066, abs(x - T[9] + .062) - .005, .004); d = smin(d, fl, .008)
    for k in range(3): i = 3 * k; b = math.sqrt((x - T[i]) ** 2 + (y - T[i + 1]) ** 2 + (z - T[i + 2]) ** 2) - .0205; d = smin(d, b, .006)
    return d
UPR = vec(_upright)
def upright(rear):
    P = [[-.155, .132, -.010], [-.150, -.148, .008], [-.155, .0, .115]] if rear else [[-.135, .122, .008], [-.123, -.125, -.008], [-.150, .070, -.112]]
    m = sdf_mesh(UPR, np.r_[np.ravel(P), -.012 if rear else .012], (-.19, -.20, -.15), (0., .17, .15), .0034, err=1.3e-3, maxlen=.08); m.set('uv', sw('darkmetal')); return m

# ------------------------------------------------------------------ suspension
def blade(p0, p1, chord=.052, t=.0145, n=0, taper=(1., .8), side=(0, 0, 1), bend=0., m=14, w=(0., 1.), caps=False, flare=0.):
    """Aerofoil sectioned link. Weight goes 0 -> 1 along the length; flare swells the root into a small fairing."""
    p0, p1 = np.array(p0, float), np.array(p1, float); d = p1 - p0; L = np.linalg.norm(d); d /= L; s = np.asarray(side, float); s = s - (s @ d) * d; s /= np.linalg.norm(s); u = np.cross(d, s); a = np.linspace(0, 2 * math.pi, m, endpoint=False)
    x = np.cos(a); y = np.sin(a) * (1 + .28 * -x) ; sec = np.stack([x * .5, y * .5], 1); k = np.linspace(0, 1, n) if n else np.array([0, .055, .085, .125, .30, .80, 1.]) if flare else np.array([0, .10, .28, .80, 1.]); P = []
    for q in k:
        c = chord * (taper[0] + (taper[1] - taper[0]) * q); th = t * (taper[0] + (taper[1] - taper[0]) * q); e = flare * math.exp(-(q / .072) ** 4); c *= 1 + .16 * e; th *= 1 + .55 * e; o = p0 + (p1 - p0) * q + u * (bend * 4 * q * (1 - q)); P.append(o + s * (sec[:, :1] * c) + u * (sec[:, 1:] * th))
    g = loft(P, caps=(caps, caps), capbulge=.6); q = np.clip(((g.v - p0) @ d) / L, 0, 1); g.at['uv'] = np.stack([q * L, (g.v - p0) @ s], 1); g.at['w'] = (w[0] + (w[1] - w[0]) * q)[:, None]; return g

def suspension(lod=0):
    """Right-hand side arms in car space. Returns list of (mesh, outboard bone key: c front corner, t track rod, r rear corner, d drive shaft)."""
    import body as BD, aero
    solid = lambda p: BD.OUT.pts(p[None], BD.TAB)[0] if p[2] < 0 else aero.GEAR.pts(p[None], np.zeros(1))[0]     # tub in front, gearbox behind
    def root(p0, p1, depth=.018):   # push the inboard end well under the skin, or pull it back when it goes too deep
        p0, p1 = np.array(p0, float), np.array(p1, float); d = (p0 - p1) / np.linalg.norm(p0 - p1); s = 0.; f = solid(p0)
        while f > -depth and s < .12: s += .004; f = solid(p0 + d * s)
        while f < -depth - .012 and s > -.10: s -= .004; f = solid(p0 + d * s)
        return p0 + d * s
    out = []
    link = lambda a, b, c, t, k, f=0.: out.append((blade(root(a, b), b, c, t, n=2, m=6) if lod else blade(root(a, b), b, c, t, m=12, flare=f), k)); F = lambda a, b, c, t: link(a, b, c, t, 'c', 1.)
    # ---- front: raised inboard ends, V-shaped wishbones
    ub, lb = np.array([.600, .452, -1.532]), np.array([.612, .205, -1.548])
    F([.120, .452, -1.700], ub + [0, 0, -.006], .056, .0150); F([.170, .505, -1.262], ub + [0, 0, .008], .056, .0150)
    F([.095, .326, -1.735], lb + [0, 0, -.006], .060, .0165); F([.115, .296, -1.180], lb + [0, 0, .008], .060, .0165)
    F([.140, .470, -1.500], lb + [-.045, .022, .004], .040, .0170)                      # push rod
    link([.118, .432, -1.742], [.585, .400, -1.652], .042, .0130, 't', 1.)          # track rod
    # ---- rear
    ub, lb = np.array([.555, .462, 1.530]), np.array([.560, .182, 1.548])
    R = lambda a, b, c, t: link(a, b, c, t, 'r')
    R([.098, .402, 1.255], ub + [0, 0, -.006], .058, .0150); R([.080, .385, 1.625], ub + [0, 0, .008], .054, .0150)
    R([.110, .225, 1.190], lb + [0, 0, -.006], .064, .0170); R([.078, .225, 1.665], lb + [0, 0, .008], .060, .0170)
    R([.100, .432, 1.330], lb + [-.055, .030, -.010], .040, .0165); R([.090, .300, 1.700], [.555, .330, 1.655], .040, .0130)
    # drive shaft with boots
    p0, p1 = np.array([.085, .318, 1.520]), np.array([.560, .330, 1.540]); d = (p1 - p0) / np.linalg.norm(p1 - p0); L = np.linalg.norm(p1 - p0)
    s = lathe([(.0185, 0), (.0185, L)], 6) if lod else lathe([(.020, -.01), (.046, .0), (.050, .012), (.044, .022), (.047, .032), (.039, .042), (.042, .052), (.033, .062), (.030, .070), (.0195, .078), (.0185, .09), (.0185, L - .09), (.0195, L - .078), (.030, L - .070), (.033, L - .062), (.042, L - .052), (.039, L - .042), (.047, L - .032), (.050, L - .02), (.05, L)], 16); s = s.xf(frame(p0, x=d, y=(0, 1, 0))); q = np.clip(((s.v - p0) @ d) / L, 0, 1); s.at['w'] = q[:, None]; s.set('uv', sw('rubber')); s.at['trim'] = np.ones((len(s.v), 1)); mid = (q > .17) & (q < .83); s.at['uv'][mid] = sw('steel'); out.append((s, 'd'))
    return out
