"""Everything on the bike that is not bodywork: wheels, brakes, fork, bars, frame, engine, exhaust, swingarm, chain, rear sets. Every function returns [(group, mesh, bone, mirrored too)]."""
from body import *
import trim
from scipy.interpolate import CubicSpline
trim.REG.update(steel=(512, 768, 512, 128), tibrush=(512, 896, 256, 128), brush=(768, 896, 256, 128))      # drawn by js/car/bike.js on the free part of the sheet
# colours only the bike has. They travel in the header of bike0.bin; the sheet of the car is not touched. (sRGB, roughness, metalness)
trim.SW.update(anod=('#1a1b1f', .38, .35), gloss=('#060607', .12, 0), cast=('#33353a', .54, .55), rawalu=('#c2c5c9', .34, 1), goldano=('#d8a02c', .27, 1), chrome=('#e2e6ea', .09, 1), tape=('#0826b8', .36, 0), fillgold=('#f08c14', .28, .85), titan=('#b9aa96', .33, 1)); trim.SW.setdefault('satin', ('#15161a', .44, .25)); trim.NAMES[:] = list(trim.SW)
RK = math.radians(24); AX = np.array([0, math.cos(RK), math.sin(RK)]); PIV = np.array([0, .440, .140]); GRIP = np.array([.285, .845, -.400]); BAR = np.array([.8743, -.1392, .4649]); FWD = np.array([.4696, 0, -.8829])
FRAME, FORK, LEG, WF, SF, ARM, WR, SR = range(8)
tube = lambda s, x=.105: np.array([x, RF + s * AX[1], ZF + s * AX[2]])            # fork leg, s metres above the axle
stem = lambda y: np.array([0, y, ZF - .098 + math.tan(RK) * y])
bar = lambda t: GRIP + BAR * t
CAN0, CAN1 = np.array([.1180, .2680, .2320]), np.array([.1860, .3915, .4870])                             # silencer: middle of its front and of its mouth
def dye(m, name): return m.set('uv', sw(name))
def rev(o, d, prof, seg=20, name='steel'):
    d = np.asarray(d, float); return dye(lathe(prof, seg).xf(frame(o, x=d, y=(0, 1, 0) if abs(d[1]) < .9 * np.linalg.norm(d) else (0, 0, 1))), name)
def rod(a, b, r, r2=None, seg=12, name='steel', c=.0015):
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); q = r if r2 is None else r2; k = np.linspace(0, 1, 2 + int(L / .055))[1:-1]; mid = [(r + (q - r) * t, c + (L - 2 * c) * t) for t in k]      # rings in between carry the shading
    return rev(a, b - a, [(0, 0), (r - c, 0), (r - c, 0), (r, c), (r, c), *mid, (q, L - c), (q, L - c), (q - c, L), (q - c, L), (0, L)], seg, name)
def pipe(P, r, n=20, seg=10, name='rubber', w=None, **k):
    m = dye(sweep(smooth_path(P, n), ring(r, seg), **k), name); return m
def field(f, lo, hi, h, err, name, T=np.zeros(1), maxlen=.05): return dye(sdf_mesh(vec(f), T, lo, hi, h, err=err, maxlen=maxlen), name)
def bolts(P, n, r=.0055, name='screw'): return join([CL.patch(np.asarray(p, float), np.asarray(n, float), r, name) for p in P])
def cap(p, n, r=.006, h=.005, name='screw', seg=9): return rev(p, n, ([(r, -.001), (r, h * .75), (r, h * .75), (r * .84, h)] if r > .0072 else [(r, -.001), (r, h)]) + [(r * (.84 if r > .0072 else 1), h), (r * .52, h), (r * .52, h), (r * .52, h * .3), (r * .52, h * .3), (0, h * .3)], seg, name)      # socket screw
def nut(p, n, r, h, name='rawalu', core='darkmetal'): return join([rev(p, n, [(r * 1.22, 0), (r * 1.22, h * .22), (r * 1.22, h * .22), (0, h * .22)], 18, name), rev(p, n, [(r, h * .2), (r, h * .92), (r, h * .92), (r * .9, h), (r * .9, h), (r * .58, h), (r * .58, h), (r * .58, h * .5)], 6, name), rev(p, n, [(r * .56, h * .3), (r * .56, h * 1.05), (r * .56, h * 1.05), (r * .34, h * 1.05), (r * .34, h * 1.05), (r * .34, h * .5), (r * .34, h * .5), (0, h * .5)], 10, core)])
def facet(pts, k=2):
    """Polygon [(x, y, r)] with each corner cut r from its tip, k points per corner: enough for windows and plates."""
    P = np.array([p[:2] for p in pts], float); out = []
    for i, p in enumerate(pts): a, b = [P[i] + (P[j] - P[i]) / np.linalg.norm(P[j] - P[i]) * min(p[2], .48 * np.linalg.norm(P[j] - P[i])) for j in (i - 1, (i + 1) % len(P))]; out += [a * (1 - t) ** 2 + P[i] * 2 * t * (1 - t) + b * t * t for t in np.linspace(0, 1, k)]
    return np.array(out)
def slab(poly, x, t, ch=.0022, holes=(), name='anod', face=None, bend=None, step=.09, back=True, tex=None):
    """Machined plate standing along the bike: outline and holes in (z, y), outer face at x, thickness t inwards, chamfered edges. face: swatch of the outer face, bend(q): shift in x."""
    ar = lambda p: .5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]); P = np.asarray(poly, float); P = P if ar(P) > 0 else P[::-1]; H = [h if ar(h) < 0 else h[::-1] for h in map(lambda q: np.asarray(q, float), holes)]; b = bend or (lambda q: np.zeros(len(q))); out, ins = [], []
    put = lambda q, dx: np.stack([x + dx + b(q), q[:, 1], q[:, 0]], 1)
    def add(V, F, N, nm):
        F = np.array(F); s = (np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) * N[F].mean(1)).sum(1) < 0; F[s] = F[s][:, ::-1]; out.append(dye(Mesh(V, F, N), nm))
    for p in [P, *H]:
        d = np.roll(p, -1, 0) - p; d /= np.linalg.norm(d, axis=1)[:, None]; n = np.stack([d[:, 1], -d[:, 0]], 1); n0 = np.roll(n, 1, 0); m = n + n0; m /= np.maximum((m * m).sum(1) / 2, .3)[:, None]; q = p - m * ch; ins.append(q); k = len(p); j = np.roll(np.arange(k), -1)
        sm = (n * n0).sum(1) > .80; u = (n + n0) / np.maximum(np.linalg.norm(n + n0, axis=1), 1e-9)[:, None]; a = np.where(sm[:, None], u, n); e = np.where(sm[j][:, None], u[j], n); i = np.arange(k); f = np.r_[np.stack([i, i + k, i + 2 * k], 1), np.stack([i + k, i + 3 * k, i + 2 * k], 1)]
        add(np.r_[put(p, -ch), put(p[j], -ch), put(p, -t), put(p[j], -t)], f, np.concatenate([np.stack([0 * w[:, 0], w[:, 1], w[:, 0]], 1) for w in (a, e, a, e)]), name)
        add(np.r_[put(q, 0), put(q[j], 0), put(p, -ch), put(p[j], -ch)], f, np.concatenate([np.stack([0 * w[:, 0] + 1, w[:, 1], w[:, 0]], 1) for w in (a, e, a, e)]) / math.sqrt(2), face or name)
    V, F = fill(ins[0], step, ins[1:]); e = np.array([1e-3, 0]); w = np.array([0, 1e-3]); N = np.stack([np.ones(len(V)), -(b(V + w) - b(V - w)) / 2e-3, -(b(V + e) - b(V - e)) / 2e-3], 1); N /= np.linalg.norm(N, axis=1)[:, None]; add(put(V, 0), F, N, face or name)
    if tex: lo = V.min(0); out[-1].at['uv'] = region(tex, (V - lo) / np.maximum((V.max(0) - lo).max(), 1e-6) * (1, 1))
    if back: V, F = fill(P, step, H); add(put(V, -t), F, np.tile([-1., 0, 0], (len(V), 1)), name)
    return join(out)
