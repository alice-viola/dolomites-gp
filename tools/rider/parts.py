"""Everything that is not leather: helmet, hump, gloves, boots, shells of plastic, knee sliders. Right side in the rest pose; build.py adds the mirror images."""
from panels import *; from core import _loft; import shape
f_ = lambda P: P.astype(f32)
def solid(f, lo, hi, h, err, maxlen=.05, labs=(), base='hardwhite', it=3, soft=.0010):
    """field -> labelled mesh. labs: (label, field positive inside) cut into the surface"""
    V, F = mesh(f, lo, hi, h, it); m = geo.Mesh(V, F, normals(V, F)); m.at['w'] = m.v; m.fa['lab'] = np.full(len(F), ID[base])
    for name, fn in labs: m, i = geo.cut(m, lambda P: np.asarray(fn(f_(P)), float), 2.5e-4); m.fa['lab'][i] = ID[name]
    m = tidy(m); m.at['w'] = m.v; return facing(reduce_(m, err, maxlen), f, soft)
def facing(r, f, soft=.0010): # normals of the field: smooth reflections
    n = grad(f, r.v, soft); l = np.linalg.norm(n, axis=1); k = (l > .3) & ((n * r.n).sum(1) > .5 * l); r.n[k] = n[k] / l[k, None]; r.field = f; return r
def around(k, c, r): p = glob(c, k); return p - r, p + r
def flat(P, k, axis, up=(0, 1, 0)):
    """coordinates on a plate that looks along `axis` in the frame of bone k: across, along, height"""
    z = unit(axis); x = unit(np.cross(up, z)); y = np.cross(z, x); Q = loc(P, k); return Q @ x.astype(f32), Q @ y.astype(f32), Q @ z.astype(f32)
SMOOTH = Grid(lambda P: suit(P), LO, HI, .006)      # the smooth body as a table: plates follow it
def plate(k, axis, a, b, r, t, off=(0, 0), k_=.004, crown=0., up=(0, 1, 0)):
    """shell of thickness t on the suit with a rounded rectangle as outline"""
    def f(P): x, y, z = flat(P, k, axis, up); o = -rbox2(x - off[0], y - off[1], a, b, r); d = SMOOTH(P) - t - crown * np.maximum(0, 1 - ((x - off[0]) / a) ** 2) * np.maximum(0, 1 - ((y - off[1]) / b) ** 2); return smax(smax(d, o, k_), -.0 - z, .002)
    return lambda P: f(P).astype(f32)

# ---------------------------------------------------------------- hump of the back, rigid on the chest bone
HB = PchipInterpolator([.24, .285, .33, .38, .43, .475, .515, .545, .575, .62], [-.03, -.004, .028, .060, .080, .087, .083, .068, .030, -.06]); HW = PchipInterpolator([.24, .285, .33, .38, .43, .48, .53, .575, .62], [.018, .034, .055, .072, .083, .087, .081, .064, .05])
def _back(U, x): T = shape._t(np.clip(U[:, 0], TR[0, 0], TR[-1, 0])); return T[:, 2] * (1 - np.clip(np.abs(x) / T[:, 0], 0, .98) ** T[:, 3]) ** (1 / T[:, 3])
from shape import TR
def hump_(P, grow=0.):
    U = onspine(P); s, b = U.T; x = np.abs(P[:, 0]); c = np.clip(s, .25, .615); H, w = HB(c) + .012 + grow, HW(c) + grow; q = b - (_back(U, 0 * x) - .012); n = 2.7; rho = ((x / w) ** n + (np.abs(q) / np.maximum(H, .004)) ** n) ** (1 / n); r = np.hypot(x, q); d = np.where(rho > .05, r * (1 - 1 / np.maximum(rho, .05)), -.02)
    groove = np.abs(x - w * .74 - .010) - .0010; d = d + .0022 * np.exp(-(groove / .0030) ** 2) * ss(.33, .37, s) * ss(.56, .53, s); return smax(smax(np.maximum(d, -q).astype(f32), (.285 - s).astype(f32), .01), (s - .584).astype(f32), .006)
ONE = np.array([(-.012, .070), (.012, .070), (.012, -.070), (-.014, -.070), (-.014, .034), (-.030, .022), (-.030, .044)]); SEVEN = np.array([(-.040, .070), (.040, .070), (.040, .047), (.004, -.070), (-.026, -.070), (.008, .044), (-.040, .044)])
def digits(x, y, s=1., slant=.10, gap=.0): # "17", centre at 0,0, height .14 * s, positive inside
    x, y = x / s - slant * y / s, y / s; return np.maximum(poly(x + .045 - gap, y, ONE), poly(x - .026 + gap, y, SEVEN)) * s
