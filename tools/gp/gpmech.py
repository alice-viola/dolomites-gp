"""Everything on the 500 that is not bodywork. What fits is taken over from the 600 (tools/bike/mech.py) in other colours; own are the beam, wheels, swingarm and the four expansion chambers."""
import mech as ME, fittings as CP
from mech import *
from gpbody import *
trim.SW.update(silver=('#d0d3d7', .46, .92), rawalu=('#c6c9cd', .46, .92), tin=('#b07f35', .24, 1), graphite=('#1c1d20', .50, .30)); trim.SW['tape'] = ('#0a0a0c', .30, 0); trim.NAMES[:] = list(trim.SW); assert len(trim.NAMES) <= 48
trim.REG.update(chamb=(0, 512, 512, 256), tag1=(512, 896, 256, 64), tag2=(512, 960, 256, 64))                                                 # raw welded sheet of the expansion chambers, drawn by js/car/gp.js: u along the pipe, v round it
def recol(m, **mp):
    m = m.copy(); uv = m.at['uv'].copy()
    for a, b in mp.items(): m.at['uv'][np.abs(uv - sw(a)).max(1) < 1e-5] = sw(b)
    return m
def re(L, pick, **mp): return [(g, recol(m, **mp) if i in pick else m, b, t) for i, (g, m, b, t) in enumerate(L)]
# ------------------------------------------------------------------ wheels: three broad hollow spokes
@njit
def _rim(x, y, z, T):
    r = math.sqrt(y * y + z * z) + 1e-9; s = 6.283185307179586 / 3; a = math.atan2(z, y); a -= s * math.floor(a / s + .5); u = clamp((r - .04) / (T[0] - .055), 0., 1.); t = abs(r * math.sin(a)); w = .0290 - .0050 * sst(.045, .115, r) + .0210 * sst(.145, .206, r); hx = T[2] + (T[3] - T[2]) * u
    if r * math.cos(a) < 0: t = 1.
    q = t - w; d = smax(q, abs(x) - hx, .004); d = smax(d, (q + abs(x) - hx + .0085) * .7071, .003); o = smax(t - .0100 - .0070 * sst(.115, .165, r), abs(r - .1330) - .0400, .010); d = smax(d, -o, .0040); d = smax(d, r - T[0] + .012, .002)
    hub = smax(r - .0380 - .012 * sst(T[1] * .4, T[1] * .75, abs(x)), abs(x) - T[1], .004); d = smin(d, hub, .014); band = smax(abs(r - T[0] + .0175) - .0052, abs(x) - T[3] - .010, .004); d = smin(d, band, .012); return smax(d, .0135 - r, .002)
def rim(front):
    zc, y0, W = (ZF, RF, .0505) if front else (ZR, RR, .0775); T = np.array([.2140, .046 if front else .062, .024 if front else .030, .0150]); M = T4((0, y0, zc), rx=math.radians(-25 if front else 12)); f = field(_rim, (-.07, -.21, -.21), (.07, .21, .21), .0025, 8e-4, 'gloss', T, .09)
    p = [(.2235, W - .008), (RIM, W - .004), (RIM, W - .001), (.2242, W + .0012), (.2242, W + .0012), (.2150, W + .0012), (.2150, W + .0012), (.2125, W - .001), (.2090, W - .012), (.2030, W - .020), (.1968, W - .036)]; q = p + [(r, -x) for r, x in p[::-1]]; return f.xf(M), dye(lathe(q, 54), 'gloss').xf(M)
def rim_blur(front):
    zc, y0 = (ZF, RF) if front else (ZR, RR); rr = np.array([.040, .055, .085, .11, .15, .19, .1975]); u = np.clip((rr - .04) / .159, 0, 1); w = np.array([.0290, .0285, .0265, .0170, .0150, .0400, .050]); cov = np.clip(3 * w / (math.pi * rr), 0, 1); cov[-1] = 1.; out = []
    for s in (1, -1): m = lathe(np.stack([rr, s * ((.024 if front else .030) - .0090 * u)], 1)[::-s], 32); m.at['cov'] = np.interp(np.hypot(m.v[:, 1], m.v[:, 2]), rr, cov)[:, None]; out.append(m)
    return join(out).xf(T4((0, y0, zc)))