@njit
def chain2(y, z, T, i, j, k):
    """Side view of a beam: a row of round links y, z, radius. Returns the distance to its outline and to its middle line."""
    d = 1e9; c = 1e9
    for n in range(i, j - 1):
        ay, az, ra = T[n, 0], T[n, 1], T[n, 2]; dy, dz = T[n + 1, 0] - ay, T[n + 1, 1] - az; t = clamp(((y - ay) * dy + (z - az) * dz) / (dy * dy + dz * dz), 0., 1.); q = math.sqrt((y - ay - t * dy) ** 2 + (z - az - t * dz) ** 2); d = smin(d, q - ra - (T[n + 1, 2] - ra) * t, k); c = min(c, q)
    return d, c

# ------------------------------------------------------------------ wheels
RIM = .2262                                                                          # outer edge of the rim
def tyre(front, seg=72, lod=0):
    """Slick. Texture: u once round the wheel, v 0..0.46 side wall from shoulder to rim, 0.5..1 tread; the drawing repeats twice (two names on each side) and reads correctly from both sides."""
    R_, half, Rc, zc = (RF, .060, .0650, ZF) if front else (RR, .0905, .0985, ZR); te = half * .955; crown = lambda x: R_ - Rc + np.sqrt(np.maximum(Rc ** 2 - x ** 2, 1e-9)); r0 = float(crown(te)); W = .0505 if front else .0775
    side = CubicSpline([0, 1, 2, 3], [(r0, te), (r0 - .012, half), (.2440, half * .965), (RIM - .0022, W - .001)])(np.linspace(0, 3, 4 if lod else 6)); x = np.linspace(-te, te, 5 if lod else 12); P = np.stack([crown(x), x], 1); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(side, axis=0), axis=1))]; out = []
    m = lathe(P, seg); m.at['uv'][:, 1] = .5 + .5 * (m.v[:, 0] + te) / (2 * te); out.append(m)
    for s in (1, -1): m = lathe(side if s > 0 else side[::-1] * [1, -1], seg); r = np.hypot(m.v[:, 1], m.v[:, 2]); m.at['uv'][:, 1] = np.interp(-r, -side[:, 0], l / l[-1] * .46); m.at['uv'][:, 0] = m.at['uv'][:, 0] if s > 0 else 1 - m.at['uv'][:, 0]; out.append(m)
    return join(out).xf(T4((0, R_, zc), rx=math.radians(67. if front else 100.)))      # turned so that the names stand as in the photo
@njit
def _rim(x, y, z, T):
    """Five slim spokes, each split by a long slot, hub and inner band. T: rim radius, hub half width, spoke half thickness at hub and rim."""
    r = math.sqrt(y * y + z * z) + 1e-9; s = 6.283185307179586 / 5; a = math.atan2(z, y); a -= s * math.floor(a / s + .5); u = clamp((r - .04) / (T[0] - .055), 0., 1.); t = abs(r * math.sin(a)); w = .0215 - .0075 * sst(.045, .130, r) + .0150 * sst(.168, .206, r)
    hx = T[2] + (T[3] - T[2]) * u; q = t - w; d = smax(q, abs(x) - hx, .003); d = smax(d, (q + abs(x) - hx + .0055) * .7071, .002); o = smax(t - .0042 - .0016 * sst(.10, .15, r), abs(r - .1140) - .0480, .004); d = smax(d, -o, .0025); d = smax(d, r - T[0] + .012, .002)
    hub = smax(r - .0360 - .012 * sst(T[1] * .4, T[1] * .75, abs(x)), abs(x) - T[1], .004); d = smin(d, hub, .012); band = smax(abs(r - T[0] + .0175) - .0052, abs(x) - T[3] - .008, .004); d = smin(d, band, .012); return smax(d, .0135 - r, .002)
def rim(front):
    zc, y0, W = (ZF, RF, .0505) if front else (ZR, RR, .0775); T = np.array([.2140, .046 if front else .062, .020 if front else .025, .0125]); M = T4((0, y0, zc)); f = field(_rim, (-.07, -.21, -.21), (.07, .21, .21), .0023, 8e-4, 'gloss', T, .09)
    p = [(.2235, W - .008), (RIM, W - .004), (RIM, W - .001), (.2242, W + .0012), (.2242, W + .0012), (.2150, W + .0012), (.2150, W + .0012), (.2125, W - .001), (.2090, W - .012), (.2030, W - .020), (.1968, W - .036)]; q = p + [(r, -x) for r, x in p[::-1]]; b = dye(lathe(q, 54), 'gloss')
    s = [dye(lathe([(.2236, k * (W + .0016)), (.2166, k * (W + .0016))][::k], 54), 'tape') for k in (1, -1)]; return f.xf(M), join([b, *s]).xf(M)
def rim_blur(front):
    """Stand-in for the spokes at speed; cov = share of the angle they cover."""
    zc, y0 = (ZF, RF) if front else (ZR, RR); rr = np.array([.040, .055, .085, .11, .15, .19, .1975]); u = np.clip((rr - .04) / .159, 0, 1); w = np.array([.0215, .0195, .0125, .0105, .0095, .0210, .028]); cov = np.clip(5 * w / (math.pi * rr), 0, 1); cov[-1] = 1.; out = []
    for s in (1, -1): m = lathe(np.stack([rr, s * ((.020 if front else .025) - .0090 * u)], 1)[::-s], 32); m.at['cov'] = np.interp(np.hypot(m.v[:, 1], m.v[:, 2]), rr, cov)[:, None]; out.append(m)
    return join(out).xf(T4((0, y0, zc)))
def arcs(prof, n, seg, reg, fu):
    """A disc made of n equal arcs, so that the drawing repeats without a seam."""
    a = 2 * math.pi / n; m = lathe(prof, seg, arc=a); m.at['uv'] = region(reg, np.stack([m.at['uv'][:, 0] * 2 * math.pi / a, fu(np.hypot(m.v[:, 1], m.v[:, 2]))], 1)); return join([m.xf(T4(rx=i * a)) for i in range(n)])
def disc(front):
    """Brake disc: first the wide drilled ring (it glows), then the black carrier with silver buttons."""
    a, b, t, x, y0, zc = (.1170, .1600, .0025, .0725, RF, ZF) if front else (.0740, .1100, .0022, .1010, RR, ZR); n = 10 if front else 6; m = arcs([(a, -t), (b, -t), (b, -t), (b, t), (b, t), (a, t), (a, t), (a, -t)], 6, 11 if front else 7, 'steel', lambda r: (r - a) / (b - a)); M = T4((x, y0, zc)); k = np.arange(n) * 2 * math.pi / n; dirs = np.stack([np.cos(k), np.sin(k)], 1); out = []
    ri = .058 if front else .040; c = a - .0165; hw = math.pi / n; lug = [(-.0120, a - .0095), (-.0065, a + .0028), (.0065, a + .0028), (.0120, a - .0095)] if front else [(-.0100, a - .0095), (-.0060, a + .0010), (.0060, a + .0010), (.0100, a - .0095)]; R2 = lambda g: np.array([[math.cos(g), math.sin(g)], [-math.sin(g), math.cos(g)]])      # a lug for each button, a window between each two arms
    q = np.concatenate([np.array([(y, x_) for x_, y in lug] + [((a - .0095) * math.cos(g), (a - .0095) * math.sin(g)) for g in np.linspace(lug[-1][0] / lug[-1][1], 2 * hw - lug[-1][0] / lug[-1][1], 5 if front else 7)[1:-1]]) @ R2(j) for j in k])
    win = lambda j: facet([(r * math.cos(j + g), r * math.sin(j + g), w) for r, g, w in ((c, hw - .0052 / c, .006), (c + .0015, 0, .008), (c, -hw + .0052 / c, .006), (ri + .010, -hw + .0060 / ri, .005), (ri + .010, hw - .0060 / ri, .005))])
    out.append(slab(q, .0034, .0068, .0009, [win(j + hw) for j in k] + [ring(.022, 12)], 'anod', step=.05))
    for (u, v) in dirs * (a - .0028 if front else a - .006): out.append(rev((-.0046, v, u), (1, 0, 0), [(.0094, 0), (.0094, .0092), (.0094, .0092), (.0050, .0092), (.0050, .0092), (.0050, .0050), (.0050, .0050), (0, .0050)], 10, 'rawalu') if front else CL.patch(np.array([.0040, v, u]), np.array([1., 0, 0]), .0055, 'screw'))
    for j in range(5 if front else 4): g = j * 2 * math.pi / (5 if front else 4) + .35; r = ri - .008; out.append(cap((.0034, r * math.sin(g), r * math.cos(g)), (1, 0, 0), .0062, .0050, 'screw', 8))
    out.append(rev((-.030 if front else -.042, 0, 0), (1, 0, 0), [(ri - .012, 0), (ri - .012, .024 if front else .036), (ri - .008, .027 if front else .039)], 20, 'gloss')); return m.xf(M), join(out).xf(M)
