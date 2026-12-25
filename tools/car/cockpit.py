"""Driver, helmet, steering wheel, hands, head-rest collar, mirrors. Moving parts are authored in their bone frame."""
import math
import numpy as np
from numba import njit
from geo import *
from trim import sw, region
import body as BD
import livery
from wheels import blade

HEAD = np.array([0, .605, .020])                     # neck pivot in car space
SWC, SWT = np.array([0, .560, -.470]), math.radians(-24)   # steering wheel centre, tilt (top leans to the front)
SHOULDER = np.array([.172, .575, .035]); L1, L2 = .285, .255    # right arm
WRIST = np.array([.146, -.030, .062])                # right wrist in the steering wheel frame
EYE = np.array([0, .728, -.105])
def wheel_rest(): return T4(SWC, rx=SWT)

# ------------------------------------------------------------------ helmet, frame = head bone (pivot at the neck, helmet centre about 12 cm above)
HC = (0, .118, -.030)
@njit(inline='always')
def _shell(x, y, z):
    d = ellipsoid(x, y - .006, z - .006, .1195, .1255, .1440); c = ellipsoid(x, y + .052, z + .046, .0960, .070, .1080); d = smin(d, c, .075)
    d = smax(d, -.118 - y + .10 * (z + .02), .030); t = ellipsoid(x, y - .070, z - .105, .062, .030, .055); return smin(d, t, .045)
@njit(inline='always')
def _visor(x, y, z):
    """<0 inside the visor outline"""
    a = math.atan2(abs(x), -(z - .012)); h = .0395 - .0125 * sst(.5, 1.75, a); yc = .0065 + .008 * sst(.4, 1.8, a); q = (abs(y - yc) - h); e = (a - 1.78) * .115; return smax(q, e, .030)
@njit
def _helmet(x, y, z, T):
    x = abs(x); d = _shell(x, y, z); b = _visor(x, y, z); d -= .0016 * sst(.0, -.004, b);
    # visor pivot, chin vents, top winglets
    p = math.sqrt((y - .012) ** 2 + (z - .058) ** 2) - .0115; p = smax(p, -(d + .004), .002); d = min(d, smax(d - .0022, p, .002))
    v = rbox(x - .021, y + .083, z + .150, .0135, .0050, .03, .004); d = smax(d, -v, .002)
    w = smax(abs(x - .046 - .10 * (z - .06)) - .0040, smax(abs(z - .072) - .052, y - .1155 + .10 * max(.0, .075 - z) + .35 * max(.0, z - .085), .014), .005); d = smin(d, w, .018)
    # hollow neck opening
    n = ellipsoid(x, y + .02, z + .0, .088, .118, .102); return smax(d, -n, .006)
HELM = vec(_helmet)

def paint_helmet(m, visor=False):
    """Yellow shell, blue flames sweeping back from the visor, blue crown and chin, white separations."""
    from scipy.interpolate import PchipInterpolator
    arc = lambda P: np.arctan2(np.abs(P[:, 0]), -P[:, 2]) * .132; L = livery; m = L.start(m, 'hyellow')
    f1 = lambda P: L.feather(arc(P), P[:, 1], [(.205, -.052, .004), (.245, -.040, .017), (.300, -.008, .024), (.355, .030, .021), (.410, .062, .012)])
    f2 = lambda P: L.feather(arc(P), P[:, 1], [(.235, -.080, .003), (.290, -.062, .012), (.350, -.034, .013), (.415, .002, .010)])
    w = PchipInterpolator([-.150, -.112, -.075, -.02, .05, .10, .150], [-.01, .010, .030, .043, .036, .020, -.01]); crown = lambda P: np.where(P[:, 1] > .02, w(np.clip(P[:, 2], -.15, .15)) - np.abs(P[:, 0]), -.05)
    chin = lambda P: np.minimum(-.088 - P[:, 1] + .30 * np.maximum(0, .02 + P[:, 2]), .1); m = L.zone(m, lambda P: np.maximum(np.maximum(f1(P), f2(P)), np.maximum(crown(P), chin(P))), 'blue', .0036)
    w2 = PchipInterpolator([-.150, -.10, -.06, .0, .08, .150], [-.01, -.002, .006, .010, .005, -.01]); m = L.zone(m, lambda P: np.where(P[:, 1] > .02, w2(np.clip(P[:, 2], -.15, .15)) - np.abs(P[:, 0]), -.05), 'hyellow', .0028); vent = lambda P: np.maximum(np.maximum(np.abs(np.abs(P[:, 0]) - .021) - .0135, np.abs(P[:, 1] + .083) - .0050), P[:, 2] + .06); m = L.zone(m, lambda P: .0004 - vent(P), 'black', 0)
    if visor: m = L.zone(m, lambda P: np.array([-_visor(*p) for p in P]), 'visor', 0)
    return L.finish(m, (), 4.0e-4, .06, bw=14.)

