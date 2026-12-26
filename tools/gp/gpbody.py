"""Bodywork of the two-stroke GP bike "Brenta 500" (class of 1994): one closed fairing, flat-sided tank, long rising tail. Same frame and same kernel as the 600
(tools/bike/body.py), own tables and outlines. Every outline was measured in the photo: camera rebuilt from the two wheels, pixels thrown back on the side view."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '../bike'), os.path.join(HERE, '../car')]
import body as BD
from body import *
ROWS2 = {}
def row(name, *pts, s=.012): ROWS2[name] = curve(*pts, s=s)
UP = lambda y: y + .022 * float(np.clip((y - .62) / .18, 0, 1))                       # the grips of our rider are higher than those in the photo: the front follows by 2 cm
up = lambda *P: [(z, UP(y), *r) for z, y, *r in P]
# ---- fairing over the height y: line of the nose tip, its half width and depth in plan (round front), half width of the sides behind it
row('nZ', (.05, -.800), (.70, -.800), (.750, -.803), (.775, -.798), (.814, -.783), (.847, -.764), (.887, -.728), (.928, -.688), (.944, -.664), (1.010, -.580), (1.050, -.519), (1.079, -.476), (1.094, -.445), (1.2, -.30), s=.006)
row('nW', (.05, .040), (.10, .060), (.15, .106), (.20, .140), (.25, .156), (.40, .162), (.60, .166), (.74, .166), (.82, .160), (.90, .152), (.95, .146), (1.01, .134), (1.05, .122), (1.08, .108), (1.10, .092), (1.2, .06), s=.008)
row('nL', (.05, .140), (.74, .138), (.90, .124), (1.01, .110), (1.08, .090), (1.10, .078), (1.2, .06), s=.008)
row('kW', (.05, .030), (.10, .060), (.13, .084), (.15, .108), (.175, .1275), (.20, .1435), (.25, .168), (.30, .189), (.35, .204), (.40, .2125), (.50, .2185), (.60, .2185), (.70, .2215), (.76, .2190), (.82, .2100), (.88, .1965), (.93, .1810), (.98, .1640), (1.03, .1450), (1.08, .118), (1.2, .07), s=.009)
# ---- fairing over the length z: share of the half width, ridge, how far it stands out; front edge over y
row('kZ', (-.60, 1.), (-.30, 1.0), (-.15, .985), (.0, .94), (.10, .89), (.20, .825), (.30, .745), (.40, .66), s=.03)
row('kR', (-.86, .712), (-.75, .706), (-.60, .698), (-.45, .690), (-.33, .684), (-.11, .690), (.05, .690), s=.03)
row('kO', (-.86, .002), (-.70, .005), (-.55, .010), (-.40, .0125), (-.20, .0115), (-.05, .008), (.10, .004), s=.03)
row('kF', (.05, -.470), (.18, -.480), (.26, -.474), (.35, -.473), (.408, -.500), (.489, -.574), (.578, -.632), (.65, -.691), (.70, -.75), (1.2, -.75), s=.012)
# ---- tank over z: top, half width at the shoulder; rear line over y
row('tT', (-.40, .930), (-.32, .946), (-.24, .957), (-.16, .964), (-.05, .967), (.05, .966), (.12, .961), (.2, .955), s=.02)
row('tW', (-.40, .100), (-.34, .118), (-.26, .138), (-.18, .151), (-.08, .157), (.02, .154), (.10, .145), (.17, .134), (.25, .125), s=.02)
row('tR', (.60, .150), (.76, .158), (.80, .166), (.86, .168), (.90, .160), (.93, .142), (.955, .110), (1.05, .02), s=.010)
# ---- tail over z: top, underside, half width
row('uT', (.10, .790), (.20, .797), (.30, .806), (.42, .826), (.50, .848), (.535, .862), (.555, .886), (.575, .926), (.592, .950), (.62, .9645), (.70, .9755), (.85, .993), (.97, 1.004), (1.03, 1.003), (1.10, .990), s=.006)
row('uB', (.04, .735), (.10, .716), (.16, .703), (.26, .692), (.43, .682), (.53, .684), (.60, .700), (.70, .748), (.80, .800), (.90, .852), (1.00, .905), (1.10, .955), s=.018)
row('uW', (.04, .104), (.16, .116), (.30, .127), (.42, .131), (.55, .129), (.66, .121), (.80, .107), (.92, .092), (1.00, .080), (1.10, .062), s=.025)
# ---- seat pad
row('pT', (.12, .812), (.16, .817), (.20, .826), (.24, .8345), (.32, .843), (.42, .857), (.50, .871), (.56, .886), s=.010)
row('pW', (.12, .052), (.165, .072), (.20, .090), (.24, .102), (.32, .112), (.42, .116), (.50, .110), (.56, .096), s=.012)
R2 = {n: i for i, n in enumerate(ROWS2)}; TAB = np.stack([ROWS2[n] for n in ROWS2]); BD.TAB, BD.R = TAB, R2
nZ, nW, nL, kW, kZ, kR, kO, kF, tT, tW, tR, uT, uB, uW, pT, pW = range(len(R2))
tab = lambda n: (lambda q: np.interp(q, Z0 + DZ * np.arange(NZ), TAB[R2[n]]))
@njit
def at(T, r, q): i, f = tix(q); return tv(T, r, i, f)
REC = (-.373, .688, -.336, .530, .0195)                                       # stepped-in field behind the front of the side: its front edge (z, y above; z, y below), depth
@njit
def _side(y, z, T):
    """Half width of the fairing behind the round nose: sides with one long ridge, set in below it."""
    i, f = tix(y); j, g = tix(z); u = y - tv(T, kR, j, g); w = tv(T, kW, i, f); o = tv(T, kO, j, g)
    if u < 0: w = smax(w, w + o + .62 * u, .004)
    else: w = w + o * (1 - sst(0., .10, u))
    w *= tv(T, kZ, j, g)
    if z > -.40 and z < -.03:                                                 # the field: deep at the front edge, flush at its rear end
        e = REC[0] + (REC[2] - REC[0]) * (REC[1] - y) / (REC[1] - REC[3]); t = clamp((z - REC[0]) / .30, 0., 1.)
        w -= REC[4] * sst(-.0012, .0012, z - e) * (1 - t) ** .8 * sst(0., .014, .678 - .115 * (z + .373) - y) * sst(-.001, .010, y - .4905 - .178 * (z + .601))
    return w
@njit
def _K(x, y, z, T):
    """One-piece fairing with its round nose; the front edge is rolled inwards."""
    i, f = tix(y); zn = tv(T, nZ, i, f); a = tv(T, nW, i, f); L = tv(T, nL, i, f); w = _side(y, z, T); zc = zn + L; t = clamp((z - zc) / (-.400 - zc), 0., 1.); w = a + (w - a) * (1 - (1 - t) ** 1.7) if z > zc else a
    q = max(1. - (z - tv(T, kF, i, f)) / .045, 0.) if y < .69 else 0.; w -= .010 * min(q, 1.4) ** 2 * sst(.70, .60, y); e = max(zc - z, 0.) / L; q = sabs(x, .001) / max(w, .01); m = (e * L + q * w) / (e + q + 1e-6)
    d = ((e ** 2.15 + q ** 2.15) ** (1 / 2.15) - 1) * m * .86 if e + q > .05 else -.8 * min(w, L)
    return smax(d, (.1385 - y) * .97, .010)
@njit
def _T(x, y, z, T):
    """Tank: flat top with firm shoulders, flat sides, a field for the knee with a firm front border."""
    j, g = tix(z); t = tv(T, tT, j, g); w = tv(T, tW, j, g); X = sabs(x, .0015); s = .905 - y; k = sst(-.082, -.052, z + .20 * (y - .83)) * sst(.892, .872, y); w = w - .10 * max(s, 0.) - .0215 * k - .012 * k * sst(.87, .80, y)
    d = smax((X - w) * .93, (y - t + .55 * X * X) * .97, .030); d = smax(d, (X * .62 + y * .78 - (w * .62 + t * .78) + .0190) * .97, .012); return smax(d, (z - at(T, tR, y)) * .86, .020)
@njit
def _U(x, y, z, T):
    """Seat unit and tail: flat sides, crowned top, closed end."""
    j, g = tix(z); t = tv(T, uT, j, g); b = tv(T, uB, j, g); w = tv(T, uW, j, g); X = sabs(x, .001); v = y - b; d = smax((X - w + .13 * max(v - .06, 0.) + .22 * max(.05 - v, 0.)) * .92, (y - t + .55 * X * X) * .80, .018); d = smax(d, (b - y) * .86, .006); return smax(d, (z - 1.040 + .22 * (y - .95) + 1.2 * X * X) * .93, .020)
@njit
def _U1(x, y, z, T): return _U(x, y, z, T) - .0130 * sst(.500, .560, z)
@njit
def _P(x, y, z, T):
    """Thin seat pad of closed foam."""
    j, g = tix(z); t = tv(T, pT, j, g); X = abs(x); d = smax((X - tv(T, pW, j, g)) * .9, (y - t + .9 * X * X) * .9, .009); d = smax(d, (t - .036 - y) * .9, .004); d = smax(d, .176 - z + .4 * X * X / .1, .010); return smax(d, (z - .536) * .85, .006)
@njit
def _Q(x, y, z, T): return (abs(x) - .1090 - .06 * (y - .62)) * .96                    # carbon panel under the seat
@njit
def _G(x, y, z, T):
    """Front mudguard, closed volume round the tyre, flat top line towards the front."""
    r, a = polar(y, z, False); u, v = sabs(x, .001) / .0735, max(r - .250, 0.) / (.0660 + .012 * sst(70., 50., a) + .0030 * math.exp(-abs(x) / .012)); return ((u ** 2.7 + v ** 2.7) ** (1 / 2.7) - 1) * .070 if u + v > .05 else -.06
@njit
def _H(x, y, z, T): r, a = polar(y, z, True); u, v = sabs(x, .001) / .1040, max(r - .245, 0.) / (.0880 + .090 * sst(95., 30., a)); return ((u ** 2.7 + v ** 2.7) ** (1 / 2.7) - 1) * .080 if u + v > .05 else -.06
FAIR, TANK, TAIL, HUMP, PAD, PANEL, GUARD, HUG = (vec(f) for f in (_K, _T, _U, _U1, _P, _Q, _G, _H))

# ------------------------------------------------------------------ outlines in the side view, points (z, y[, corner radius]); the ones through up() stand 2 cm higher than in the photo
O_FAIR = shape(*up((-.95, .7010, 0), (-.746, .6930, .02), (-.719, .673, .03), (-.691, .650, .04), (-.652, .610, .06), (-.632, .578, .06)), (-.600, .528, .08), (-.574, .489, .08), (-.530, .444, .08), (-.500, .408, .05), (-.479, .381, .04), (-.473, .347, .05), (-.476, .313, .05), (-.473, .262, .06), (-.480, .212, .03), (-.474, .165, .02), (-.440, .120, 0), (.300, .120, 0), (.303, .158, .014), (.350, .2210, .008), (.318, .2350, .05), (.104, .2630, .03), (.067, .270, .02), (.061, .300, .02), (.082, .333, .03), (.114, .383, .05), (.1475, .451, .02), (.146, .486, .02), (.125, .513, .03), (.060, .560, .10), *up((-.068, .645, .10), (-.111, .674, .06), (-.195, .686, .08), (-.279, .690, .10), (-.384, .699, .10), (-.487, .713, .08), (-.529, .726, .05), (-.570, .750, .03), (-.584, .773, .03), (-.580, .800, .04), (-.559, .834, .05), (-.528, .866, .06), (-.487, .8875, .08), (-.404, .9205, .10), (-.300, .9470, .004), (-.272, .9660, .008), (-.262, .9790, .006), (-.355, .9560, .08), (-.438, .9400, .10), (-.562, .9270, .10), (-.95, .9270, 0)))
FOOT = lambda z: UP(.9270) + np.interp(z, [-.95, -.562, -.438, -.355, -.262], [0, 0, .0130, .0290, .0520])
O_OPEN = shape((-.187, .5660, .010), (-.196, .5900, .010), (-.279, .5905, .02), (-.336, .5840, .006), (-.323, .5430, .008)); O_SCOOP = shape((-.100, .3260, .008), (-.200, .3180, .006), (-.118, .2700, .010))
X, Y, Z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2]); mn = lambda *a: np.minimum.reduce([np.broadcast_to(q, np.shape(a[0])) for q in a])
O_ARCH = lambda P: mn(.1010 - X(P), -.352 - Z(P) + .5 * np.maximum(X(P) - .07, 0), .45 - Y(P))                  # room for the front wheel in the belly
_int = shape((.013, .7230, .012), (.104, .7230, .020), (.088, .7560, .026), (.050, .7790, .026), (.013, .7830, .010), axes=(0, 1)); O_INT = lambda P: mn(_int(P), -.66 - Z(P))          # one of the two intakes, seen from the front
O_TANK = shape((-.345, .8740, .012), (-.236, .8200, .06), (-.152, .7680, .06), (-.022, .6850, .016), (.040, .7300, .06), (.104, .7620, .05), (.166, .7960, .006), (.25, .83, 0), (.25, 1.05, 0), (-.352, 1.05, 0))
O_TAIL = lambda P: (Z(P) - .083 - 1.30 * (Y(P) - .722)) * .61
O_PANEL = shape((.084, .7280, .010), (-.004, .6660, .010), (.2060, .5290, .012), (.2490, .5360, .02), (.293, .560, .05), (.336, .592, .06), (.424, .641, .08), (.520, .690, .01), (.500, .720, .01), (.300, .7300, .02))
O_OVAL = shape((.210, .6420, .03), (.196, .6720, .03), (.150, .6830, .03), (.108, .6660, .03), (.095, .6380, .03), (.112, .6130, .03), (.150, .6080, .03), (.194, .6200, .03))
O_HPAD = shape((.40, .8960, 0), (.700, .8960, .012), (.722, .9160, .02), (.690, 1.05, 0), (.40, 1.05, 0))
SLOT = dict(red=('#c80d12', 0), white=('#f4f5f3', 0), yellow=('#ffc60c', 0), black=('#060607', 0), inner=('#0d0d0f', 1), satin=('#131416', 1), grip=('#2c2e33', .94))
CL.PAL = {k: i for i, k in enumerate(SLOT)}; CL.PART = dict(fair=0, tank=1, tail=2, grip=10); BD.SLOT = SLOT
CL.ATLAS = dict(big=[4, 4, 1496, 250], num=[1512, 4, 532, 500], tnum=[1512, 512, 532, 500], vigo=[4, 262, 1100, 130], yel=[4, 400, 330, 440], tank=[344, 400, 560, 110], five=[344, 520, 330, 110], arm=[344, 640, 700, 130])          # pixels of a picture of 2048 x 1024
joint = lambda P: Y(P) - .4885 - .178 * (Z(P) + .601)                                                       # seam between upper and lower half
B_FAIR = [(lambda P: np.where(Z(P) > -.77, Y(P) - tab('kR')(Z(P)), 1.), .0040), (lambda P: np.where((Y(P) < .70) & (Y(P) > .52), Z(P) - (REC[0] + (REC[2] - REC[0]) * (REC[1] - Y(P)) / (REC[1] - REC[3])), 1.), .0030)]
L_FAIR = [(joint, lambda P: mn(-.030 - Z(P), Z(P) + .62), 0)]; L_TAIL = [(lambda P: Z(P) - .640 + .30 * (Y(P) - .85), lambda P: Y(P) - .69, 0)]
g_low, h_low = BD._rg([(50, .334), (56, .322), (64, .312), (75, .290), (88, .262), (98, .230), (107, .178), (114, .146), (124, .142), (132, .178), (141, .232), (150, .258), (156, .262), (160, .270)]), BD._rg([(-10, .330), (0, .320), (15, .318), (30, .322), (45, .318), (62, .330), (80, .326), (110, .322)])
def O_GUARD(P): r, a = pol(P, False); return mn((r - g_low(a)) * .8, (a - 55.0 - 260 * np.maximum(X(P) - .004, 0)) * .0052, (156 - 90 * X(P) - a) * .0052)
def O_HUG(P): r, a = pol(P, True); return mn((r - h_low(a)) * .8, (a - 14) * .0052, (108 - 330 * np.maximum(X(P) - .004, 0) - a) * .0052)
def build(fast=False):
    q = 1.3 if fast else 1.; out = {}
    out['fair'] = skin(FAIR, (-.012, .115, -.84), (.25, 1.04, .37), .0030 * q, 'fair', 'red', None, [O_FAIR], [O_OPEN, O_SCOOP, O_ARCH, O_INT], B_FAIR, L_FAIR)
    out['tank'] = skin(TANK, (-.012, .66, -.37), (.18, .99, .19), .0027 * q, 'tank', 'red', None, [O_TANK, lambda P: Z(P) + .352], ())
    out['tail'] = skin(TAIL, (-.012, .66, .05), (.15, 1.02, 1.06), .0028 * q, 'tail', 'red', None, [O_TAIL], (), (), L_TAIL)
    out['hpad'] = skin(HUMP, (-.012, .87, .50), (.15, 1.00, .75), .0030 * q, 'grip', 'grip', None, [O_HPAD], edge=.013, rim='grip'); return out
def covers(fast=False):
    """Unpainted panels of the right half."""
    q = 1.3 if fast else 1.; pn = BD.dense(PANEL, (.06, .51, -.03), (.14, .74, .54), .0036 * q, [O_PANEL], [O_OVAL]); V, A = simplify(pn.v, pn.f, pn.n, 0, 4e-4, .06, 8.)[:2]; pn = field_normals(PANEL, TAB, V, A); pn = join([pn, strip(pn, .008)])
    return dict(panel=pn, guard=shell(GUARD, (-.012, .42, -1.0), (.09, .66, -.40), .0028 * q, [O_GUARD], 4e-4), hug=shell(HUG, (-.012, .36, .22), (.12, .70, .84), .0034 * q, [O_HUG], 5e-4), pad=sdf_mesh(PAD, TAB, (-.012, .765, .15), (.14, .90, .56), .0032 * q, err=4e-4, maxlen=.05, sym=True))
def ducts(): return BD.pocket(FAIR, (.0, .70, -.83), (.13, .81, -.70), O_INT, .050), BD.pocket(FAIR, (.10, .25, -.22), (.24, .345, -.08), O_SCOOP, .030)
def screen(nu=18, nv=7):
    """One clean sheet of the screen as a grid. Returns the sheet with uv.x = 0 at the foot .. 1 at the top, its upper edge and its foot."""
    zt, W, L = tab('nZ'), tab('nW'), tab('nL'); foot = lambda z: FOOT(z) - .004; top = lambda z: 1.0930 - .50 * np.maximum(z + .447, 0)
    def z_(t, y): return np.where(t < 1, zt(y) + L(y) * (1 - np.cos(np.minimum(t, 1) * math.pi / 2) ** (2 / 2.15)), zt(y) + L(y) + (t - 1) * .16)
    def x_(t, y): z = z_(t, y); zc = zt(y) + L(y); q = np.clip((z - zc) / (-.400 - zc), 0, 1); return np.where(t < 1, W(y) * np.sin(np.minimum(t, 1) * math.pi / 2) ** (2 / 2.15), W(y) + (tab('kW')(y) * tab('kZ')(z) - W(y)) * (1 - (1 - q) ** 1.7))
    def y_(t, f, y):
        for _ in range(80): y = .5 * y + .5 * f(z_(t, y))
        return y
    a = np.linspace(0, 3.4, 680); y0, y1 = y_(a, foot, 0 * a + 1.), y_(a, top, 0 * a + 1.08); k = np.nonzero((z_(a, y0) > -.274) | (y1 - y0 < .008))[0]; tm = a[k[0] - 1]; u = np.linspace(-1, 1, 2 * nu + 1); t = np.abs(u) * tm; y0, y1 = y_(t, foot, 0 * t + 1.), y_(t, top, 0 * t + 1.08)
    v = np.linspace(0, 1, nv + 1); y = y0[:, None] + (y1 - y0)[:, None] * v; TT = np.tile(t[:, None], (1, nv + 1)); P = np.stack([np.sign(u)[:, None] * x_(TT, y), y, z_(TT, y)], 2); n = nv + 1; i = (np.arange(2 * nu)[:, None] * n + np.arange(nv)).ravel(); F = np.r_[np.stack([i, i + 1, i + n], 1), np.stack([i + 1, i + n + 1, i + n], 1)]
    m = Mesh(P.reshape(-1, 3), F, vnormals(P.reshape(-1, 3), F))
    if (m.n[:, 2] < 0).mean() < .5: m = Mesh(m.v, m.f[:, ::-1], -m.n)
    m.v = m.v + m.n * .0014; m.at['uv'] = np.stack([np.tile(v, 2 * nu + 1), np.zeros(len(m.v))], 1); Q = m.v.reshape(2 * nu + 1, n, 3); return m, Q[:, -1], Q[:, 0]
SCREWS = [(FAIR, (-.575, .4760), (-.498, .4900), (-.332, .5200), (-.120, .5575), (.020, .5700), (.112, .4960), (.092, .3700), (.268, .2200), (-.440, .3300), (-.420, .2100), (-.285, .9800), (-.560, .9400), (-.700, .7350)), (TANK, (-.300, .8850)), (TAIL, (.205, .7350), (.440, .7300), (.600, .7500), (.665, .9100)), (PANEL, (.060, .6900), (.190, .5550), (.330, .6550), (.045, .6500))]
def on2(F, z, y):
    x = np.linspace(.30, 0, 1201); d = F.pts(np.stack([x, 0 * x + y, 0 * x + z], 1), TAB); k = np.nonzero(d < 0)[0][0]; p = np.array([x[k] + (x[k - 1] - x[k]) * d[k] / (d[k] - d[k - 1]), y, z]); n = grad(F, TAB, p[None], 5e-4)[0]; return p, n / np.linalg.norm(n)
def screws(): return join([BD.quick(*on2(F, z, y)) for F, *P in SCREWS for z, y in P])
def pictures(m):
    """Words, numbers and the yellow sticker on the finished bike (both halves)."""
    m.at['uv'] = np.tile([.9999, .0001], (len(m.v), 1)); d, s = CL.decal, CL.sides
    m = d(m, 'num', (0, .8620, -.750), (-1, 0, 0), (0, .756, .655), .205, .13, h=.176, part='fair')
    m = s(m, 'tnum', (.110, .8930, .8150), .176, .06, dir_=(0, -.28, -1), up=(0, 1, -.28), face=.3, h=.156, part='tail')
    m = s(m, 'big', (.205, .4720, -.2050), .520, .10, dir_=(0, -.175, -1), up=(0, 1, -.175), face=.2, h=.0870, part='fair')
    m = s(m, 'vigo', (.150, .2080, -.0850), .350, .10, dir_=(0, -.13, -1), up=(0, 1, -.13), face=.2, h=.0400, part='fair')
    m = s(m, 'yel', (.215, .5900, -.4520), .098, .08, dir_=(0, -.05, -1), up=(0, 1, -.05), face=.3, h=.1260, part='fair')
    m = s(m, 'tank', (.140, .9120, -.1450), .170, .06, dir_=(0, -.02, -1), up=(0, 1, 0), face=.2, h=.0330, part='tank')
    m.at['uv'][:, 1] = m.at['uv'][:, 1] * 2 - 1; return m