def hump():
    def C(P): U = onspine(P); return P[:, 0], U[:, 0], U[:, 1] - _back(U, 0 * P[:, 0])
    top = lambda P: (lambda x, s, h: mn(HW(s) * .74 - np.abs(x), s - .30, h - .004))(*C(P)); num = lambda g: lambda P: (lambda x, s, h: mn(digits(x, s - .418, .78) + g, h - .01))(*C(P)); tail = lambda P: (lambda x, s, h: mn(.338 - s, h + .02))(*C(P)); rim = lambda P: (lambda x, s, h: mn(.0075 - h, h + .1))(*C(P)); end = lambda P: (lambda x, s, h: mn(s - .5605, h - .004))(*C(P)); band = lambda P: (lambda x, s, h: mn(HW(s) * .74 + .008 - np.abs(x), s - .29, h - .004))(*C(P))
    return solid(hump_, (-.11, 1.00, -.34), (.11, 1.42, .16), .0026, 2.4e-4, .05, [('hardyellow', band), ('hardwhite', top), ('hump17', num(0.)), ('hardyellow', tail), ('hardblack', end), ('hardblack', rim)], 'hardblue')

# ---------------------------------------------------------------- shells and sliders
def shells():
    o = []; put = lambda m, b: o.append((m, b))
    A1 = (.80, .06, -.60); f1 = plate('ua', A1, .040, .052, .026, .0052, (.0, .004), .0045, .003); x1 = lambda P: flat(P, 'ua', A1); put(solid(f1, *around('ua', (.04, .01, -.03), .10), .0026, 1.8e-4, .04, [('hardblue', lambda P: (lambda x, y, z: mn(.0060 - np.abs(np.abs(y - .004) - .020), .026 - np.abs(x)))(*x1(P)))]), 'us')
    A2 = (.10, 0, -1.); f2 = plate('el', A2, .029, .043, .024, .0060, (0, 0), .005, .003); g2 = plate('el', A2, .019, .029, .013, .0135, (0, .002), .006); put(solid(f2, *around('el', (0, 0, -.04), .085), .0026, 1.8e-4, .04), 'el'); put(solid(g2, *around('el', (0, 0, -.05), .07), .0024, 1.8e-4, .04, [('worn', lambda P: SMOOTH(P) - .0125 + .0012 * noise(P, (140., 140., 140.), 3))], 'hardyellow'), 'el')
    A3 = (.02, 0, 1.); f3 = plate('kn', A3, .040, .056, .026, .0052, (-.004, .002), .0045, .003); x3 = lambda P: flat(P, 'kn', A3); put(solid(f3, *around('kn', (0, 0, .05), .10), .0028, 1.8e-4, .04, [('hardblue', lambda P: (lambda x, y, z: mn(.0065 - np.abs(np.abs(y - .002) - .022), .026 - np.abs(x + .004)))(*x3(P)))]), 'kn')
    A4 = (.86, .06, .50); f4a = plate('kn', A4, .036, .046, .024, .0060, (.004, .010), .003); f4 = plate('kn', A4, .032, .042, .024, .0265, (.004, .010), .012); x4 = lambda P: flat(P, 'kn', A4); put(solid(f4a, *around('kn', (.05, .01, .03), .10), .0028, 2.2e-4, .05, base='rubber'), 'kn')
    put(solid(lambda P: smax(f4(P), (.0016 * np.exp(-((np.abs(np.abs(x4(P)[1] - .010) - .014)) / .0022) ** 2) + f4(P)).astype(f32), .001), *around('kn', (.06, .01, .03), .10), .0026, 2.0e-4, .05, [('worn', lambda P: (lambda x, y, z: SMOOTH(P) - .0235 + .35 * (y - .030) + .0016 * noise(P, (110., 110., 110.), 5))(*x4(P)))], 'hardyellow'), 'kn'); return o