def helmet(lod=0):
    m = sdf_mesh(HELM, np.zeros(1), (-.14, -.15, -.19), (.14, .16, .18), .0022, err=4e-5, maxlen=.012); m, inn = cut(m, lambda P: np.array([-_visor(*p) for p in P]), 3e-4)
    vis = m.pick(inn & (m.v[m.f].mean(1)[:, 2] < .09)); sh = m.pick(~(inn & (m.v[m.f].mean(1)[:, 2] < .09))); k = np.array([_helmet_in(*p) for p in sh.v[sh.f].mean(1)]); inner = sh.pick(k < .004); sh = sh.pick(k >= .004); o = T4(HC); return paint_helmet(sh).xf(o), decimate(vis, 3e-4, .05, border_w=20.).xf(o), decimate(inner, 8e-4, .08).xf(o)
@njit
def _rim(n):
    """Visor outline on the shell, right half from bottom to top."""
    P = np.empty((n, 3))
    for k in range(n):
        f = (k / (n - 1) - .5) * math.pi; lo, hi = 0., .3
        for i in range(40):
            r = (lo + hi) / 2; a = r * math.cos(f) / .115; y = .0065 + r * math.sin(f); q, w = 0., .3
            for j in range(40):
                t = (q + w) / 2; x, z = t * math.sin(a), .012 - t * math.cos(a)
                if _shell(x, y, z) < 0: q = t
                else: w = t
            if _visor(x, y, z) < 0: lo = r
            else: hi = r
        P[k] = x, y, z
    return P
def visor_seal():
    """Rubber edge around the visor."""
    from aero import hoop
    P = _rim(400); P = smooth_path(np.r_[P, P[-2:0:-1] * [-1, 1, 1]][::4], 104, True); E = np.eye(3) * 1e-4; N = np.array([[_shell(*(p + e)) - _shell(*(p - e)) for e in E] for p in P]); N /= np.linalg.norm(N, axis=1)[:, None]
    m = hoop(P + N * .0006, superring(.0019, .0015, 6, 3), N); m.set('uv', sw('black')); return m.xf(T4(HC))
@njit
def _plain(x, y, z, T): return smax(_shell(abs(x), y, z), -.100 - y, .01)
def plain_helmet():
    """Shell and visor in one smooth skin, for the distant car."""
    return paint_helmet(sdf_mesh(vec(_plain), np.zeros(1), (-.14, -.15, -.19), (.14, .16, .18), .0045, err=1e-4, maxlen=.02), True).xf(T4(HC))
@njit
def _helmet_in(x, y, z): return ellipsoid(x, y + .02, z, .088, .118, .102)

# ------------------------------------------------------------------ steering wheel, frame: x right, y up in the wheel plane, z towards the driver
@njit
def _swheel(x, y, z, T):
    x = abs(x); o = rbox(x, y - .004, 0., .138, .078, .05, .042); d = smax(o, abs(z) - .0125, .007); h = rbox(x - .0935, y - .002, 0., .0135, .040, .05, .012); d = smax(d, -h, .006)
    b = smax(rbox(x, y - .010, 0., .073, .060, .05, .018), abs(z - .003) - .0155, .006); d = smin(d, b, .006)
    g = capsule(x, y, z, .1265, -.044, .001, .1265, .050, .001, .0160, .0168); g -= .0010 * math.cos(y * 150.) * sst(.06, .04, abs(y)); d = smin(d, g, .010); s = rbox(x, y - .0835, z - .004, .058, .0075, .0125, .005); d = smin(d, s, .006)
    n = rbox(x, y + .085, 0., .055, .022, .05, .018); d = smax(d, -n, .006); lc = rbox(x, y - .034, z - .0215, .0425, .0235, .0045, .003); return smax(d, -lc, .001)
SWH = vec(_swheel)