# ------------------------------------------------------------------ front end, frame
def fork(): L = re(ME.fork(), (1,), chrome='tin'); return re(L, (2, 3), anod='silver', goldano='rawalu')
def controls(): return ME.controls()
ME.SPAR = SPAR = np.array([(.806, -.405, .034), (.788, -.300, .040), (.744, -.190, .042), (.675, -.066, .043), (.609, .046, .042), (.549, .1230, .040), (.492, .1480, .040), (.440, .1480, .041), (.372, .1420, .041)])
def brushed(m):
    """Polished sheet: the brushed picture of the sheet laid on from the side, over edges too, so nothing splits."""
    m = m.copy(); m.at['uv'] = region('brush', np.stack([(m.v[:, 2] - .08) / .66, (m.v[:, 1] - .26) / .36], 1)); return m
def tag(name, c, n, w, h, up=(0, 1, 0), F=None, k=5):
    """Small label from the sheet, w x h, face along n; F: field of a curved panel it lies on."""
    n = np.asarray(n, float) / np.linalg.norm(n); u = np.cross(up, n); u /= np.linalg.norm(u); v = np.cross(n, u); a, b = np.meshgrid(np.linspace(0, 1, k), np.linspace(0, 1, 2 if F is None else 4), indexing='ij'); P = np.asarray(c, float) + ((a - .5) * w)[..., None] * u + ((b - .5) * h)[..., None] * v
    if F is not None:
        q = P.reshape(-1, 3)
        for _ in range(12): q = q - n * np.clip(F.pts(np.ascontiguousarray(q), TAB) - .0006, -.02, .02)[:, None]
        P = q.reshape(P.shape)
    g = grid(P, uv=region(name, np.stack([a, b], -1).reshape(-1, 2)).reshape(*a.shape, 2)); return g if (g.n @ n).mean() > 0 else g.flip()
def frame_():
    X_ = lambda z: float(FX(np.array(z))); seat = lambda y, z, r, r1: rev((X_(z) + .0160, y, z), (1, 0, 0), [(r, -.003), (r, .0012), (r, .0012), (r - .0010, .0022), (r - .0010, .0022), (r1, .0022), (r1, .0022), (r1, -.004)], 16, 'rawalu'); sp = lambda *a: recol(ME.spar(*a), satin='rawalu'); out = [('trim', join([recol(ME.spar(0, .345, 10, -.0025, .965), satin='satin'), sp(.335, 9, 15), seat(.440, .1440, .0275, .0205), seat(.560, .108, .0165, .0125)]), FRAME, True)]
    out.append(('trim', rev(stem(.690), AX, [(0, 0), (.034, 0), (.034, 0), (.0365, .004), (.0365, .020), (.0330, .024), (.0330, .144), (.0365, .148), (.0365, .162), (.034, .166), (.034, .166), (0, .166)], 22, 'rawalu'), FRAME, False))
    out.append(('trim', join([nut((X_(.14) + .0125, *PIV[1:]), (1, 0, 0), .0178, .0095, 'silver', 'hole'), cap((X_(.108) + .0125, .560, .108), (1, 0, 0), .0125, .0070, 'darkmetal', 12), cap((X_(.02) + .0155, .6240, .0200), (1, 0, 0), .0070, .0050, 'screw', 10)]), FRAME, True))
    Z_ = np.array([[-.070, -.655], [.070, -.655], [.070, -.528], [-.070, -.528]]); pl = lambda y, s: Mesh(np.c_[Z_[:, 0], np.full(4, y), Z_[:, 1]], np.array([[0, 2, 1], [0, 3, 2]])[:, ::s], np.tile((0., float(s), 0.), (4, 1))); out.append(('trim', dye(join([pl(.794, 1), pl(.790, -1)]), 'anod'), FRAME, False))
    out.append(('trim', rod((-.114, .640, .02), (.114, .640, .02), .013, seg=10, name='rawalu'), FRAME, False)); out.append(('trim', dye(box(.18, .150, .40, .02, 1).xf(T4((0, .815, -.115), rx=.10)), 'interior'), FRAME, False)); out.append(('trim', dye(box(.17, .070, .34, .02, 1).xf(T4((0, .745, .330), rx=-.06)), 'interior'), FRAME, False)); out.append(('trim', dye(box(.17, .130, .20, .02, 1).xf(T4((0, .675, .110))), 'interior'), FRAME, False))
    out.append(('trim', join([rev((.070, .6480, .0900), (0, -.35, 1), [(0, 0), (.0225, 0), (.0225, 0), (.0235, .004), (.0235, .100), (.0235, .100), (.0215, .104), (.0215, .104), (0, .104)], 18, 'silver'), rev((.070, .6340, .1300), (0, -.35, 1), [(.0245, 0), (.0245, .006), (.0245, .006), (.0235, .006)], 18, 'goldano')]), FRAME, False))           # the reservoir one sees through the oval hole
    for s in (-1, 1): out.append(('trim', rod((s * .086, .700, .06), (s * .086, .702, .480), .011, .010, 8, 'anod'), FRAME, False))
    return out