# ---------------------------------------------------------------- glove on the grip: x outwards along the bar, y up, z to the wrist
FX, FR_ = (-.0345, -.0115, .0112, .0325), (.0121, .0126, .0121, .0109)
def _knob(i): s = (1., 1.03, 1., .93)[i]; x = FX[i]; return [A(x * .96, .0335 * s, .0205), A(x, .0170, -.0262 * s), A(x * 1.01, -.0165, -.0232 * s), A(x * 1.01, -.0275, .0010)]
def hand_(P):
    Q = loc(P, 'ha'); d = None
    for i in range(4):
        k = _knob(i); r = FR_[i]; c = union(.005, cap(Q, k[0], k[1], r * 1.10, r * 1.02), cap(Q, k[1], k[2], r * 1.02, r * .96), cap(Q, k[2], k[3], r * .96, r * .88)); d = c if d is None else smin(d, c, .0035)
    palm = smin(ell(Q, A(.0, .0275, .038), A(.0445, .0165, .034)), ell(Q, A(.012, .017, .060), A(.036, .021, .034)), .018); th = union(.007, cap(Q, A(-.012, .006, .058), A(-.041, -.003, .034), .019, .0150), cap(Q, A(-.041, -.003, .034), A(-.0475, -.0235, .010), .0145, .0128), cap(Q, A(-.0475, -.0235, .010), A(-.036, -.0300, -.012), .0128, .0112)); d = smin(d, palm, .012); d = smin(d, th, .011); wr = cap(Q, A(.018, .013, .064), A(.022, .009, .100), .0285, .0300); d = smin(d, wr, .020); return smax(d, .0172 - np.hypot(Q[:, 1], Q[:, 2]).astype(f32), .002)
_cuff = tube('fa', [(0, 0, 0, .0505, .0520, .0500, .0510, 2.2), (.35, 0, 0, .0475, .0490, .0465, .0475, 2.2), (.75, 0, 0, .0405, .0415, .0385, .0395, 2.1), (1, 0, 0, .0360, .0365, .0340, .0345, 2)], .125)
def cuff_(P): Q = loc(P, 'fa') - A(0, .138, 0).astype(f32); M = FR[bn('fa')]; q = (P - (M[:3, 1] * .138).astype(f32)).astype(f32); d = _cuff(q); y = Q[:, 1]; d = d - .0016 * np.exp(-((y - .012) / .006) ** 2) - .0022 * np.exp(-((y - .083) / .011) ** 4); return smax(d.astype(f32), -(np.sqrt(Q[:, 0] ** 2 + Q[:, 2] ** 2) - .0445 + .10 * y).astype(f32) if False else np.full(len(P), -1, f32), .002)
def glove():
    H = lambda P: loc(P, 'ha'); o = []; g = lambda P: smin(hand_(P), cuff_(P), .008); lo = np.minimum(glob((0, 0, 0), 'ha'), glob((0, .13, 0), 'fa')) - .085; hi = np.maximum(glob((0, 0, 0), 'ha'), glob((0, .13, 0), 'fa')) + .085
    palm = lambda P: (lambda q: mn(-q[:, 1] - .10 * q[:, 2] + .004, .078 - q[:, 2]))(H(P)); ya = lambda P: loc(P, 'fa')[:, 1]; strap = lambda P: mn(.0105 - np.abs(ya(P) - .221), .2); edge = lambda P: .1455 - ya(P); back = lambda P: (lambda q: mn(.019 - np.abs(q[:, 0] - .006 - .12 * (q[:, 2] - .04)), q[:, 2] - .036, .080 - q[:, 2], q[:, 1] - .018))(H(P)); cf = lambda P: mn(ya(P) - .150, .207 - ya(P), .62 * loc(P, 'fa')[:, 0] - .78 * loc(P, 'fa')[:, 2] - .012)
    o.append((solid(g, lo, hi, .0022, 2.6e-4, .035, [('white', cf), ('white', back), ('suede', palm), ('rubber', strap), ('yellow', edge)], 'black'), 'glove'))
    def kn_(P): # hard shell over the knuckles with one bump for each finger, ribs on the first joints
        Q = H(P); d = None
        for i in range(4): a = _knob(i)[0]; c = ell(Q, a + A(0, .0035, .001), A(.0128, .0145, .0190) * FR_[i] / .0121); d = c if d is None else smin(d, c, .006)
        return smax(d, .034 - Q[:, 1], .003)
    def fp_(P):
        Q = H(P); d = None
        for i in range(4): a, b = _knob(i)[:2]; c = smax(cap(Q, a * .62 + b * .38, a * .22 + b * .78, FR_[i] * 1.18, FR_[i] * 1.12), (np.abs(Q[:, 0] - a[0]) - .0078).astype(f32), .003); d = c if d is None else np.minimum(d, c)
        return d
    lo2, hi2 = around('ha', (0, .02, 0), .075); o.append((solid(kn_, lo2, hi2, .0017, 1.4e-4, .03, [('hardyellow', lambda P: .0022 - np.abs(H(P)[:, 2] - .0215))], 'hardwhite'), 'ha')); o.append((solid(fp_, lo2, hi2, .0017, 1.6e-4, .03, base='hardblack'), 'ha')); return o