@njit
def _cal(x, y, z, T):
    """Radial caliper: frame at the axle, disc plane x = 0, T: angle, disc radius, scale. u outwards along the radius, v along the disc, w across it."""
    c, s = math.cos(T[0]), math.sin(T[0]); u = (y * s + z * c - T[1]) / T[2] + .020; v = (y * c - z * s) / T[2]; w = x / T[2]; e = u + 2.67 * v * v; d = smax(smax(abs(e - .006) - .0310, abs(v) - .0580 + .30 * max(e, 0.), .005), abs(w) - .0375 + .16 * max(abs(v) - .030, 0.) + .10 * abs(e), .004)
    d = smax(d, -smax(abs(w) - .0062, u - .0235, .002), .002)
    for k in (-1, 1): p = smax(math.sqrt((v - k * .0205) ** 2 + (e + .001) ** 2) - .0190, abs(w) - .0415, .003); d = smin(d, p, .003); q = smax(math.sqrt((v - k * .0525) ** 2 + w * w) - .0090, abs(u - .0255) - .0115, .002); d = smin(d, q, .003)
    q = smax(smax(abs(v) - .0050, abs(e - .006) - .0190, .003), .0360 - abs(w), .001); d = smax(d, -q, .002); q = smax(abs(v) - .0330, abs(w) - .0125, .003); return smax(d, -smax(q, .010 - u, .002), .002) * T[2]
def caliper(front):
    x, y0, zc, T = (.0725, RF, ZF, np.array([math.radians(8), .160, 1.])) if front else (.1010, RR, ZR, np.array([math.radians(72), .112, .70])); K = T[2]; M = T4((x, y0, zc)); c, s = math.cos(T[0]), math.sin(T[0]); at_ = lambda u, v, w: np.array([w, (u + T[1] / K - .020) * s + v * c, (u + T[1] / K - .020) * c - v * s]) * K
    m = [field(_cal, (-.05, -.06, .07) if front else (-.05, .02, -.06), (.05, .11, .21) if front else (.05, .17, .11), .0017, 7e-4, 'anod', T, .06)]
    for sg in ((1, -1) if front else (1,)):
        for k in (-1, 1): m.append(rev(at_(-.001 - 2.67 * .0205 ** 2, k * .0205, sg * .0405), (sg, 0, 0), [(.0160, 0), (.0160, .0030), (.0160, .0030), (.0136, .0042), (.0136, .0042), (.0070, .0042), (.0070, .0042), (.0055, .0016), (.0055, .0016), (0, .0016)] if front else [(.0120, 0), (.0120, .003), (.0120, .003), (0, .0035)], 18 if front else 10, 'goldano' if front else 'cast'))
    m += [cap(at_(.0365, k * .0525, 0), at_(1, k * .0525, 0) - at_(0, k * .0525, 0), .0064 * K, .0060 * K, 'screw', 8) for k in (-1, 1)]; return join(m).xf(M)

# ------------------------------------------------------------------ fork, clamps, bars, controls
@njit
def _foot(x, y, z, T):
    """Fork bottom: sleeve, split clamp round the axle, two arms to the radial caliper with a thin web; world frame."""
    ax, ay, az = .105, RF, ZF; c, s = T[0], T[1]; h = (y - ay) * c + (z - az) * s; p = (z - az) * c - (y - ay) * s; q = math.sqrt((x - ax) ** 2 + p * p); d = smax(q - .0240, abs(h - .066) - .042, .002); d = smin(d, smax(q - .0262, abs(h - .100) - .0070, .0015), .002)
    b = smax(math.sqrt((y - ay) ** 2 + (z - az) ** 2) - .0280, abs(x - .1030) - .0245, .003); b = smin(b, rbox(x - .1050, h - .028, p, .0205, .038, .0245, .003), .004); d = smin(d, b, .005)
    for k in range(2):
        y0, y1, y2 = (.352, .3750, .3750) if k == 0 else (.288, .2660, .2715); z0, z1, z2 = (-.650, -.548, -.5270) if k == 0 else (-.668, -.560, -.5130); e = capsule(x, y, z, .1010, y0, z0, .0945, y1, z1, .0125, .0098); e = smin(e, capsule(x, y, z, .0945, y1, z1, .0800, y2, z2, .0098, .0092), .003); d = smin(d, e, .008)
    d = smin(d, rbox(x - .0930, y - .3200, z + .6080, .0030, .046, .046, .002), .006); d = smax(d, -smax(math.sqrt((y - .322) ** 2 + (z + .598) ** 2) - .0120, .0940 - x, .001), .001)
    d = smax(d, -smax(abs(p) - .0011, max(h - .004, .010 - q), .0005), .0008); return smax(d, -smax(math.sqrt((y - ay) ** 2 + (z - az) ** 2) - .0170, .1215 - x, .001), .0012)
@njit
def _clamp(x, y, z, T):
    """Fork bridge in its own frame: y along the steering axis, z backwards. T: half thickness, pocket."""
    X = abs(x); a = math.sqrt(x * x + z * z) - .031; b = math.sqrt((X - .105) ** 2 + (z + .0325) ** 2) - .0375; t = clamp((X * .105 + z * -.0325) / (.105 ** 2 + .0325 ** 2), 0., 1.); w = math.sqrt((X - .105 * t) ** 2 + (z + .0325 * t) ** 2) - .0225; d = smin(smin(a, b, .02), w, .02); e = d; d = smax(d, abs(y) - T[0], .0010); d = smax(d, (e + abs(y) - T[0] + .0030) * .7071, .0010)
    t = clamp(t, .30, .62); p = math.sqrt((X - .105 * t) ** 2 + (z + .0325 * t) ** 2) - .0125; d = smax(d, -smax(p, T[0] - .0050 - y, .002), .0015) if T[1] > 0 else d; return smax(d, -smax(abs(X - .105) - .0012, z + .045, .001), .001)
@njit
def _clip(x, y, z, T):
    """Clip-on: ring round the fork tube, arm forwards to the bar (world frame)."""
    c, s = .9135, .4067; px, py, pz = x - .105, y - T[0], z - T[1]; h = py * c + pz * s; q = pz * c - py * s; r = math.sqrt(px * px + q * q); d = smax(r - .0365, abs(h) - .0140, .0025); d = smin(d, capsule(x, y, z, .108, T[0] + .002, T[1] - .020, T[2], T[3], T[4], .0125, .0165), .008); return smax(d, -smax(abs(px) - .0014, .012 - q, .001), .001)
@njit
def _master(x, y, z, T):
    """Radial brake or clutch master cylinder on the bar; frame: x along the bar outwards, y up, z back."""
    d = smax(math.sqrt(y * y + z * z) - .0180, abs(x) - .0105, .002); d = smin(d, capsule(x, y, z, -.004, .002, -.012, -.020, .004, -.058, .0115, .0130), .005); d = smin(d, capsule(x, y, z, -.004, .001, -.020, .022, 0., -.034, .0080, .0075), .005); return d