def hoses():
    """What fills the opening behind the fork in the photo: dark box of the carburettors, water hoses with bright ends, cables, a small tank; clear of the turning fork."""
    out = [dye(box(.150, .150, .220, .018, 1).xf(T4((0, .690, -.262), rx=.06)), 'interior')]
    def hose(P, r, name='rubber', n=14, seg=9): return pipe(np.array(P, float), r, n, seg, name)
    W = [(.092, .655, -.352), (.098, .700, -.352), (.094, .745, -.326), (.080, .772, -.272), (.060, .776, -.200)]; out += [hose(W, .0165), rev(W[0], (.12, 1, 0), [(.0190, -.004), (.0190, .010), (.0190, .010), (.0165, .010)], 12, 'silver')]
    out += [hose([(.086, .640, -.300), (.106, .668, -.268), (.106, .690, -.205), (.090, .700, -.140)], .0140), hose([(.066, .765, -.338), (.079, .806, -.334), (.076, .834, -.310), (.058, .838, -.262)], .0100, 'silver', 12, 9), hose([(.050, .765, -.330), (.060, .800, -.326), (.058, .822, -.302), (.044, .826, -.262)], .0090, 'silver', 12, 8)]
    out += [hose([(.044, .800, -.350), (.084, .786, -.366), (.112, .726, -.362), (.116, .668, -.330), (.094, .628, -.276)], .0036, 'rubber', 16, 6), hose([(.040, .792, -.352), (.096, .762, -.358), (.126, .706, -.330), (.122, .660, -.276), (.098, .640, -.210)], .0032, 'rubber', 16, 6), hose([(.052, .806, -.346), (.090, .800, -.352), (.104, .752, -.340), (.100, .700, -.300)], .0030, 'braid', 14, 6)]
    out += [rev((.1080, .692, -.2350), (.10, 1, -.12), [(0, 0), (.0170, 0), (.0190, .003), (.0190, .044), (.0190, .044), (.0160, .049), (0, .049)], 14, 'anod'), rev((.1080 + .0050, .692 + .0490, -.2350 - .0058), (.10, 1, -.12), [(.0125, -.001), (.0125, .010), (.0125, .010), (0, .010)], 12, 'silver'), cap((.1020, .7420, -.3420), (.6, .3, -.75), .0085, .0070, 'silver', 10)]
    return [('trim', join(out), FRAME, True)]