@njit
def _hand(x, y, z, T):
    """Right hand on the right grip: grip axis (x=.1265, z=0), outside = +x, driver = +z"""
    x = x - .1265; d = ellipsoid(x - .030, y - .001, z - .010, .0165, .047, .031); d = smin(d, ellipsoid(x - .024, y + .006, z - .026, .019, .040, .018), .018)
    for i in range(4):
        yy = .0385 - .0232 * i; r = .0108 - .0006 * abs(i - 1.2); c = capsule(x, y, z, .034, yy, .004, .021, yy - .001, -.0245, r + .0008, r); c = smin(c, capsule(x, y, z, .021, yy - .001, -.0245, -.006, yy - .002, -.0275, r, r - .0004), .006); c = smin(c, capsule(x, y, z, -.006, yy - .002, -.0275, -.0225, yy - .003, -.010, r - .0004, r - .0014), .006); d = smin(d, c, .0055)
    t = capsule(x, y, z, .022, .004, .030, .002, .030, .0275, .0150, .0125); t = smin(t, capsule(x, y, z, .002, .030, .0275, -.012, .054, .0215, .0122, .0102), .006); d = smin(d, t, .009)
    w = capsule(x, y, z, .026, -.016, .028, .0195, -.030, .062, .0250, .0265); d = smin(d, w, .020); c = capsule(x, y, z, .0198, -.0295, .056, .0165, -.0365, .090, .0305, .0365); c = smax(c, -.131 * (x - .0165) - .278 * (y + .0365) + .952 * (z - .090), .004); d = smin(d, c, .006)
    # seams and cuff strap
    s = abs(((z - .070) + (y + .032) * -.25)); d -= .0016 * math.exp(-(s / .0045) ** 2); return d + .0006 * math.sin(y * 420.) * math.sin(x * 330. + z * 300.)
HAND = vec(_hand)

def steering():
    """Meshes by material group, all on the steering wheel bone."""
    trim, fab = [], []; m = sdf_mesh(SWH, np.zeros(1), (-.16, -.10, -.03), (.16, .11, .035), .0017, err=2.2e-4, maxlen=.03); c = m.v[m.f].mean(1); g = (np.abs(c[:, 0]) > .108) & (np.abs(c[:, 1] - .002) < .062); grip = m.pick(g); grip.at['uv'] = np.stack([grip.v[:, 1], np.arctan2(grip.v[:, 2], grip.v[:, 0]) * .016], 1); body_ = m.pick(~g); c = body_.v[body_.f].mean(1); fc = (body_.n[body_.f].mean(1)[:, 2] > .6) & (np.abs(c[:, 0]) < .084) & (np.abs(c[:, 1]) < .084) & (c[:, 2] > .008); pl = body_.pick(fc); pl.at['uv'] = region('dash', np.stack([(pl.v[:, 0] + .085) / .17, (pl.v[:, 1] + .085) / .17], 1)); body_ = body_.pick(~fc); body_.set('uv', sw('carbonblack')); trim += [body_, pl]; fab.append((grip, 'suede'))
    def button(x, y, col, r=.0058, h=.0065, z=.0185):
        a = lathe([(r + .0028, 0), (r + .0028, .002), (r + .0018, .0032), (r + .0002, .0032)], 14, 'z').xf(T4((x, y, z))); a.set('uv', sw('darkmetal')); b = lathe([(0, h), (r * .75, h * .97), (r, h * .75), (r, 0)], 14, 'z').xf(T4((x, y, z))); b.set('uv', sw(col)); trim.extend([a, b])
    for x, y, col in ((-.060, .058, 'red'), (.060, .058, 'yellow'), (-.060, .036, 'white'), (.060, .036, 'green'), (-.060, .014, 'blue'), (.060, .014, 'orange'), (-.060, -.008, 'black'), (.060, -.008, 'white'), (-.022, -.006, 'green'), (.022, -.006, 'red'), (-.112, .067, 'yellow'), (.112, .067, 'blue')): button(x, y, col, z=.0125 if abs(x) > .1 else .0185)
    for x, y, col in ((-.042, -.034, 'blue'), (0, -.034, 'yellow'), (.042, -.034, 'red')):     # rotaries
        a = lathe([(.0155, 0), (.0155, .0012), (.0112, .0022), (.0108, .0100), (.0095, .0115), (0, .0115)], 18, 'z').xf(T4((x, y, .0185))); a.set('uv', sw('grey')); b = box(.0022, .0110, .0014, .0005, 1).xf(T4((x, y + .0045, .0303), rz=0)); b.set('uv', sw(col)); trim.extend([a, b])
    for sx in (-1, 1):    # shift and clutch paddles
        for y0, y1, x0, x1, z in ((.004, .046, .040, .150, -.030), (-.046, -.014, .040, .132, -.034)):
            o = outline([(x0, y0 + .006), (x1 - .02, y0), (x1, y0 + .008), (x1 + .002, y1 - .008), (x1 - .02, y1), (x0, y1 - .008)], r=.008, step=.012); p = plate(o * [sx, 1], .0028, lambda P: np.stack([P[:, 0], P[:, 1], z - .008 * np.clip((np.abs(P[:, 0]) - .1) / .05, 0, 1) ** 2], 1), step=.02, edge=2); p.set('uv', sw('carbonblack')); trim.append(p)
    h = lathe([(.046, -.0125), (.044, -.022), (.030, -.026), (.030, -.040), (.034, -.042), (.034, -.052), (.024, -.056), (.021, -.075), (.020, -.26)][::-1], 20, 'z'); h.set('uv', sw('darkmetal')); trim.append(h)
    hands = [];
    r = sdf_mesh(HAND, np.zeros(1), (.07, -.09, -.05), (.21, .085, .125), .0017, err=3.6e-4, maxlen=.03); hands = [r, r.mirror()]
    for q in hands: q.at['uv'] = np.stack([q.v[:, 1], q.v[:, 2] + q.v[:, 0]], 1)
    # display: LCD and shift light strip share one quad texture (u 0..1, v 0..1; strip = top quarter)
    def quad(x0, x1, y0, y1, z, u0, u1, v0, v1): return Mesh([[x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z]], [[0, 1, 2], [0, 2, 3]], np.tile([0, 0, 1.], (4, 1)), uv=np.array([[u0, v0], [u1, v0], [u1, v1], [u0, v1]]))
    scr = join([quad(-.041, .041, .012, .056, .0176, 0, 1, 0, .75), quad(-.053, .053, .0785, .0885, .0168, 0, 1, .80, 1)])
    return trim, fab, hands, scr