sst_ = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x) - a) / (b - a), 0, 1))
def controls():
    """Clip-ons, grips, levers, reservoirs, brake lines, steering damper. All dark: the rider sees them along the lower edge of the picture."""
    out = []; T = np.array([.8590, tube(.6120)[2], *(bar(-.150))]); c = field(_clip, (.055, .810, -.515), (.175, .905, -.375), .0020, 5e-4, 'anod', T, .04); b = rod(bar(-.166), bar(.066), .0112, name='anod'); pr = [(0, 0), (.0150, 0), (.0150, 0), (.0170, .003), (.0170, .008), (.0170, .008), (.0158, .0095)]; n = 10
    for i in range(n): q = .012 + i * .0107; pr += [(.0167, q), (.0155, q + .0062)]
    pr += [(.0170, .1190), (.0176, .1230), (.0176, .1230), (.0150, .1250), (.0150, .1250), (0, .1250)]; g = rev(bar(-.0625), BAR, pr, 14, 'rubber'); e = rev(bar(.0625), BAR, [(0, 0), (.0165, 0), (.0165, 0), (.0170, .010), (.0135, .022), (.0135, .022), (.0060, .0225), (.0060, .0225), (.0060, .018), (.0060, .018), (0, .018)], 14, 'anod')
    M = frame(bar(-.0980), x=BAR, z=-FWD, y=(0, 1, 0)); mc = field(_master, (-.05, -.03, -.09), (.04, .03, .03), .0018, 5e-4, 'anod').xf(M); pod = dye(box(.024, .034, .032, .005, 1).xf(M @ T4((.024, 0, -.002))), 'black')
    P = [bar(-.080) + FWD * .036, bar(-.066) + FWD * .046, bar(-.030) + FWD * .056, bar(.020) + FWD * .058, bar(.058) + FWD * .062, bar(.072) + FWD * .072]; k = np.linspace(0, 1, 16); lv = dye(sweep(smooth_path(P, 16), ring(1., 8), scale=np.stack([.0042 + .0012 * (k > .93), np.interp(k, [0, .2, .9, .95, 1], [.0095, .0082, .0066, .0072, .0035])], 1)), 'anod'); kn = rev(bar(-.074) + FWD * .040 - (0, .0105, 0), (0, 1, 0), [(.0062, 0), (.0062, .021), (.0062, .021), (.0030, .022), (.0030, .022), (0, .022)], 10, 'goldano')
    out += [('trim', m, FORK, True) for m in (c, b, g, e, mc, pod, lv, kn)]; o = M[:3, 3] + M[:3, 0] * -.020 + FWD * .058; pot = o + np.array([.004, .040, .010])
    out.append(('trim', join([rev(pot, (0, 1, 0), [(0, -.014), (.0135, -.014), (.0135, -.014), (.0142, .010), (.0142, .010), (0, .010)], 14, 'cast'), rev(pot, (0, 1, 0), [(.0155, .010), (.0155, .0165), (.0155, .0165), (.0140, .0180), (.0140, .0180), (0, .0180)], 14, 'black'), pipe([o, o + (0, .014, 0), pot - (0, .014, 0)], .0035, 6, 6)]), FORK, False))
    line = [o + FWD * .012, o + (-.040, -.006, -.026), (.060, .800, -.530), (.052, .715, -.552), (.078, .640, -.508), (.1010, .560, -.4790), (.1030, .480, -.4800), (.0960, .420, -.5060), (.0790, .388, -.5290)]      # brake lines: they give way between fork and leg
    for s in (1, -1): m = pipe(np.array(line) * (s, 1, 1), .0033, 30, 6, 'anod'); y = m.v[:, 1]; m.at['w'] = sst_(.66, .50, y)[:, None]; out.append(('trim', m, (FORK, LEG), False)); f = rev(np.array([.0790 * s, .386, -.5290]), (0, .75, .66), [(.0062, -.004), (.0062, .009), (.0062, .009), (.0040, .013)], 8, 'redmetal'); out.append(('trim', f, LEG, False))
    a, z = np.array([-.066, .800, -.507]), np.array([.066, .800, -.507]); d = z - a; out.append(('trim', join([rev(a, d, [(0, 0), (.0118, 0), (.0118, 0), (.0118, .010), (.0118, .010), (.0104, .011), (.0104, .078), (.0104, .078), (.0118, .079), (.0118, .092), (.0118, .092), (0, .092)], 14, 'goldano'), rod(a + d * .68, z, .0045, seg=8, name='chrome'), rev(z - (.004, 0, 0), (0, 0, 1), [(0, -.006), (.008, -.006), (.008, -.006), (.008, .006), (.008, .006), (0, .006)], 10, 'anod')]), FORK, False)); return out      # steering damper
def fork():
    """Gold upper tubes, bright lower tubes, black feet with the calipers; low dark caps on top."""
    o = tube(0); s = np.linspace(.2290, .6470, 8)[1:-1]; out = [('trim', join([rev(o, AX, [(0, .2030), (.0215, .2030), (.0215, .2030), (.0283, .2050), (.0283, .2050), (.0283, .2130), (.0283, .2130), (.0272, .2140)], 24, 'rubber'), rev(o, AX, [(.0282, .2138), (.0282, .2262), (.0270, .2290), (.0270, .2290), *[(.0270, q) for q in s], (.0270, .6470), (.0270, .6470), (.0258, .6484), (.0258, .6484), (.0200, .6484)], 28, 'goldano'), rev(o, AX, [(.0218, .6470), (.0218, .6510), (.0218, .6510), (.0204, .6524), (.0204, .6524), (.0080, .6524)], 20, 'anod'), rev(o, AX, [(.0080, .6515), (.0080, .6545), (.0080, .6545), (0, .6545)], 6, 'goldano')]), FORK, True)]
    out.append(('trim', rev(o, AX, [(.0205, .095), (.0205, .118), (.0205, .150), (.0205, .19), (.0205, .24), (.0205, .29), (.0205, .315)], 24, 'chrome'), LEG, True)); out.append(('trim', field(_foot, (.066, .245, -.725), (.142, .425, -.498), .0021, 7e-4, 'anod', np.array([AX[1], AX[2]])), LEG, True)); out.append(('trim', caliper(True), LEG, True))
    out.append(('trim', rod((-.122, RF, ZF), (.122, RF, ZF), .0120, seg=12, name='steel'), LEG, False)); out.append(('trim', nut((.1225, RF, ZF), (1, 0, 0), .0125, .0070, 'cast', 'rawalu'), LEG, True)); out.append(('trim', join([cap((.1255, RF + h * AX[1] - .0165 * AX[2], ZF + h * AX[2] + .0165 * AX[1]), (1, 0, 0), .0050, .0035, 'screw', 8) for h in (.040, .058)]), LEG, True))
    for y, t, p in ((.8720, .0080, 1), (.668, .0150, 0)): out.append(('trim', field(_clamp, (-.16, -.03, -.09), (.16, .03, .05), .0026, 6e-4, 'anod', np.array([t, p])).xf(frame(stem(y), x=(1, 0, 0), y=AX)), FORK, False))
    out.append(('trim', nut(stem(.8720) + AX * .0070, AX, .0150, .0075, 'cast', 'anod'), FORK, False)); out.append(('trim', rod(stem(.66), stem(.86), .018, name='darkmetal'), FORK, False)); return out

# ------------------------------------------------------------------ frame, engine, cooling, exhaust
SPAR = np.array([(.795, -.405, .036), (.788, -.300, .041), (.762, -.190, .044), (.714, -.066, .046), (.654, .046, .0455), (.588, .1165, .0420), (.512, .1450, .0405), (.442, .1450, .0410), (.372, .1400, .0410)])           # middle line of the twin spar down to the pivot plate: y, z, half height
FX = lambda z: .034 + .0905 * sst_(-.47, -.09, z)                                      # middle plane of the spar at z; its outer face is .0160 further out
def spar(s0, s1, n, do=0., kh=1.):
    """Piece of the right spar between two ways: flat band between two creases, falling shoulders, thin bevels, round lower end. A piece that starts on another one gets a small front wall."""
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(SPAR[:, :2], axis=0), axis=1))]; C = CubicSpline(L, SPAR); e0 = L[-1] - .040; s = np.linspace(s0, min(s1, e0), n); s = s if s1 < L[-1] else np.r_[s, e0 + .040 * np.sin(np.linspace(0, math.pi / 2, 6))[1:]]
    y, z, h = C(s).T; g = C(s, 1)[:, :2]; g /= np.linalg.norm(g, axis=1)[:, None]; h = h * kh * np.sqrt(1 - np.clip((s - e0) / .040, 0, 1) ** 2); k = np.clip(h / .012, 0, 1)
    def line(u, e, o): w = u * h + e * k; Y, Z = y - g[:, 1] * w, z + g[:, 0] * w; return np.stack([FX(Z) + o + (do if o > 0 else 0), Y, Z], 1)
    Q = [line(*q) for q in ((1, 0, -.0120), (1, 0, .0036), (1, -.0014, .0052), (.40, .0011, .0150), (.40, -.0011, .0160), (-.46, .0011, .0160), (-.46, -.0011, .0150), (-1, .0014, .0052), (-1, 0, .0036), (-1, 0, -.0120))]; Q.append(Q[0]); mid = np.stack([FX(z), y, z], 1); out = []
    for a, b in zip(Q[:-1], Q[1:]): m = grid(np.stack([a, b], 1)); c = mid[np.linalg.norm(m.v[:, None, 1:] - mid[None, :, 1:], axis=2).argmin(1)]; out.append(m if ((m.v - c) * m.n).sum() > 0 else m.flip())
    if do == 0 and s0 > 0: R = np.array([q[0] for q in Q[1:9]]); m = grid(np.stack([R, R - (.0070, 0, 0)], 1)); f = np.array([0, -g[0, 0], -g[0, 1]]); out.append(m if (m.n @ f).sum() > 0 else m.flip())
    return dye(join(out), 'satin')