def engine(): return ME.engine()
def radiator(): return ME.radiator()
def rearsets(): L = re(ME.rearsets(), (0,), anod='silver'); return L[:6] + L[7:]           # without the spring link of the 600: the upper chamber runs there
# ------------------------------------------------------------------ expansion chambers: header, cone, belly, cone, thin end pipe, silencer; x is written for the right side
UPPER = np.array([(.060, .300, -.060, .021), (.078, .290, .040, .023), (.092, .291, .110, .032), (.110, .298, .190, .047), (.129, .312, .270, .0555), (.150, .335, .345, .0545), (.170, .374, .420, .0420), (.186, .423, .495, .0265), (.195, .470, .565, .0165), (.200, .505, .622, .0155)])           # x, y, z, radius
LOWER = np.array([(.028, .235, -.080, .020), (.044, .222, .020, .024), (.056, .220, .100, .032), (.062, .222, .180, .0350), (.070, .231, .260, .0300), (.082, .253, .335, .0205), (.108, .284, .395, .0165), (.142, .318, .455, .0150), (.164, .352, .520, .0148), (.176, .386, .585, .0148)])           # thin where it leaves the belly, behind the red tip
CAN_U, CAN_L = (np.array([.200, .5150, .6340]), np.array([.2060, .6350, .8380])), (np.array([.1790, .3960, .6030]), np.array([.1880, .5180, .8130]))           # sleeve: middle of its front and rear end
def chamber(P, n=46, seg=20, welds=True):
    Q = np.asarray(P, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q[:, :3], axis=0), axis=1))]; C = CubicSpline(L, Q); s = np.linspace(0, L[-1], n); q = C(s); m = sweep(q[:, :3], ring(1., seg), caps=False, scale=np.repeat(np.interp(s, L, Q[:, 3])[:, None] * .0 + np.maximum(C(s)[:, 3:4], .0130), 2, 1)); uv = m.at['uv']; a = np.clip(uv[:, 0] / uv[:, 0].max(), 0, 1); m.at['uv'] = region('chamb', np.stack([a, np.clip(uv[:, 1] / max(uv[:, 1].max(), 1e-6), 0, 1)], 1)); return m
def silencer(a, b, r=.0268):
    d = b - a; L = np.linalg.norm(d); d = d / L; R = lambda prof, seg, name, o=a: rev(o, d, prof, seg, name); k = [(r, .012 + (L - .030) * t) for t in (.25, .5, .75)]
    return join([R([(.0160, -.018), (.0175, -.016), (r * .80, .000), (r, .004), (r, .004), (r + .0012, .004), (r + .0012, .013), (r + .0012, .013), (r, .013)], 22, 'rawalu'), R([(r, .013), *k, (r, L - .017)], 22, 'satin'), R([(r, L - .017), (r + .0012, L - .017), (r + .0012, L - .017), (r + .0012, L - .006), (r + .0012, L - .006), (r * .92, L), (r * .92, L), (.0130, L + .002)], 22, 'rawalu'), R([(.0118, L), (.0118, L + .026), (.0118, L + .026), (.0145, L + .029), (.0145, L + .033), (.0145, L + .033), (.0112, L + .034)], 16, 'silver'), R([(.0112, L + .034), (.0100, L + .020), (.0100, L - .02), (0, L - .02)], 14, 'hole'),
        *[cap(a + d * (L + .0002) + (math.cos(t) * np.array([1., 0, 0]) + math.sin(t) * np.cross(d, [1., 0, 0])) * r * .72, d, .0036, .0022, 'screw', 6) for t in np.arange(6) * math.pi / 3]])
