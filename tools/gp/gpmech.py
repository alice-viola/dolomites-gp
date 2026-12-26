"""Everything on the 500 that is not bodywork. What fits is taken over from the 600 (tools/bike/mech.py) in other colours; own are the beam, wheels, swingarm and the four expansion chambers."""
import mech as ME, fittings as CP
from mech import *
from gpbody import *
trim.SW.update(silver=('#c9ccd1', .30, 1), tin=('#b07f35', .24, 1), graphite=('#1c1d20', .50, .30)); trim.SW['tape'] = ('#0a0a0c', .30, 0); trim.NAMES[:] = list(trim.SW); assert len(trim.NAMES) <= 48
trim.REG['chamb'] = (0, 512, 512, 256)                                                 # raw welded sheet of the expansion chambers, drawn by js/car/gp.js: u along the pipe, v round it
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
    """Flat outer faces of polished sheet get the brushed picture of the sheet."""
    k = np.abs(m.n[:, 0]) > .93; m.at['uv'] = m.at['uv'].copy(); m.at['uv'][k] = region('brush', np.stack([np.mod((m.v[k, 2] * .86 - m.v[k, 1] * .5) * 1.4, 1) * .5 + .25 + 0 * m.v[k, 1], np.clip((m.v[k, 1] - .30) / .55, 0, 1)], 1)); return m
def frame_():
    X_ = lambda z: float(FX(np.array(z))); seat = lambda y, z, r, r1: rev((X_(z) + .0160, y, z), (1, 0, 0), [(r, -.003), (r, .0012), (r, .0012), (r - .0010, .0022), (r - .0010, .0022), (r1, .0022), (r1, .0022), (r1, -.004)], 16, 'rawalu'); sp = lambda *a: recol(ME.spar(*a), satin='rawalu'); out = [('trim', join([sp(0, 9, 22), seat(.440, .1440, .0275, .0205), seat(.560, .108, .0165, .0125)]), FRAME, True)]
    out.append(('trim', rev(stem(.690), AX, [(0, 0), (.034, 0), (.034, 0), (.0365, .004), (.0365, .020), (.0330, .024), (.0330, .144), (.0365, .148), (.0365, .162), (.034, .166), (.034, .166), (0, .166)], 22, 'rawalu'), FRAME, False))
    out.append(('trim', join([nut((X_(.14) + .0125, *PIV[1:]), (1, 0, 0), .0178, .0095, 'silver', 'hole'), cap((X_(.108) + .0125, .560, .108), (1, 0, 0), .0125, .0070, 'darkmetal', 12), cap((X_(.02) + .0155, .6240, .0200), (1, 0, 0), .0070, .0050, 'screw', 10)]), FRAME, True))
    Z_ = np.array([[-.070, -.655], [.070, -.655], [.070, -.528], [-.070, -.528]]); pl = lambda y, s: Mesh(np.c_[Z_[:, 0], np.full(4, y), Z_[:, 1]], np.array([[0, 2, 1], [0, 3, 2]])[:, ::s], np.tile((0., float(s), 0.), (4, 1))); out.append(('trim', dye(join([pl(.794, 1), pl(.790, -1)]), 'anod'), FRAME, False))
    out.append(('trim', rod((-.114, .640, .02), (.114, .640, .02), .013, seg=10, name='rawalu'), FRAME, False)); out.append(('trim', dye(box(.18, .150, .40, .02, 1).xf(T4((0, .815, -.115), rx=.10)), 'interior'), FRAME, False)); out.append(('trim', dye(box(.17, .070, .34, .02, 1).xf(T4((0, .745, .330), rx=-.06)), 'interior'), FRAME, False)); out.append(('trim', dye(box(.17, .130, .20, .02, 1).xf(T4((0, .675, .110))), 'interior'), FRAME, False))
    out.append(('trim', join([rev((.070, .6480, .0900), (0, -.35, 1), [(0, 0), (.0225, 0), (.0225, 0), (.0235, .004), (.0235, .100), (.0235, .100), (.0215, .104), (.0215, .104), (0, .104)], 18, 'silver'), rev((.070, .6340, .1300), (0, -.35, 1), [(.0245, 0), (.0245, .006), (.0245, .006), (.0235, .006)], 18, 'goldano')]), FRAME, False))           # the reservoir one sees through the oval hole
    for s in (-1, 1): out.append(('trim', rod((s * .086, .700, .06), (s * .070, .760, .800), .011, .010, 8, 'anod'), FRAME, False))
    return out