# ---------------------------------------------------------------- boot: foot frame with the ankle at the origin, sole at y = -.095, ball of the foot at z = -.125
def _foot():
    M = FR[bn('fo')]; K = np.array([(0, 0, -.060, .017, .017, .024, .030, 2.3), (.05, 0, -.060, .029, .029, .033, .062, 2.3), (.13, 0, -.060, .0345, .035, .035, .082, 2.35), (.28, .001, -.060, .035, .036, .035, .080, 2.35), (.43, .002, -.060, .036, .038, .035, .061, 2.4), (.58, .003, -.060, .041, .043, .035, .042, 2.45), (.72, .003, -.060, .0455, .048, .035, .030, 2.5), (.86, .000, -.060, .044, .045, .034, .022, 2.5), (.95, -.003, -.060, .035, .033, .031, .016, 2.4), (1, -.005, -.060, .018, .016, .024, .008, 2.2)], float); T = PchipInterpolator(K[:, 0], K[:, 1:])(np.linspace(0, 1, 129)); a = glob((0, 0, .070), 'fo'); return lambda P: _loft(P, a, M[:3, 0], -M[:3, 2], M[:3, 1], .267, T)
_foot = _foot(); _shaft = tube('sh', [(0, 0, -.004, .0575, .0585, .0640, .0590, 2.2), (.10, 0, -.004, .0570, .0580, .0635, .0585, 2.2), (.35, 0, -.003, .0525, .0535, .0580, .0555, 2.2), (.65, 0, 0, .0465, .0475, .0510, .0515, 2.15), (.90, 0, .002, .0440, .0445, .0480, .0530, 2.1), (1, 0, .002, .0430, .0435, .0470, .0540, 2.1)], .19)
def shaft_(P): M = FR[bn('sh')]; return _shaft((P - (M[:3, 1] * .245).astype(f32)).astype(f32))
def boot_(P): Q = loc(P, 'fo'); d = smin(_foot(P), shaft_(P), .030); d = smin(d, ell(Q, A(.0, -.004, .004), A(.0455, .036, .040)), .020); y = loc(P, 'sh')[:, 1]; d = d - .0022 * np.exp(-((y - .256) / .007) ** 4) + .0010 * np.exp(-((y - .272) / .0035) ** 2); d = smax(d.astype(f32), -.0935 - Q[:, 1], .005); return smin(d, box(Q, (.0, -.0905, .040), (.028, .0100, .024), .006), .004)
def boot():
    G = lambda P: loc(P, 'fo'); K = lambda P: loc(P, 'sh'); lo = np.minimum(glob((0, .23, 0), 'sh'), glob((0, -.1, -.2), 'fo')) - .08; hi = np.maximum(glob((0, .23, 0), 'sh'), glob((0, 0, .07), 'fo')) + .08; o = []
    sole = lambda P: -.0800 - G(P)[:, 1] + .03 * np.maximum(0, -.13 - G(P)[:, 2]); flex = lambda P: (lambda q, k: mn(.030 - np.abs(k[:, 1] - .388), k[:, 2] - .012))(G(P), K(P)); heel = lambda P: (lambda k: mn(-.020 - k[:, 2], k[:, 1] - .30, .385 - k[:, 1]))(K(P)); wing = lambda P: (lambda q: mn(.013 + .10 * (-q[:, 2] - .02) - np.abs(q[:, 1] + .052 + .10 * q[:, 2]), -q[:, 2] - .010, q[:, 2] + .150, np.abs(q[:, 0]) - .012))(G(P)); shin = lambda P: (lambda k: mn(rbox2(k[:, 0] - .004, k[:, 1] - .312, .036, .050, .014), k[:, 2] - .010, G(P)[:, 1] - .030))(K(P))
    o.append((solid(boot_, lo, hi, .0027, 3.0e-4, .045, [('yellow', lambda P: wing(P) + .0055), ('white', wing), ('ribs', flex), ('ribs', heel), ('rubber', sole)], 'black'), 'boot'))
    T = Grid(boot_, lo, hi, .005); on = lambda out, t, k: lambda P: smax(T(P) - f32(t), -np.asarray(out(P), f32), k); s2 = solid(on(shin, .0052, .004), lo, hi, .0027, 2.0e-4, .045, [('hardyellow', lambda P: (lambda k: mn(.0045 - np.abs(k[:, 1] - .285 - .5 * np.abs(k[:, 0] - .004)), k[:, 2]))(K(P)))], 'hardwhite'); o.append((s2, 'sh'))
    hc = lambda P: (lambda q: mn(q[:, 2] - .022 - .25 * (q[:, 1] + .06), -.020 - q[:, 1], q[:, 1] + .084))(G(P)); o.append((solid(on(hc, .0048, .004), lo, hi, .0027, 2.0e-4, .04, base='hardblue'), 'fo')); ts = lambda P: (lambda q: mn(q[:, 0] - .016, rbox2(q[:, 2] + .147, q[:, 1] + .067, .036, .0125, .010)))(G(P)); o.append((solid(on(ts, .0052, .004), lo, hi, .0025, 2.0e-4, .04, base='metal'), 'fo'))
    an = lambda P: (lambda q: mn((1 - np.hypot(q[:, 2] - .002, q[:, 1] - .004) / .029) * .029, q[:, 0] - .01))(G(P)); o.append((solid(on(an, .0062, .005), lo, hi, .0025, 2.0e-4, .04, [('hardyellow', lambda P: .0085 - np.hypot(G(P)[:, 2] - .002, G(P)[:, 1] - .004))], 'hardwhite'), 'fo')); return o