def exhaust():
    out = []
    for P, (a, b) in ((UPPER, CAN_U), (LOWER, CAN_L)):
        q = np.r_[P, [[*(a - (b - a) / np.linalg.norm(b - a) * .012), .0150]]]; out += [('trim', chamber(q), FRAME, True), ('trim', silencer(a, b), FRAME, True)]
    c, d = [], []
    for a, b in (CAN_U, CAN_L): t = (b - a) / np.linalg.norm(b - a); p = a + (b - a) * .42; c.append(p); d.append(t); out.append(('trim', rev(p - t * .007, t, [(.0268, 0), (.0280, 0), (.0280, 0), (.0280, .014), (.0280, .014), (.0268, .014)], 22, 'anod'), FRAME, True))
    v = c[1] - c[0]; l = np.linalg.norm(v); v /= l; t = (d[0] + d[1]) / 2; x = np.cross(v, t); x /= np.linalg.norm(x); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, v, np.cross(x, v), (c[0] + c[1]) / 2; out.append(('trim', dye(box(.0045, l - .0540, .0130, .0012, 1).xf(M), 'rawalu'), FRAME, True))          # plate that holds the two silencers together
    for x in (-.075, -.025, .025, .075): out.append(('trim', dye(sweep(smooth_path([(x, .560, -.262), (x, .510, -.292), (x * 1.1, .420, -.284), (x * 1.2, .315, -.240), (x * 1.1, .270, -.150), (x * 1.05, .265, -.060)], 16), ring(.0200, 10), caps=False), 'steel'), FRAME, False))
    return out
END = lambda c: c[1] + (c[1] - c[0]) / np.linalg.norm(c[1] - c[0]) * .034
# ------------------------------------------------------------------ rear end: polished arm with a high arched brace over a pressed sheet
BEAM = np.array([(.443, .232, .034), (.442, .330, .040), (.420, .440, .043), (.372, .570, .037), (.318, .690, .036), (.500, .222, .022), (.528, .300, .024), (.5290, .400, .026), (.5020, .505, .027), (.4350, .592, .027), (.345, .672, .026)])
@njit
def _arm(x, y, z, T):
    X = abs(x); d, c = chain2(y, z, T, 0, 5, .020); e, c2 = chain2(y, z, T, 5, 11, .016); xc = .128; h = .0140; g = smin(d, e, .012); w = abs(X - xc) - h; a = smax(g, w, .0015); a = smax(a, (g + w + .0060) * .7071, .0015)
    i = min(y - (.443 - .45 * max(z - .33, 0.)), min(z - .228, min(.655 - z, min(.545 - .9 * max(z - .44, 0.), .512 + .30 * (z - .228)) - y))); p = smax(-i, abs(X - .1310) - .0040, .001); a = smin(a, p, .006)                                   # the sheet between beam and brace
    b = rbox(x, y - .438, z - .188, .096, .036, .082, .006); b = smin(b, smax(math.sqrt((y - .440) ** 2 + (z - .140) ** 2) - .0370, X - .1040, .003), .008); b = smin(b, rbox(x, y - .396, z - .305, .112, .025, .030, .006), .010); a = smin(a, b, .008); return smax(a, -rbox(x, y - .44, z - .215, .046, .2, .048, .010), .002)