def frame_():
    X = lambda z: float(FX(np.array(z))); seat = lambda y, z, r, r1: rev((X(z) + .0160, y, z), (1, 0, 0), [(r, -.003), (r, .0012), (r, .0012), (r - .0010, .0022), (r - .0010, .0022), (r1, .0022), (r1, .0022), (r1, -.004)], 16, 'satin'); out = [('trim', join([spar(0, .490, 9, -.0030, .96), spar(.482, 9, 11), seat(.440, .140, .0275, .0205), seat(.573, .096, .0165, .0125)]), FRAME, True)]
    out.append(('trim', rev(stem(.690), AX, [(0, 0), (.034, 0), (.034, 0), (.0365, .004), (.0365, .020), (.0330, .024), (.0330, .144), (.0365, .148), (.0365, .162), (.034, .166), (.034, .166), (0, .166)], 22, 'satin'), FRAME, False)); a = np.arange(8) * math.pi / 4
    out.append(('trim', join([nut((X(.14) + .0125, *PIV[1:]), (1, 0, 0), .0178, .0095, 'rawalu', 'hole'), cap((X(.096) + .0125, .573, .096), (1, 0, 0), .0125, .0070, 'darkmetal', 12), cap((X(.179) + .0085, .6120, .1690), (1, 0, 0), .0082, .0065, 'screw', 10), cap((X(.17) + .0155, .3960, .1420), (1, 0, 0), .0075, .0060, 'screw', 10), cap((X(.02) + .0155, .6650, .0230), (1, 0, 0), .0070, .0050, 'screw', 10)]), FRAME, True))
    Z = np.array([[-.070, -.655], [.070, -.655], [.070, -.528], [-.070, -.528]]); pl = lambda y, s: Mesh(np.c_[Z[:, 0], np.full(4, y), Z[:, 1]], np.array([[0, 2, 1], [0, 3, 2]])[:, ::s], np.tile((0., float(s), 0.), (4, 1))); out.append(('trim', dye(join([pl(.794, 1), pl(.790, -1)]), 'anod'), FRAME, False))      # floor of the cockpit in front of the fork: hides the mudguard from the rider's eye when the fork is compressed
    lug = slab(outline([(.150, .628, .006), (.196, .612, .010), (.208, .588, .012), (.190, .572, .010), (.165, .585, .006)], step=.02), .1300, .016, .0020); out.append(('trim', join([lug, cap((.1300, .5900, .1935), (1, 0, 0), .0085, .0065, 'screw', 10)]), FRAME, True))       # joint of the rear frame
    out.append(('trim', rod((-.114, .700, .02), (.114, .700, .02), .013, seg=10, name='satin'), FRAME, False)); out.append(('trim', dye(box(.17, .100, .34, .02, 1).xf(T4((0, .722, -.105), rx=.05)), 'interior'), FRAME, False)); out.append(('trim', dye(box(.17, .070, .26, .02, 1).xf(T4((0, .722, .250), rx=-.12)), 'interior'), FRAME, False)); return out
COV = (.505, .016)                                                                    # middle of the round engine covers: y, z
@njit
def _engine(x, y, z, T):
    """Case, inclined block with fins, head, sump, gearbox and the round covers on both sides."""
    d = rbox(x, y - .372, z + .070, .120, .092, .165, .012); c, s = .906, .423; a, b = y - .560, z + .185; u, v = a * c - b * s, a * s + b * c; d = smin(d, rbox(x, u, v, .156, .120, .072, .008), .012); d = smin(d, rbox(x, u - .125, v, .170, .026, .080, .010), .003)
    d = smin(d, rbox(x, y - .255, z + .060, .072, .052, .115, .012), .012); d = smin(d, rbox(x, y - .445, z - .058, .100, .085, .072, .012), .012)
    e, f = y - T[0], z - T[1]; r = math.sqrt(e * e + f * f); q = smax(r - .0830, abs(abs(x) - .1120) - .0220, .0015); g = math.atan2(e, f) * 10 / 6.283185307179586; g = (g - math.floor(g + .5)) * 6.283185307179586 / 10; bx, by = r * math.cos(g) - .0845, r * math.sin(g); q = smin(q, smax(math.sqrt(bx * bx + by * by) - .0085, abs(abs(x) - .1120) - .0235, .001), .002)
    q = smin(q, smax(smax(r - .0690 + .35 * max(abs(x) - .140, 0.), abs(abs(x) - .1240) - .0260, .003), -1., .001), .0015); q = smax(q, -smax(abs(r - .0725) - .0016, .1325 - abs(x), .0005), .0008)
    return smin(d, q, .003)
def engine():
    m = field(_engine, (-.20, .19, -.31), (.20, .72, .15), .0040, 9e-4, 'cast', np.array(COV), .11); c = m.v[m.f].mean(1); k = ((np.hypot(c[:, 1] - COV[0], c[:, 2] - COV[1]) < .0945) & (np.abs(c[:, 0]) > .1160)).astype(int); m, vk = split_by(m, k); m.at['uv'] = np.where(vk[:, None] > 0, sw('satin'), sw('cast')); out = [('trim', m, FRAME, False)]; a = np.arange(10) * math.pi / 5
    rib = lambda k: dye(box(.0062, .0052, 2 * math.sqrt(.0540 ** 2 - (.0150 * k) ** 2), .0014, 1).xf(frame((.1500, COV[0] + .0150 * k * .819, COV[1] - .0150 * k * .574), x=(1, 0, 0), y=(0, .819, -.574))), 'satin'); out.append(('trim', join([rib(k) for k in (-2, -1, 0, 1, 2)]), FRAME, True))      # five slanted ribs across each cover
    out.append(('trim', join([cap((.1350, COV[0] + .0845 * math.sin(t), COV[1] + .0845 * math.cos(t)), (1, 0, 0), .0052, .0040, 'screw', 8) for t in a]), FRAME, True))
    fc = lambda p, n, r: join([rev(p, n, [(r * .86, -.018), (r * .86, .006), (r * .86, .006), (r, .006), (r, .006), (r, .0125), (r, .0125), (r * .92, .0145), (r * .92, .0145), (0, .0145)], 16, 'fillgold'), dye(box(.0075, r * 1.5, r * .42, .0015, 1).xf(frame(np.asarray(p, float) + np.asarray(n, float) * .0165, x=n, y=(0, .8, .6))), 'fillgold')])
    out.append(('trim', fc((.1475, .5670, -.0020), (1, 0, 0), .0165), FRAME, False)); out.append(('trim', fc((-.1210, .3760, .0830), (-1, 0, 0), .0205), FRAME, False))
    q = outline([(-.010, .420, .02), (.030, .458, .02), (.092, .448, .02), (.104, .405, .02), (.082, .352, .02), (.020, .346, .03)], step=.02); out.append(('trim', join([slab(q, .1230, .0100, .0022, [outline([(.030, .432, .006), (.076, .426, .006), (.070, .416, .005), (.034, .420, .005)], step=.02)]), *[cap((.1230, y, z), (1, 0, 0), .0052, .0045, 'screw', 8) for y, z in ((.440, .034), (.436, .090), (.366, .030))]]).mirror(), FRAME, False))      # cover of the front sprocket
    c_, s_ = .906, .423; fin = lambda u: dye(box(.342, .0056, .156, .0012, 1).xf(frame((0, .560 + u * c_, -.185 - u * s_), x=(1, 0, 0), y=(0, c_, -s_))), 'cast'); out.append(('trim', join([fin(-.066 + .0205 * k) for k in range(6)] + [dye(box(.250, .120, .0060, .0012, 1).xf(T4((0, .345, -.175 + .045 * k))), 'cast') for k in range(4)]), FRAME, False))       # cooling fins of the block, ribs of the case
    g = lambda P, r=.0135, n=16: pipe(P, r, n, 9); clip_ = lambda p, d, r=.0150: rev(p, d, [(r * .8, -.004), (r, -.004), (r, -.004), (r, .004), (r, .004), (r * .8, .004)], 12, 'steel')
    out.append(('trim', join([g([(.132, .655, -.335), (.158, .648, -.290), (.166, .600, -.225), (.152, .560, -.165), (.120, .548, -.120)]), clip_((.1405, .653, -.318), (.75, -.12, .65)), g([(-.132, .392, -.320), (-.152, .398, -.270), (-.150, .440, -.190), (-.134, .470, -.120), (-.118, .470, -.080)]), g([(.120, .640, -.150), (.150, .655, -.110), (.150, .640, -.050), (.128, .600, -.010)], .0065, 12), g([(-.120, .640, -.150), (-.150, .655, -.110), (-.150, .635, -.050), (-.126, .595, -.010)], .0065, 12)]), FRAME, False))       # water and breather hoses
    d = np.array([0, .82, .57]); T_ = [rev((x, .635, -.170), d, [(.0215, 0), (.0215, .018), (.0215, .018), (.0245, .019), (.0245, .024), (.0245, .024), (.0205, .025), (.0205, .052), (.0205, .052), (.0235, .053), (.0235, .062)], 12, n) for x in (-.105, -.035, .035, .105) for n in ('cast',)]; out.append(('trim', join(T_ + [rod((-.140, .672, -.118), (.140, .672, -.118), .0065, seg=8, name='goldano'), rod((-.150, .655, -.185), (.150, .655, -.185), .0045, seg=6, name='rawalu')]), FRAME, False))       # throttle bodies with the fuel rail
    t = slab(outline([(-.302, .560, .010), (-.240, .560, .010), (-.246, .500, .014), (-.272, .488, .012), (-.292, .508, .010)], step=.02), .1660, .0060, .0015); out.append(('trim', join([t, cap((.1660, .5120, -.2680), (1, 0, 0), .0100, .0065, 'rawalu', 12)]), FRAME, True)); return out      # stay of the fairing