def engine(): return ME.engine()
def radiator(): return ME.radiator()
def rearsets(): return re(ME.rearsets(), (0,), anod='silver')
# ------------------------------------------------------------------ expansion chambers: header, cone, belly, cone, thin end pipe, silencer; x is written for the right side
UPPER = np.array([(.060, .300, -.060, .021), (.078, .290, .040, .023), (.092, .291, .110, .032), (.110, .298, .190, .047), (.129, .312, .270, .0555), (.150, .335, .345, .0545), (.170, .374, .420, .0420), (.186, .423, .495, .0265), (.195, .470, .565, .0165), (.200, .505, .622, .0155)])           # x, y, z, radius
LOWER = np.array([(.030, .235, -.080, .020), (.052, .222, .020, .024), (.072, .218, .100, .034), (.092, .222, .180, .0385), (.110, .236, .260, .0360), (.130, .262, .340, .0280), (.147, .298, .420, .0185), (.163, .343, .505, .0150), (.176, .386, .585, .0148)])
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
    for a, b, q in ((CAN_U[0], CAN_U[1], (.150, .600, .700)),): t = a + (b - a) * .42; out.append(('trim', join([rod(t - (.022, 0, 0), q, .0060, seg=8, name='silver')]), FRAME, True))
    for x in (-.075, -.025, .025, .075): out.append(('trim', dye(sweep(smooth_path([(x, .560, -.262), (x, .510, -.292), (x * 1.1, .420, -.284), (x * 1.2, .315, -.240), (x * 1.1, .270, -.150), (x * 1.05, .265, -.060)], 16), ring(.0200, 10), caps=False), 'steel'), FRAME, False))
    return out
END = lambda c: c[1] + (c[1] - c[0]) / np.linalg.norm(c[1] - c[0]) * .034
# ------------------------------------------------------------------ rear end: polished arm with a high arched brace over a pressed sheet
BEAM = np.array([(.443, .232, .034), (.442, .330, .040), (.420, .440, .043), (.372, .570, .037), (.318, .690, .036), (.500, .222, .022), (.528, .300, .024), (.5290, .400, .026), (.5020, .505, .027), (.4350, .592, .027), (.345, .672, .026)])
@njit
def _arm(x, y, z, T):
    X = abs(x); d, c = chain2(y, z, T, 0, 5, .020); e, c2 = chain2(y, z, T, 5, 11, .016); xc = .128; h = .0140; g = smin(d, e, .012); w = abs(X - xc) - h; a = smax(g, w, .0015); a = smax(a, (g + w + .0060) * .7071, .0015)
    i = min(y - (.443 - .45 * max(z - .33, 0.)), min(z - .228, min(.700 - z, .528 - .9 * max(z - .44, 0.) - y))); p = smax(-i, abs(X - .1310) - .0040, .001); a = smin(a, p, .006)                                   # the sheet between beam and brace
    b = rbox(x, y - .438, z - .188, .096, .036, .082, .006); b = smin(b, smax(math.sqrt((y - .440) ** 2 + (z - .140) ** 2) - .0370, X - .1040, .003), .008); b = smin(b, rbox(x, y - .396, z - .305, .112, .025, .030, .006), .010); a = smin(a, b, .008); return smax(a, -rbox(x, y - .44, z - .215, .046, .2, .048, .010), .002)
def rear():
    L = ME.rear(); arm = field(_arm, (-.150, .270, .085), (.150, .575, .735), .0036, 7e-4, 'silver', BEAM, .10); arm = brushed(arm); return [('trim', arm, ARM, False)] + [q for i, q in enumerate(re(L, (4,), anod='silver')) if i not in (0, 1)]
# ------------------------------------------------------------------ dash, filler, rain light
LAMP, LN = np.array([0, .8800, .9980]), np.array([0, .06, .998])
def fittings():
    bx, scr = CP.dash(); m = box(.050, .022, .006, .003, 2); m.at['uv'] = region('gear', np.stack([m.v[:, 0] / .050 + .5, (m.v[:, 1] / .022 + .5) * 4 / 6], 1)); M = frame(LAMP, z=LN, y=(0, 1, 0)); y = np.linspace(.85, 1.02, 3401); z = -.030; i = np.nonzero(np.diff(np.sign(TANK.pts(np.stack([0 * y, y, 0 * y + z], 1), TAB))))[0][-1]; o = np.array([0, y[i] - .001, z])
    fl = join([dye(lathe([(.0330, 0), (.0330, .0040), (.0330, .0040), (.0315, .0052), (.0250, .0052), (.0250, .0052), (.0240, .0030), (.0240, .0030), (0, .0030)], 32, axis='y').xf(T4(o)), 'anod')])
    return [('trim', join([dye(box(.058, .028, .040, .004, 2).xf(M @ T4((0, 0, -.0225))), 'black'), dye(box(.030, .030, .060, .004, 1).xf(T4((0, .902, .960), rx=.30)), 'black'), bx, fl]), FRAME, False), ('trim', CP.glued(m, 5).xf(M), FRAME, False), ('screen', scr, FRAME, False)]