def outside(m, gap=.003):
    """Drops the faces that lie inside a chamber (the chain passes there on the left)."""
    Q = [CubicSpline(np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :3], axis=0), axis=1))], P) for P in (UPPER, LOWER)]; q = np.concatenate([c(np.linspace(0, c.x[-1], 160)) for c in Q]); C = m.v[m.f].mean(1); C[:, 0] = np.abs(C[:, 0]); d = np.concatenate([(np.linalg.norm(k[:, None] - q[None, :, :3], axis=2) - q[None, :, 3]).min(1) for k in np.array_split(C, max(len(C) // 2000, 1))]); return m.pick(d > gap)
def rear():
    L = ME.rear(); arm = field(_arm, (-.150, .270, .085), (.150, .575, .735), .0032, 4.5e-4, 'silver', BEAM, .06); arm = brushed(arm); pl = join([slab(facet([(.750, .325, .008), (.706, .351, .010), (.642, .348, .010), (.633, .300, .010), (.664, .272, .012), (.746, .299, .008)], 3), .1448, .0040, .0012, (), 'rawalu', step=.06), slab(facet([(.727, .333, .004), (.654, .333, .004), (.654, .297, .004), (.727, .297, .004)], 2), .1480, .0036, .0012, (), 'silver', step=.06), cap((.1444, .3390, .6950), (1, 0, 0), .0042, .0034, 'screw', 8), cap((.1444, .2900, .6650), (1, 0, 0), .0042, .0034, 'screw', 8), rod((.1430, .3150, .7270), (.1430, .3100, .7560), .0040, seg=8, name='screw')]); return [('trim', arm, ARM, False), ('trim', pl, ARM, True), *[('trim', tag('tag1', (k * .1424, .5200, .4360), (k, 0, 0), .058, .0145, up=(0, 1, .257)), ARM, False) for k in (1., -1.)]] + [(g, outside(m) if i == 8 else m, b, two) for i, (g, m, b, two) in enumerate(re(L, (4,), anod='silver')) if i not in (0, 1)]
# ------------------------------------------------------------------ dash, filler, rain light
LAMP, LN = np.array([0, .8800, .9980]), np.array([0, .06, .998])
def fittings():
    bx, scr = CP.dash(); m = box(.050, .022, .006, .003, 2); m.at['uv'] = region('gear', np.stack([m.v[:, 0] / .050 + .5, (m.v[:, 1] / .022 + .5) * 4 / 6], 1)); M = frame(LAMP, z=LN, y=(0, 1, 0)); y = np.linspace(.85, 1.02, 3401); z = -.030; i = np.nonzero(np.diff(np.sign(TANK.pts(np.stack([0 * y, y, 0 * y + z], 1), TAB))))[0][-1]; o = np.array([0, y[i] - .001, z])
    fl = join([dye(lathe([(.0330, 0), (.0330, .0040), (.0330, .0040), (.0315, .0052), (.0250, .0052), (.0250, .0052), (.0240, .0030), (.0240, .0030), (0, .0030)], 32, axis='y').xf(T4(o)), 'anod')])
    n = CP.EYE - CP.DASH; n /= np.linalg.norm(n); Q = frame(CP.DASH, z=n, y=(0, 1, 0)); cover = dye(box(.150, .084, .034, .012, 2).xf(Q @ T4((0, .002, -.0400))), 'red'); label = tag('tag2', (Q @ np.array([0, .004, -.0574, 1.]))[:3], -n, .112, .0280)          # red cloth over the back of the instrument, as in the photo
    return [('trim', join([dye(box(.058, .028, .040, .004, 2).xf(M @ T4((0, 0, -.0225))), 'black'), dye(box(.030, .030, .060, .004, 1).xf(T4((0, .902, .960), rx=.30)), 'black'), bx, fl, cover, label]), FRAME, False), ('trim', CP.glued(m, 5).xf(M), FRAME, False), ('screen', scr, FRAME, False)]

def disc_front():
    """Carbon disc: a plain thick ring with bevelled edges (it glows) on a closed dark carrier with small bolts."""
    a, b, t = .0980, .1640, .0036; M = T4((.0725, RF, ZF)); m = arcs([(a, -t), (b - .0012, -t), (b - .0012, -t), (b, -t + .0012), (b, t - .0012), (b - .0012, t), (b - .0012, t), (a, t), (a, t), (a, -t)], 6, 11, 'steel', lambda r: (r - a) / (b - a)); q = ring(.1015, 48); k = np.arange(10) * math.pi / 5
    w = [facet([(r * math.cos(j + g), r * math.sin(j + g), .006) for r, g in ((.083, .20), (.086, 0), (.083, -.20), (.062, -.15), (.062, .15))]) for j in np.arange(5) * math.tau / 5 + .3]
    out = [slab(q, .0052, .0104, .0014, w + [ring(.022, 12)], 'graphite', step=.05)] + [cap((.0052, .0935 * math.sin(j), .0935 * math.cos(j)), (1, 0, 0), .0052, .0030, 'screw', 8) for j in k] + [cap((.0052, .046 * math.sin(j), .046 * math.cos(j)), (1, 0, 0), .0050, .0040, 'screw', 8) for j in np.arange(5) * math.tau / 5]
    out.append(rev((-.030, 0, 0), (1, 0, 0), [(.046, 0), (.046, .024), (.050, .027)], 20, 'gloss')); return m.xf(M), join(out).xf(M)