def radiator():
    n, k = 13, 2; x = np.linspace(-.150, .150, n); out = []; f = lambda X, v, o: np.stack([X, .365 + .300 * v, -.3110 - .038 * v + .9 * X * X * .8 - o], -1); G_x, V_ = np.meshgrid(x, np.linspace(0, 1, k), indexing='ij'); uv = np.stack([(G_x + .15) / .30, V_], -1)
    for o, fl in ((.014, False), (-.014, True)): g = grid(f(G_x, V_, o), uv=region('rad', uv.reshape(-1, 2)).reshape(n, k, 2)); g = g.flip() if (g.n[:, 2].mean() < 0) == fl else g; out.append(g)
    for v in (0, 1): out.append(dye(sweep(f(x, np.full(n, float(v)), 0.), superring(.0185, .0130, 12, 5)), 'black'))
    for s in (-1, 1): out.append(dye(sweep(f(np.full(2, s * .152), np.array([0., 1.]), 0.), superring(.0090, .0170, 10, 5), up=(0, 0, 1)), 'anod'))
    return [('trim', join(out), FRAME, False)]
def slant(o, d, rows, seg, name):
    """Tube of rings (way, radius, slant): slant tilts the ring in the side view, 0 = square to the axis."""
    d = d / np.linalg.norm(d); w = np.cross(d, (1, 0, 0)); w /= np.linalg.norm(w); w = w if w[1] > 0 else -w; u = np.cross(w, d); a = np.linspace(0, 2 * math.pi, seg, endpoint=False); R = np.stack([o + d * s + np.cos(a)[:, None] * r * u + np.sin(a)[:, None] * r * w + np.sin(a)[:, None] * r * k * d for s, r, k in rows]); m = grid(R, cv=True); mid = np.stack([o + d * s for s, *_ in rows]); return m, mid
def exhaust():
    """Four headers in heat colours, collector under the engine, short silencer on the right: carbon sleeve, cap of brushed titanium cut at a slant, dark inner pipe."""
    out = []; heat = lambda P, r, n, u0, u1, seg=10: (lambda m, L: (m.at.__setitem__('uv', region('heat', np.stack([u0 + (u1 - u0) * np.clip(m.at['uv'][:, 0] / L, 0, 1), np.full(len(m.v), .5)], 1))), m)[1])(sweep(smooth_path(P, n), ring(r, seg), caps=False), np.linalg.norm(np.diff(np.asarray(P, float), axis=0), axis=1).sum())
    for x in (-.105, -.035, .035, .105): out.append(heat([(x, .575, -.262), (x * .98, .545, -.292), (x * .90, .440, -.284), (x * .70, .300, -.262), (x * .46, .218, -.200), (x * .30, .200, -.090)], .0185, 14, .56, .82))
    d = CAN1 - CAN0; L = np.linalg.norm(d); d /= L; out.append(heat([(0, .200, -.105), (.004, .196, 0.), (.024, .196, .085), (.066, .212, .150), CAN0 - d * .052, CAN0 - d * .030], .0265, 22, .72, .96, 14)); out = [('trim', m, FRAME, False) for m in out]
    def skin(rows, name, seg=30, inward=False, group='trim'):
        m, mid = slant(CAN0, d, rows, seg, name); c = m.v[m.f].mean(1); n = np.cross(m.v[m.f[:, 1]] - m.v[m.f[:, 0]], m.v[m.f[:, 2]] - m.v[m.f[:, 0]]); ax = CAN0 + ((c - CAN0) @ d)[:, None] * d; m = m if ((n * (c - ax)).sum() > 0) != inward else m.flip(); out.append((group, dye(m, name), FRAME, False))
    e = L - .012; skin([(-.034, .0265, 0), (-.020, .0310, 0), (-.004, .0440, 0), (.006, .0490, 0)], 'titan', 24); skin([(.004, .0500, 0), (.006, .0512, 0), (.050, .0535, 0), (.110, .0545, .10), (.170, .0545, .20), (.216, .0545, .27)], 'carbonblack', 30, group='carbon')
    skin([(.2140, .0556, .27), (.2155, .0563, .27), (.2380, .0560, .42), (e - .020, .0545, .60), (e, .0515, .70)], 'titan'); m = out[-1][1]; q = m.v - CAN0; h = q @ d; q = q - h[:, None] * d; m.at['uv'] = region('tibrush', np.stack([np.abs(np.arctan2(q[:, 1], q[:, 0])) / math.pi, np.clip((h - .200) / (e + .038 - .200), 0, 1)], 1)); skin([(e, .0515, .70), (e + .0015, .0500, .70), (e - .001, .0480, .70)], 'rawalu'); skin([(e - .001, .0480, .70), (e - .030, .0440, .50), (e - .060, .0300, 0)], 'soot', inward=True); skin([(e - .058, .0300, 0), (e - .0585, .0010, 0)], 'hole', 16, inward=False)
    skin([(e - .058, .0245, 0), (e - .012, .0245, .45), (e - .0115, .0235, .45)], 'darkmetal', 18); skin([(e - .0115, .0235, .45), (e - .058, .0225, 0)], 'hole', 18, inward=True)
    skin([(.1540, .0550, .17), (.1540, .0572, .17), (.1700, .0572, .19), (.1700, .0550, .19)], 'rawalu'); skin([(.0100, .0520, 0), (.0100, .0533, 0), (.0170, .0536, 0), (.0170, .0520, 0)], 'rawalu')
    o = CAN0 + d * .162; w = np.array([0, .905, -.425]); top = o + w * .0565; q = np.array([.1500, .4270, .3780]); stay = dye(sweep(np.array([top - w * .006, top + w * .010, (q + top) / 2 + (.0, .004, 0), q]), np.array([(-.0030, -.0110), (.0030, -.0110), (.0030, .0110), (-.0030, .0110)]), up=(0, 0, 1)), 'rawalu'); out.append(('trim', join([stay, cap(q + (.002, 0, 0), (1, 0, 0), .0080, .0060, 'screw', 10)]), FRAME, False)); return out

# ------------------------------------------------------------------ rear end
BEAM = np.array([(.452, .236, .036), (.478, .300, .046), (.500, .405, .065), (.458, .475, .057), (.385, .590, .041), (.315, .690, .034),         # right: one deep beam, room for the silencer below
                 (.408, .236, .032), (.378, .390, .034), (.315, .690, .033), (.472, .226, .017), (.527, .300, .018), (.541, .400, .020), (.466, .515, .022), (.366, .640, .025)])      # left: beam and brace, the chain runs between and inside them