# ------------------------------------------------------------------ driver
@njit
def _torso(x, y, z, T):
    x = abs(x); d = capsule(x, y, z, 0., .560, .035, .150, .560, .035, .072, .064); d = smin(d, ellipsoid(x, y - .45, z + .015, .165, .17, .115), .06); d = smin(d, capsule(x, y, z, 0., .58, .03, 0., .68, .0, .062, .058), .04)
    d = smin(d, capsule(x, y, z, .085, .305, -.10, .108, .335, -.66, .080, .060), .05); return d + .0025 * math.sin(y * 70. + 6 * math.sin(x * 14.)) * sst(.2, .3, y)
TORSO = vec(_torso)
@njit
def _arm(x, y, z, T):
    """Along +y from 0 to T[0]; radii T[1] -> T[2]; folds deepen towards the elbow end T[3] (0 start, 1 end)."""
    d = capsule(x, y, z, 0., 0., 0., 0., T[0], 0., T[1], T[2]); u = y / T[0]; k = 1 - abs(u - T[3]); a = math.atan2(x, z)
    return d - .0022 * clamp(k, 0., 1.) ** 2 * math.sin(y * 210. + 1.6 * math.sin(a * 2 + 1.) + 2.2 * math.sin(a + y * 30.)) - .0012 * math.sin(a * 3 + y * 60.)
ARM = vec(_arm)

def driver():
    t = sdf_mesh(TORSO, np.zeros(1), (-.26, .28, -.76), (.26, .70, .16), .006, err=1.8e-3, maxlen=.09); u = sdf_mesh(ARM, np.array([L1, .056, .046, 1.]), (-.075, -.07, -.075), (.075, L1 + .06, .075), .004, err=9e-4, maxlen=.05); f = sdf_mesh(ARM, np.array([L2, .0445, .0270, 0.]), (-.06, -.06, -.06), (.06, L2 + .02, .06), .004, err=9e-4, maxlen=.05)
    def stripes(m, side):   # blue band with yellow edges along the outside of the sleeve
        L = livery; m = L.start(m, 'suit'); d = lambda w: (lambda P: np.minimum(w - np.abs(P[:, 0]), side * P[:, 2])); m = L.zone(L.zone(m, d(.0185), 'yellow', 0, .02), d(.0140), 'belt', 0, .02); return L.finish(m, (), 9e-4, .06, bw=15.)
    u, f = stripes(u, -1), stripes(f, 1)
    for m in (t, u, f): m.at['uv'] = np.stack([m.v[:, 1], m.v[:, 0] + m.v[:, 2]], 1); m.at.pop('pl', 0)
    belts = []
    for s in (-1, 1): belts.append(sweep(smooth_path([[s * .115, .600, .105], [s * .108, .636, .045], [s * .098, .612, -.030], [s * .070, .530, -.118], [s * .030, .430, -.150]], 14), superring(.034, .0022, 10, 4), up=(0, .6, -.8)))
    b = join(belts); b.at['uv'] = b.at['uv']
    return t, u, f, b