# ---------------------------------------------------------------- helmet, frame of the head bone, centre HC
HC = A(0, .060, -.015); HD = lambda P: loc(P, 'head') - HC.astype(f32)
def shell_(q):
    x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]; p = np.stack([x, y, z], 1).astype(f32); d = smin(ell(p, A(0, .006, .010), A(.1235, .1285, .1440)), ell(p, A(0, -.050, -.052), A(.0950, .0700, .1080)), .075); d = smax(d, -.1150 - y + .16 * z, .030); return d
def visor_(q): # positive inside the outline of the visor
    a = np.arctan2(np.abs(q[:, 0]), -(q[:, 2] - .010)); h = .0480 - .0130 * ss(.55, 1.75, a); yc = -.0010 + .012 * ss(.4, 1.8, a); u, v = np.abs(q[:, 1] - yc) - h + .024, (a - 1.72) * .118 + .024; return -(np.hypot(np.maximum(u, 0), np.maximum(v, 0)) + np.minimum(np.maximum(u, v), 0) - .024)
def spoil_(q): # tail on the back of the shell with a sharp trailing edge
    x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]; p = np.stack([x, y, z], 1).astype(f32); d = ell(p, A(0, .020, .050), A(.0980, .1210, .1450)); d = smax(d, (.050 + .10 * (z - .10) - y).astype(f32), .004); d = smax(d, (x - .088 + .10 * z).astype(f32), .012); ch = np.exp(-((x - .038) / .010) ** 2) * ss(.02, .08, z) * .0050; return (d + ch).astype(f32)
def helm_(P):
    q = HD(P); x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]; d = smin(shell_(q), spoil_(q), .010); v = visor_(q); d = d + .0020 * np.exp(-(v / .0022) ** 2) - .0012 * ss(0, .004, v); a = np.arctan2(x, -(z - .010))
    vent = lambda cx, cy, w, h, tilt=0.: rbox2(x - cx, y - cy - tilt * (x - cx), w, h, h * .8); cut_ = np.maximum.reduce([mn(vent(.034, -.0830, .0185, .0065, .35), -z), mn(vent(.030, .0740, .0130, .0042, -.30), -z), mn(vent(.0, -.0930, .0075, .0050), -z)]); d = d + .0085 * ss(-.0006, .0022, cut_)
    lip = np.exp(-((y - .083 + .30 * x) / .0060) ** 2) * ss(.055, .040, x) * ss(0, -.05, z) * .0035; d = d - lip; seam = np.exp(-((y + .046 + .22 * z - .055 * ss(.02, .13, z)) / .0024) ** 2) * ss(1.70, 1.95, a) * .0016; d = d + seam; piv = np.hypot(z - .026, y - .010) - .0205; d = np.minimum(d, smax((d - .0026).astype(f32), smax(piv.astype(f32), (.06 - x).astype(f32), .002), .002)); p = np.stack([x, y, z], 1).astype(f32); return smax(d.astype(f32), -ell(p, A(0, -.040, .008), A(.0860, .1080, .1020)), .005)