@njit
def _arm(x, y, z, T):
    """Swingarm: flat sides with wide chamfers, box with the pivot in front, tie in front of the wheel, eye for the shock."""
    X = abs(x)
    if x > 0: d, c = chain2(y, z, T, 0, 6, .020); xc = .110 + .012 * sst(.48, .57, z); h = .0130
    else: d, c = chain2(y, z, T, 6, 9, .020); e, c = chain2(y, z, T, 9, 14, .020); d = smin(d, e, .018); xc = .128; h = .0140
    w = abs(X - xc) - h; g = d; d = smax(d, w, .0010); d = smax(d, (g + w + .0075) * .7071, .0010)
    b = rbox(x, y - .438, z - .188, .096, .036, .082, .006); b = smin(b, smax(math.sqrt((y - .440) ** 2 + (z - .140) ** 2) - .0370, X - .1040, .003), .008); b = smin(b, rbox(x, y - .396, z - .305, .112, .025, .030, .006), .010)
    b = smin(b, rbox(x + .108, y - .4640, z - .228, .022, .0130, .022, .004), .004); b = smin(b, rbox(x - .100, y - .455, z - .235, .012, .030, .030, .004), .004); d = smin(d, b, .008); return smax(d, -rbox(x, y - .44, z - .215, .046, .2, .048, .010), .002)
def rear():
    o2 = lambda P, s=.02: outline(P, step=s); out = [('trim', field(_arm, (-.150, .270, .085), (.145, .575, .735), .0036, 7e-4, 'anod', BEAM, .10), ARM, False)]
    raw = slab(o2([(.416, .558, .006), (.300, .5175, .012), (.232, .488, .008), (.226, .458, .008), (.262, .432, .012), (.350, .436, .02), (.424, .440, .006), (.440, .474, .006), (.432, .536, .012)]), .1248, .0030, .0012, name='rawalu', tex='brush'); strip_ = slab(o2([(.222, .434, .005), (.300, .420, .02), (.400, .404, .02), (.482, .383, .004), (.470, .345, .004), (.395, .357, .02), (.300, .370, .02), (.222, .384, .005)]), .1434, .0025, .0010, name='rawalu', tex='brush').mirror()
    out.append(('trim', join([raw, strip_, *[cap((.1246, y, z), (1, 0, 0), .0042, .0028, 'screw', 8) for y, z in ((.532, .412), (.462, .412), (.480, .288))]]), ARM, False))
    wedge = o2([(.646, .322, .010), (.660, .3420, .012), (.704, .3460, .02), (.768, .3270, .004), (.774, .3150, .004), (.768, .3030, .004), (.704, .2840, .02), (.660, .2880, .012), (.646, .308, .010)], .015)
    for s, x in ((1, .1390), (-1, .1465)): q = join([slab(wedge, x, .0055, .0015, name='rawalu', tex='brush'), nut((x, RR, ZR), (1, 0, 0), .0165, .0125, 'rawalu', 'cast'), rod((x - .017, RR, .716), (x - .017, RR, .782), .0042, seg=8, name='steel'), rev((x - .017, RR, .762), (0, 0, 1), [(0, 0), (.0085, 0), (.0085, 0), (.0085, .007), (.0085, .007), (0, .007)], 6, 'steel')]); out.append(('trim', q if s > 0 else q.mirror(), ARM, False))
    out.append(('trim', rod((-.146, RR, ZR), (.138, RR, ZR), .0120, seg=12), ARM, False)); out.append(('trim', caliper(False), ARM, False)); out.append(('trim', slab(o2([(.664, .300, .008), (.655, .340, .012), (.668, .392, .008), (.690, .404, .01), (.752, .380, .008), (.748, .356, .012), (.716, .338, .01), (.708, .300, .008)]), .1088, .0048, .0010), ARM, False))
    out.append(('trim', join([pipe([(.116, .520, .240), (.116, .560, .325), (.112, .575, .405), (.112, .533, .470), (.110, .468, .555), (.107, .436, .625), (.102, .450, .680), (.101, .446, .716)], .0033, 24, 6, 'rubber'), *[rev((.112, y, z), dd, [(.0046, -.004), (.0062, -.004), (.0062, -.004), (.0062, .004), (.0062, .004), (.0046, .004)], 8, 'steel') for y, z, dd in ((.5700, .385, (0, .1, 1)), (.4900, .528, (0, -.65, .76)))]]), ARM, False))      # rear brake line on top of the arm
    # chain: closed line round both sprockets, a band with side plates
    c0, r0, c1, r1 = np.array([.052, .402]), .0330, np.array([ZR, RR]), .1030; D = c1 - c0; L = np.linalg.norm(D); t = math.atan2(D[1], D[0]); g = math.asin((r1 - r0) / L); A = [np.linspace(t + math.pi / 2 + g, t + math.pi * 1.5 - g, 14), np.linspace(t - math.pi / 2 - g, t + math.pi / 2 + g, 40)]; loop = np.r_[c0 + r0 * np.stack([np.cos(A[0]), np.sin(A[0])], 1), c1 + r1 * np.stack([np.cos(A[1]), np.sin(A[1])], 1)]; loop = np.r_[loop, loop[:1]]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(loop, axis=0), axis=1))]; n = int(round(s[-1] / .01588)); q = np.linspace(0, s[-1], n + 1); P = np.stack([np.interp(q, s, loop[:, k]) for k in (0, 1)], 1); xc = -.1045
    ms = [dye(sweep(np.stack([np.full(n + 1, xc), P[:, 1], P[:, 0]], 1), np.array([(-.0035, -.0040), (.0035, -.0040), (.0035, .0040), (-.0035, .0040)]), up=(1, 0, 0), caps=False), 'darkmetal')]; o8 = np.array([(-1, -.35), (-.75, -.95), (-.3, -.62), (.3, -.62), (.75, -.95), (1, -.35), (1, .35), (.75, .95), (.3, .62), (-.3, .62), (-.75, .95), (-1, .35)]) * (.0122, .0066); V, N_, F = [], [], []; k = 0
    for i in range(n):
        a, b = P[i], P[i + 1]; u = (b - a) / np.linalg.norm(b - a); w = np.array([-u[1], u[0]]); Q = (a + b) / 2 + o8[:, :1] * u + o8[:, 1:] * w; X_ = xc - (.0062 if i % 2 else .0048); V.append(np.stack([np.full(12, X_), Q[:, 1], Q[:, 0]], 1)); N_.append(np.tile([-1., 0, 0], (12, 1))); f = np.array([(0, 1, 2), (0, 2, 9), (0, 9, 11), (9, 10, 11), (2, 3, 8), (2, 8, 9), (3, 4, 5), (3, 5, 6), (3, 6, 8), (6, 7, 8)]); F.append((f if np.cross(V[-1][1] - V[-1][0], V[-1][2] - V[-1][0])[0] < 0 else f[:, ::-1]) + k); k += 12
    ms.append(dye(Mesh(np.concatenate(V), np.concatenate(F), np.concatenate(N_)), 'goldano')); out.append(('trim', join(ms), ARM, False))
    nt = 41; a = np.arange(nt * 4) * 2 * math.pi / (nt * 4); rr = np.tile([.0985, .1055, .1055, .0985], nt); win = lambda j: facet([(ZR + r * math.cos(j + g), RR + r * math.sin(j + g), .006) for r, g in ((.088, -.36), (.091, 0), (.088, .36), (.063, .26), (.063, -.26))])
    sp = slab(np.stack([ZR + rr * np.cos(a), RR + rr * np.sin(a)], 1), .1070, .0050, .0008, [win(i * math.pi / 3) for i in range(6)], 'rawalu', back=False).mirror(); out.append(('trim', join([sp, rev((-.099, RR, ZR), (1, 0, 0), [(0, 0), (.052, 0), (.052, 0), (.052, .010), (.044, .018), (.044, .045)], 24, 'gloss'), *[cap((-.1070, RR + .054 * math.sin(i * math.pi / 3 + .5), ZR + .054 * math.cos(i * math.pi / 3 + .5)), (-1, 0, 0), .0060, .0050, 'screw', 6) for i in range(6)]]), WR, False))
    # shock absorber, gold reservoir on the right, linkage below
    c = np.linspace(0, 1, 61); h = c * 6 * 2 * math.pi; a, b = np.array([0, .385, .238]), np.array([0, .650, .155]); M = frame(a, y=(1, 0, 0), x=b - a); Ls = np.linalg.norm(b - a); Q = np.stack([.040 + c * (Ls - .095), .0285 * np.cos(h), .0285 * np.sin(h)], 1) @ M[:3, :3].T + a
    can = rev((.046, .6030, .2620), (1, 0, 0), [(0, 0), (.0215, 0), (.0215, 0), (.0230, .002), (.0230, .036), (.0230, .036), (.0212, .037), (.0212, .040), (.0212, .040), (.0236, .041), (.0236, .054), (.0236, .054), (.0215, .057), (.0215, .057), (.0130, .057), (.0130, .057), (.0115, .053), (.0060, .053), (.0060, .053), (.0060, .058), (.0060, .058), (0, .058)], 18, 'goldano'); arm_ = join([slab(o2([(.270, .620, .008), (.300, .622, .008), (.322, .612, .006), (.322, .600, .006), (.300, .596, .010), (.276, .584, .008)]), .0920, .0120, .0020, name='goldano'), rev((.0880, .6060, .3130), (0, .1, 1), [(.0062, 0), (.0062, .012), (.0062, .012), (.0045, .014), (.0045, .020), (.0045, .020), (0, .020)], 8, 'goldano')])
    out.append(('trim', join([dye(sweep(Q, ring(.0054, 6), up=(.3, .2, 1)), 'yellow'), rod(a, b, .0150, seg=12, name='steel'), rev(a, b - a, [(0, .024), (.036, .024), (.036, .024), (.036, .034), (.036, .034), (0, .034)], 18, 'anod'), rev(b, a - b, [(0, .02), (.034, .02), (.034, .02), (.034, .052), (.034, .052), (0, .052)], 18, 'goldano'), can, arm_, pipe([(.040, .603, .262), (.020, .618, .240), (.010, .640, .200), (0, .640, .170)], .0055, 10, 7), rev((-.052, .6030, .2500), (-1, 0, 0), [(0, 0), (.0150, 0), (.0150, 0), (.0150, .012), (.0150, .012), (.0125, .014), (.0125, .014), (0, .014)], 16, 'redmetal')]), FRAME, False))
    rk = slab(o2([(.128, .334, .010), (.232, .366, .010), (.254, .392, .010), (.232, .412, .010), (.150, .374, .02)]), .0340, .0070, .0015); out.append(('trim', join([rk, rk.mirror(), cap((.0340, .3500, .1420), (1, 0, 0), .0085, .0060, 'screw', 10), cap((.0340, .3880, .2360), (1, 0, 0), .0085, .0060, 'screw', 10)]), FRAME, False)); return out