@njit
def _collar(x, y, z, T):
    x = abs(x); i, f = tix(z); e = sst(-.20, -.375, z); top = tv(T, BD.yT, i, f) + .010 + .012 * sst(-.30, -.05, z) - .030 * e; o = BD.opening(x, z) + .0055; q = z + .03; r = math.sqrt(x * x + max(q, 0.) ** 2); inner = (.150 + .020 * sst(-.08, -.26, z) + .042 * e) - r; d = smax(o, inner, .022); d = smax(d, y - top + .05 * max(.0, .155 - r), .020); d = smax(d, .575 - y, .01); d = smax(d, -.385 - z, .030)
    return d
COLLAR = vec(_collar)
def collar():
    m = sdf_mesh(COLLAR, BD.TAB, (-.25, .56, -.40), (.25, .78, .22), .0036, err=2.2e-4, maxlen=.05); m.at['uv'] = np.stack([m.v[:, 0], m.v[:, 2]], 1); return m

@njit
def _hans(x, y, z, T):
    x = abs(x); r = math.sqrt(x * x + (z - .02) ** 2); d = smax(abs(r - .112) - .011, abs(y - .642 - .05 * (z - .02)) - .040, .012); d = smax(d, -.02 - z, .02); y2 = capsule(x, y, z, .095, .640, -.01, .088, .560, -.115, .024, .018); return smin(d, y2, .02)
HANS = vec(_hans)
def hans(): m = sdf_mesh(HANS, np.zeros(1), (-.15, .52, -.15), (.15, .70, .15), .004, err=9e-4, maxlen=.05); m.set('uv', sw('carbonblack')); return m

# ------------------------------------------------------------------ mirrors
MC = np.array([.450, .694, -.655])
def _mirror(z, inset=0., n=46):
    """Housing outline at depth z, points gathered at the corners."""
    st = lambda a, b: float(sst(a, b, z)); q = min(max((z + .070) / .070, 0.), 1.); k = max(1 - (1 - q) ** 2.5, 1e-9) ** .4; a = .088 * (1 - .10 * st(0., -.06)) * k - inset; b = .037 * (1 - .22 * st(0., -.07)) * k - inset
    P = superring(a, b, 1440, 4.2); d = np.roll(P, -1, 0) - P; h = np.arctan2(d[:, 1], d[:, 0]); t = np.abs((np.roll(h, -1) - h + math.pi) % (2 * math.pi) - math.pi); w = np.r_[0, np.cumsum(np.linalg.norm(d, axis=1) / a + .45 * t)]
    u = np.interp(np.linspace(0, w[-1], n, endpoint=False), w, np.arange(1441)); P = np.r_[P, P[:1]]; l = u.astype(int); f = (u - l)[:, None]; Q = P[l] * (1 - f) + P[l + 1] * f; return np.c_[Q, np.full(n, z)]
def mirror():
    """Housing around the origin, glass on +z; the stalks end inside the housing."""
    M = T4(MC, ry=math.radians(-9), rx=math.radians(4)); R = [(z, 0.) for z in (-.070, -.0697, -.0688, -.0670, -.0635, -.0570, -.0460, -.0300, -.0110)] + [(.0010, .0002), (.0034, .0013), (.0042, .0033), (.0034, .0053), (.0010, .0064), (-.0050, .0067)]
    h = grid(np.stack([_mirror(*r) for r in R]), cv=True); c = h.v[h.f].mean(1); n = np.cross(h.v[h.f[:, 1]] - h.v[h.f[:, 0]], h.v[h.f[:, 2]] - h.v[h.f[:, 0]]); h = h.flip() if n[c[:, 2] < -.02, 2].sum() > 0 else h; h.at['uv'] = h.v[:, :2]; h = h.xf(M)
    P, f = fill(_mirror(-.0025, .0060)[:, :2], .04); g = Mesh(np.c_[P, np.full(len(P), -.0025)], f, np.tile([0, 0, 1.], (len(P), 1))).xf(M); g.set('uv', sw('mirror'))
    s = blade([.232, .612, -.665], MC + [-.055, -.022, -.042], .050, .0085, n=8, taper=(1.15, .75), bend=.012); s.at.pop('w'); s2 = blade([.236, .556, -.655], MC + [-.020, -.023, -.038], .034, .0065, n=8, taper=(1.1, .7), bend=-.010); s2.at.pop('w'); return h, g, join([s, s2])