def helmet(err=2.0e-4, h=.0019):
    lo, hi = around('head', HC, .215); arc = lambda q: np.arctan2(np.abs(q[:, 0]), -(q[:, 2] - .01)) * .125; W = lambda fn: lambda P: fn(HD(P)); inn = W(lambda q: -(ell(np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], 1).astype(f32), A(0, -.040, .008), A(.0875, .1095, .1035))))
    sweep = lambda off: W(lambda q: q[:, 1] - (.066 + off - .34 * np.maximum(0, arc(q) - .10) + .20 * np.maximum(0, arc(q) - .27))); low = lambda off: W(lambda q: (-.056 + off - .17 * np.maximum(0, .16 - arc(q)) + .05 * arc(q)) - q[:, 1]); mid = lambda w: W(lambda q: w * ss(.02, .10, np.abs(q[:, 2] + .02) + .06) - np.abs(q[:, 0]) if False else mn(w - np.abs(q[:, 0]) * (1 + .0 * q[:, 2]), q[:, 1] - .02))
    tail = W(lambda q: mn(q[:, 2] - .118 - .0 * q[:, 1], .047 - q[:, 1])); vent = W(lambda q: (lambda x, y, z: np.maximum.reduce([mn(rbox2(x - .034, y + .0830 - .35 * (x - .034), .0180, .0060, .0050), -z), mn(rbox2(x - .030, y - .0740 + .30 * (x - .030), .0125, .0038, .0030), -z), mn(rbox2(x, y + .0930, .0070, .0045, .0040), -z)]))(np.abs(q[:, 0]), q[:, 1], q[:, 2])); vis = W(lambda q: mn(visor_(q), .09 - q[:, 2])); gasket = W(lambda q: mn(visor_(q) + .0030, .09 - q[:, 2])); piv = W(lambda q: mn(.0205 - np.hypot(q[:, 2] - .026, q[:, 1] - .010), np.abs(q[:, 0]) - .06)); trim_ = W(lambda q: -.1065 - q[:, 1] + .16 * q[:, 2])
    return solid(helm_, lo, hi, h, err, .035, [('lacyellow', sweep(-.011)), ('lacblue', sweep(0.)), ('lacyellow', low(.010)), ('lacblue', low(0.)), ('lacwhite', mid(.0200)), ('lacyellow', mid(.0125)), ('lacdeep', tail), ('hardblack', piv), ('hardblack', trim_), ('hardblack', gasket), ('hardblack', vent), ('visor', vis), ('knit', inn)], 'lacwhite')
_nk = Loft(glob((0, -.035, .004), 'neck'), glob((0, .125, 0), 'neck'), [(0, 0, 0, .060, .060, .058, .062, 2), (.5, 0, 0, .058, .058, .058, .060, 2), (1, 0, 0, .064, .064, .062, .066, 2)])
def neck(): lo, hi = glob((0, .045, 0), 'neck') - .13, glob((0, .045, 0), 'neck') + .13; return solid(lambda P: _nk(P) + .0010 * np.sin(180 * loc(P, 'neck')[:, 1]).astype(f32), lo, hi, .0045, 5e-4, .05, base='knit')
def plug(): # closes the collar around the neck, moves with the leather
    lo, hi = glob((0, -.02, 0), 'neck') - .12, glob((0, -.02, 0), 'neck') + .12; return solid(lambda P: smax((trunk(P) + .0012).astype(f32), (np.abs(onspine(P)[:, 0] - .5885) - .0135).astype(f32), .003), lo, hi, .004, 4e-4, .05, base='knit')
if __name__ == '__main__':
    import time, pack; pick = sys.argv[1:] or ['helmet', 'hump', 'shells', 'glove', 'boot', 'neck']; ms = []
    for n in pick:
        t = time.time(); r = globals()[n](); r = r if isinstance(r, list) else [(r, n)]; print(n, sum(len(m.f) for m, _ in r), 'faces', [(b, len(m.f)) for m, b in r], '%.1f s' % (time.time() - t)); ms += [m for m, _ in r]
    ms += [m.mirror() for m in ms if m.v[:, 0].min() > .02]; m = geo.join([(lambda q, k: q.set('ci', k.astype(float)[:, None]))(*geo.split_by(m, m.fa['lab'])) for m in ms]); m.set('ao', 1.); pack.write(os.path.join(HERE, '../../lab/rider/view.bin'), [('a', m)], dict(palette=[p[:3] + [0] for p in PALETTE]))