def rearsets():
    """Black plates with pegs, levers and small heel guards; rear brake cylinder with its reservoir on the right, shift rod on the left."""
    o2 = lambda P, s=.02: outline(P, step=s); q = facet([(.164, .521, .009), (.196, .525, .010), (.232, .495, .012), (.290, .488, .010), (.352, .487, .009), (.366, .471, .009), (.350, .449, .012), (.384, .438, .009), (.393, .420, .009), (.377, .407, .009), (.332, .421, .015), (.290, .393, .014), (.264, .386, .014), (.236, .395, .014), (.214, .418, .012), (.190, .414, .009), (.166, .422, .009), (.168, .446, .010), (.206, .455, .010), (.198, .490, .012), (.166, .498, .009)], 3)
    hl = [facet([(.222, .473, .006), (.262, .468, .006), (.248, .434, .006), (.226, .440, .006)]), facet([(.284, .472, .006), (.336, .472, .006), (.322, .444, .006), (.296, .436, .006)])]; at_ = [(.178, .509), (.178, .432)]; out = [('trim', join([slab(q, .1500, .0080, .0016, hl), *[cap((.1500, y, z), (1, 0, 0), .0078, .0060, 'screw', 10) for z, y in at_], *[rod((.120, y, z), (.143, y, z), .0085, seg=10, name='anod') for z, y in at_], cap((.1500, .4780, .3500), (1, 0, 0), .0060, .0045, 'screw', 8), cap((.1500, .4080, .2650), (1, 0, 0), .0130, .0030, 'cast', 12)]), FRAME, True)]
    k = [(0, 0), (.0100, 0), (.0100, 0), (.0135, .003), (.0135, .014), (.0135, .014), (.0100, .016), (.0100, .092), (.0100, .092), (.0128, .094), (.0128, .101), (.0128, .101), (0, .102)]; p = rev((.152, .410, .265), (1, 0, 0), k, 14, 'rawalu'); w = (p.v[:, 0] > .1675) & (p.v[:, 0] < .2445); a = np.arctan2(p.v[:, 1] - .410, p.v[:, 2] - .265) / (2 * math.pi) + .5; p.at['uv'][w] = region('knurl', np.stack([a, (p.v[:, 0] - .168) / .077], 1))[w]; out.append(('trim', p, FRAME, True))
    hg = plate(outline([(.326, .474, .006), (.332, .520, .009), (.350, .524, .009), (.360, .486, .008), (.352, .466, .006)], step=.014), .0030, lambda P: np.stack([.1535 + 0 * P[:, 0], P[:, 1], P[:, 0]], 1), .03, 2); out.append(('carbon', hg, FRAME, True))
    out.append(('trim', dye(sweep(smooth_path([(.160, .402, .258), (.166, .398, .215), (.172, .392, .165), (.186, .392, .128)], 10), np.array([(-.0035, -.008), (.0035, -.008), (.0035, .008), (-.0035, .008)])), 'rawalu'), FRAME, True)); out.append(('trim', rod((.180, .392, .126), (.222, .392, .126), .0072, seg=10, name='anod'), FRAME, True))
    mc = join([rev((.1420, .5040, .2020), (0, 0, 1), [(0, 0), (.0080, 0), (.0080, 0), (.0100, .003), (.0100, .020), (.0100, .020), (.0085, .021), (.0085, .052), (.0085, .052), (.0105, .053), (.0105, .066), (.0105, .066), (0, .066)], 14, 'rawalu'), rev((.1420, .5040, .2680), (0, 0, 1), [(.0078, 0), (.0092, .004), (.0074, .008), (.0092, .012), (.0074, .016), (.0092, .020), (.0074, .024), (.0085, .028), (.0085, .028), (0, .028)], 12, 'black'), rod((.142, .504, .294), (.142, .504, .328), .0036, seg=8), rev((.137, .504, .330), (1, 0, 0), [(0, 0), (.0072, 0), (.0072, 0), (.0072, .010), (.0072, .010), (0, .010)], 10, 'anod'), rev((.142, .513, .226), (0, 1, 0), [(.0055, 0), (.0055, .010), (.0055, .010), (0, .010)], 8, 'rawalu')])
    pot = join([rev((.1290, .5700, .2240), (0, 1, 0), [(0, 0), (.0125, 0), (.0125, 0), (.0150, .004), (.0150, .032), (.0150, .032), (0, .032)], 14, 'grey'), rev((.1290, .6020, .2240), (0, 1, 0), [(.0165, 0), (.0165, .008), (.0165, .008), (.0145, .010), (.0145, .010), (0, .010)], 14, 'black'), pipe([(.129, .571, .224), (.131, .552, .226), (.140, .538, .228), (.142, .522, .226)], .0050, 8, 7)]); out.append(('trim', join([mc, pot]), FRAME, False))
    link = slab(o2([(.158, .334, .012), (.176, .345, .012), (.208, .338, .02), (.280, .362, .03), (.328, .385, .006), (.336, .373, .006), (.290, .347, .03), (.216, .318, .02), (.190, .302, .014), (.164, .308, .014)]), .1330, .0090, .0020, name='rawalu'); out.append(('trim', join([link, cap((.1330, .3230, .1780), (1, 0, 0), .0095, .0050, 'cast', 12), rod((.126, .323, .178), (.075, .345, .140), .0120, seg=10, name='cast')]), FRAME, False))
    sh = join([rod((-.158, .376, .250), (-.150, .368, .118), .0044, seg=8, name='rawalu'), *[rev((-.146, y, z), (-1, 0, 0), [(0, 0), (.0078, 0), (.0078, 0), (.0078, .011), (.0078, .011), (0, .011)], 10, 'anod') for y, z in ((.377, .254), (.368, .114))], rod((-.1545, .3725, .196), (-.1522, .3700, .160), .0085, seg=10, name='anod'), slab(o2([(.106, .374, .006), (.120, .378, .006), (.116, .402, .006), (.104, .402, .006)]), .1430, .0060, .001).mirror(), rod((-.090, .392, .110), (-.143, .392, .110), .0070, seg=8, name='steel')]); out.append(('trim', sh, FRAME, False)); return out
