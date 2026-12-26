"""Everything on the bike that is not bodywork: wheels, brakes, fork, bars, frame, engine, exhaust, swingarm, chain, rear sets. Every function returns [(group, mesh, bone, mirrored too)]."""
from body import *
import trim
from scipy.interpolate import CubicSpline
trim.REG.update(steel=(512, 768, 512, 128), fins=(512, 896, 256, 128))            # drawn by js/car/bike.js on the free part of the sheet
RK = math.radians(24); AX = np.array([0, math.cos(RK), math.sin(RK)]); PIV = np.array([0, .420, .115]); GRIP = np.array([.285, .845, -.400]); BAR = np.array([.8743, -.1392, .4649]); FWD = np.array([.4696, 0, -.8829])
FRAME, FORK, LEG, WF, SF, ARM, WR, SR = range(8)
tube = lambda s, x=.105: np.array([x, RF + s * AX[1], ZF + s * AX[2]])            # fork leg, s metres above the axle
stem = lambda y: np.array([0, y, ZF - .098 + math.tan(RK) * y])
bar = lambda t: GRIP + BAR * t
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

# ------------------------------------------------------------------ wheels
def tyre(front, seg=72, lod=0):
    R_, half, Rc, zc = (RF, .060, .0650, ZF) if front else (RR, .0905, .0985, ZR); te = half * .955; crown = lambda x: R_ - Rc + np.sqrt(np.maximum(Rc ** 2 - x ** 2, 1e-9)); r0 = float(crown(te))
    side = CubicSpline([0, 1, 2, 3], [(r0, te), (r0 - .018, half), (.232, half * .95), (.2150, half * .82)])(np.linspace(0, 3, 4 if lod else 6)); x = np.linspace(-te, te, 5 if lod else 15); P = np.stack([crown(x), x], 1); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(side, axis=0), axis=1))]; out = []
    m = lathe(P, seg); m.at['uv'][:, 1] = .5 + .5 * (m.v[:, 0] + te) / (2 * te); out.append(m)
    for s in (1, -1): m = lathe(side if s > 0 else side[::-1] * [1, -1], seg); r = np.hypot(m.v[:, 1], m.v[:, 2]); m.at['uv'][:, 1] = np.interp(-r, -side[:, 0], l / l[-1] * .46); out.append(m)
    return join(out).xf(T4((0, R_, zc)))
@njit
def _rim(x, y, z, T):
    """Five Y shaped spokes, hub and inner band. T: rim radius, hub half width, spoke half thickness at hub and rim."""
    r = math.sqrt(y * y + z * z) + 1e-9; s = 6.283185307179586 / 5; a = math.atan2(z, y); a -= s * math.floor(a / s + .5); u = clamp((r - .04) / (T[0] - .055), 0., 1.); t = abs(r * math.sin(a)); f = max(u - .30, 0.) / .70; sp = .0400 * f * (1 - .18 * f); w = .0118 - .0052 * u
    hx = T[2] + (T[3] - T[2]) * u; q = abs(t - sp) - w; d = smax(q, abs(x) - hx, .007); g = smax(abs(t - sp) - w * .42, hx - .0035 - abs(x), .003); d = smax(d, -g, .003); d = smax(d, r - T[0] + .012, .002); hub = smax(r - .0385 - .010 * sst(T[1] * .4, T[1] * .75, abs(x)), abs(x) - T[1], .006); d = smin(d, hub, .014)
    band = smax(abs(r - T[0] + .0175) - .0052, abs(x) - T[3] - .008, .004); d = smin(d, band, .012); return smax(d, .0135 - r, .002)
def rim(front):
    zc, y0, W = (ZF, RF, .0505) if front else (ZR, RR, .0775); T = np.array([.2140, .046 if front else .062, .021 if front else .026, .0125]); M = T4((0, y0, zc)); f = field(_rim, (-.07, -.21, -.21), (.07, .21, .21), .0023, 1.0e-3, 'gold', T, .09)
    p = [(.2155, W - .006), (.2170, W), (.2110, W - .001), (.2080, W - .011), (.2025, W - .018), (.1968, W - .034)]; b = dye(lathe(p + [(r, -x) for r, x in p[::-1]], 48), 'gold'); return f.xf(M), b.xf(M)
def rim_blur(front):
    """Stand-in for the spokes at speed; cov = share of the angle they cover."""
    zc, y0 = (ZF, RF) if front else (ZR, RR); rr = np.array([.040, .055, .085, .11, .15, .19, .1975]); u = np.clip((rr - .04) / .159, 0, 1); f = np.maximum(u - .3, 0) / .7; w = (.0118 - .0052 * u) * np.where(f > .25, 4, 2 + 2 * np.clip(f / .25, 0, 1)); cov = np.clip(5 * w / (2 * math.pi * rr), 0, 1); cov[-2:] = (.6, 1.); out = []
    for s in (1, -1): m = lathe(np.stack([rr, s * ((.021 if front else .026) - .0100 * u)], 1)[::-s], 32); m.at['cov'] = np.interp(np.hypot(m.v[:, 1], m.v[:, 2]), rr, cov)[:, None]; out.append(m)
    return join(out).xf(T4((0, y0, zc)))
def arcs(prof, n, seg, reg, fu):
    """A disc made of n equal arcs, so that the drawing repeats without a seam."""
    a = 2 * math.pi / n; m = lathe(prof, seg, arc=a); m.at['uv'] = region(reg, np.stack([m.at['uv'][:, 0] * 2 * math.pi / a, fu(np.hypot(m.v[:, 1], m.v[:, 2]))], 1)); return join([m.xf(T4(rx=i * a)) for i in range(n)])
def disc(front):
    a, b, t, x, y0, zc = (.1200, .1600, .0025, .0725, RF, ZF) if front else (.0780, .1100, .0022, .1010, RR, ZR); m = arcs([(a, -t), (b, -t), (b, -t), (b, t), (b, t), (a, t), (a, t), (a, -t)], 6, 9 if front else 7, 'steel', lambda r: (r - a) / (b - a)); M = T4((x, y0, zc)); n = 10 if front else 6; c = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    hole = lambda k, r, l, w: np.stack([r * np.cos(k) + l * np.cos(q_) * -np.sin(k) + w * np.sin(q_) * np.cos(k), r * np.sin(k) + l * np.cos(q_) * np.cos(k) + w * np.sin(q_) * np.sin(k)], 1); q_ = np.linspace(0, 2 * math.pi, 13 if front else 9, endpoint=False); mid = (a + .040) / 2; o = a + .0045
    p = plate(np.stack([o * np.cos(c), o * np.sin(c)], 1), .0052, lambda P: np.stack([np.zeros(len(P)), P[:, 0], P[:, 1]], 1), .05, 1, holes=[hole(i * 2 * math.pi / n, mid, mid * math.pi / n * .62, (a - .040) * .30) for i in range(n)]); p = dye(p, 'black' if front else 'darkmetal'); pins = bolts([(.0030, a * math.cos(i * 2 * math.pi / n + .3), a * math.sin(i * 2 * math.pi / n + .3)) for i in range(n)], (1, 0, 0), .0065); return m.xf(M), join([p, pins]).xf(M)
@njit
def _cal(x, y, z, T):
    """Radial caliper: frame at the axle, disc plane x = 0, T: angle, disc radius, scale."""
    c, s = math.cos(T[0]), math.sin(T[0]); u = (y * s + z * c - T[1] + .024 * T[2]) / T[2]; v = (y * c - z * s) / T[2]; w = x / T[2]; u += .16 * v * v / .06; d = smax(smax(abs(u) - .0265, abs(v) - .0600 + .25 * abs(u), .010), abs(w) - .0385 + .10 * abs(v), .009)
    d = smax(d, -smax(abs(w) - .0062, u - .0150, .003), .002); d = smax(d, -smax(abs(w) - .0150, abs(v) - .0400, .004) if u < .022 else -1., .003)
    for k in (-1, 1): p = smax(math.sqrt((v - k * .0245) ** 2 + (u + .003) ** 2) - .0165, abs(w) - .0420, .004); d = smin(d, p, .004)
    q = smax(abs(u - .012) - .0045, abs(v) - .034, .002); return smax(d, -smax(q, .0345 - abs(w), .001), .002) * T[2]
def caliper(front):
    x, y0, zc, T, n = (.0725, RF, ZF, np.array([math.radians(33), .160, 1.]), 'alu') if front else (.1010, RR, ZR, np.array([math.radians(118), .110, .72]), 'darkmetal'); return field(_cal, (-.05, -.03, -.20) if not front else (-.05, -.03, .0), (.05, .20, .10) if not front else (.05, .19, .21), .0018, 1.1e-3, n, T, .06).xf(T4((x, y0, zc)))

# ------------------------------------------------------------------ fork, clamps, bars, controls
@njit
def _foot(x, y, z, T):
    """Fork bottom at the axle with the arm for the caliper; world frame."""
    ax, ay, az = .105, RF, ZF; c, s = T[0], T[1]; d = capsule(x, y, z, ax, ay + .006, az + .004, ax, ay + .115 * c, az + .115 * s, .0245, .0262); b = smax(math.sqrt((y - ay) ** 2 + (z - az) ** 2) - .0255, abs(x - .103) - .0235, .005); d = smin(d, b, .012)
    for k in (.050, .108): y1, z1 = ay + k * c, az + k * s; d = smin(d, capsule(x, y, z, ax, y1, z1, .0725 + .012, y1 + .026 * (1 if k > .08 else .2) + .004, z1 + .058, .0135, .0105), .010)
    q = math.sqrt((y - ay) ** 2 + (z - az) ** 2) - .0125; return smax(d, -smax(q, .120 - x, .001), .0015)
@njit
def _clamp(x, y, z, T):
    """Fork bridge in its own frame: y along the steering axis, z backwards. T: half thickness, pocket."""
    X = abs(x); a = math.sqrt(x * x + z * z) - .031; b = math.sqrt((X - .105) ** 2 + (z + .0325) ** 2) - .0385; t = clamp((X * .105 + z * -.0325) / (.105 ** 2 + .0325 ** 2), 0., 1.); w = math.sqrt((X - .105 * t) ** 2 + (z + .0325 * t) ** 2) - .0240; d = smin(smin(a, b, .02), w, .02); d = smax(d, abs(y) - T[0], .0030)
    t = clamp(t, .30, .62); p = math.sqrt((X - .105 * t) ** 2 + (z + .0325 * t) ** 2) - .0130; d = smax(d, -smax(p, T[0] - .0055 - y, .002), .002); sl = smax(abs(X - .105) - .0012, .0 - z, .001) if T[1] > 0 else 1.; return smax(d, -sl, .001)
@njit
def _clip(x, y, z, T):
    """Clip-on: ring round the fork tube, arm forwards to the bar (world frame)."""
    c, s = .9135, .4067; px, py, pz = x - .105, y - T[0], z - T[1]; h = py * c + pz * s; r = math.sqrt(px * px + (pz * c - py * s) ** 2); d = smax(r - .0370, abs(h) - .0150, .004); d = smin(d, capsule(x, y, z, .108, T[0] + .004, T[1] - .020, T[2], T[3], T[4], .0130, .0165), .012)
    return smax(d, -smax(abs(px) * .4 + abs(h - .0) * 0 + abs(px + .0) * .6 - .0014, -(pz * c - py * s) + .012, .001), .001)
@njit
def _master(x, y, z, T):
    """Radial brake or clutch master cylinder on the bar; frame: x along the bar outwards, y up, z back."""
    d = smax(math.sqrt(y * y + z * z) - .0185, abs(x) - .0110, .003); d = smin(d, capsule(x, y, z, -.004, .002, -.012, -.020, .004, -.058, .0120, .0135), .008); d = smin(d, capsule(x, y, z, -.004, .001, -.020, .022, 0., -.034, .0085, .0080), .008); return d
def controls():
    out = []; T = np.array([.8630, tube(.6165)[2], *(bar(-.150))]); c = field(_clip, (.055, .815, -.515), (.175, .905, -.375), .0019, 3.2e-4, 'black', T, .04); b = rod(bar(-.166), bar(.066), .0112, name='darkmetal'); pr = [(0, 0), (.0150, 0), (.0150, 0), (.0170, .003), (.0170, .008), (.0170, .008), (.0158, .0095)]; n = 10
    for i in range(n): q = .012 + i * .0107; pr += [(.0167, q), (.0155, q + .0062)]
    pr += [(.0170, .1190), (.0176, .1230), (.0176, .1230), (.0150, .1250), (.0150, .1250), (0, .1250)]; g = rev(bar(-.0625), BAR, pr, 14, 'rubber'); e = rev(bar(.0625), BAR, [(0, 0), (.0165, 0), (.0165, 0), (.0170, .010), (.0135, .022), (.0135, .022), (0, .023)], 16, 'alu')
    M = frame(bar(-.0980), x=BAR, z=-FWD, y=(0, 1, 0)); mc = field(_master, (-.05, -.03, -.09), (.04, .03, .03), .0017, 3e-4, 'black').xf(M); up = M[:3, 1]; pod = dye(box(.026, .036, .034, .006, 2).xf(M @ T4((.024, 0, -.002))), 'black')
    P = [bar(-.080) + FWD * .036, bar(-.066) + FWD * .046, bar(-.030) + FWD * .056, bar(.020) + FWD * .058, bar(.058) + FWD * .062, bar(.072) + FWD * .072]; k = np.linspace(0, 1, 16); lv = dye(sweep(smooth_path(P, 16), ring(1., 8), scale=np.stack([.0042 + .0012 * (k > .93), np.interp(k, [0, .2, .9, .95, 1], [.0095, .0082, .0066, .0072, .0035])], 1)), 'alu'); out += [('trim', m, FORK, True) for m in (c, b, g, e, mc, pod, lv)]
    o = M[:3, 3] + M[:3, 0] * -.020 + FWD * .058; pot = o + np.array([.004, .044, .010]); out.append(('trim', join([rev(pot, (0, 1, 0), [(0, -.014), (.0135, -.014), (.0135, -.014), (.0145, .012), (.0145, .012), (.0155, .012), (.0155, .012), (.0155, .019), (.0155, .019), (0, .0195)], 16, 'grey'), pipe([o, o + (0, .016, .0), pot - (0, .014, 0)], .0035, 6, 6)]), FORK, False))
    for s, P in ((1, [o + FWD * .012, o + (-.028, -.010, -.028), (.060, .790, -.530), (.062, .690, -.590), (.074, .590, -.612), (.080, .490, -.600), (.0725, .418, -.560)]), (-1, [o + FWD * .012, o + (-.040, .0, -.026), (.020, .800, -.535), (-.050, .715, -.580), (-.072, .610, -.612), (-.080, .500, -.602), (-.0725, .418, -.560)])):       # brake lines: they give way between fork and leg
        m = pipe(P, .0034, 24, 5, 'braid'); y = m.v[:, 1]; m.at['w'] = sst_(.66, .54, y)[:, None]; out.append(('trim', m, (FORK, LEG), False))
    return out
sst_ = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x) - a) / (b - a), 0, 1))
def fork():
    U = [(0, .322), (.0225, .322), (.0225, .322), (.0268, .326), (.0275, .334), (.0275, .372), (.0275, .372), (.0262, .378), (.0262, .43), (.0262, .50), (.0262, .56), (.0262, .61), (.0262, .652), (.0262, .652), (.0232, .657), (.0232, .657), (.0232, .664), (.0232, .664), (0, .664)]; o = tube(0); out = [('trim', rev(o, AX, U, 26, 'gold'), FORK, True), ('trim', rev(o, AX, [(0, .662), (.0170, .662), (.0170, .662), (.0170, .672), (.0170, .672), (.0100, .674), (.0100, .674), (.0085, .683), (.0085, .683), (0, .683)], 6, 'bluemetal'), FORK, True)]
    out.append(('trim', rev(o, AX, [(.0208, .095), (.0208, .118), (.0208, .135), (.0208, .19), (.0208, .25), (.0208, .295), (.0208, .316), (.0208, .335)], 22, 'steel'), LEG, True)); out.append(('trim', field(_foot, (.068, .262, -.725), (.145, .425, -.555), .0021, 5.5e-4, 'darkmetal', np.array([AX[1], AX[2]])), LEG, True)); out.append(('trim', caliper(True), LEG, True)); out.append(('trim', rod((-.128, RF, ZF), (.128, RF, ZF), .0120, seg=14, name='steel'), LEG, False)); out.append(('trim', rev((.112, RF, ZF), (1, 0, 0), [(0, 0), (.0155, 0), (.0155, 0), (.0155, .012), (.0155, .012), (0, .012)], 6, 'nut'), LEG, False))
    for y, t, p in ((.876, .0090, 1), (.668, .0150, 0)): out.append(('trim', field(_clamp, (-.16, -.03, -.09), (.16, .03, .05), .0024, 3.8e-4, 'alu' if p else 'black', np.array([t, p])).xf(frame(stem(y), x=(1, 0, 0), y=AX)), FORK, False))
    out.append(('trim', rev(stem(.876), AX, [(0, .009), (.0205, .009), (.0205, .009), (.0205, .021), (.0205, .021), (.013, .022), (.013, .022), (0, .018)], 6, 'nut'), FORK, False)); out.append(('trim', rod(stem(.66), stem(.86), .018, name='darkmetal'), FORK, False)); return out

# ------------------------------------------------------------------ frame, engine, cooling, exhaust
def spar():
    P = smooth_path([(.034, .782, -.392), (.086, .766, -.325), (.134, .720, -.205), (.154, .655, -.075), (.152, .580, .030), (.139, .495, .098), (.125, .415, .130), (.118, .345, .140)], 26); t = np.gradient(P, axis=0); up = np.stack([np.zeros(len(P)), t[:, 2], -t[:, 1]], 1); k = np.linspace(0, 1, len(P)); w = np.interp(k, [0, .15, .5, .8, 1], [.022, .0165, .0150, .0160, .013]); h = np.interp(k, [0, .12, .35, .6, .8, 1], [.058, .050, .040, .036, .040, .036])
    s = np.array([(1, -.78), (1, -.30), (.62, -.22), (.62, .22), (1, .30), (1, .78), (.80, 1), (-.80, 1), (-1, .80), (-1, -.80), (-.80, -1), (.80, -1)]); m = sweep(P, s, up, scale=np.stack([w, h], 1)); return m          # an outer face with a pressed groove
def frame_():
    m = spar(); m = dye(creased(m), 'alu'); head = rev(stem(.690), AX, [(0, 0), (.034, 0), (.034, 0), (.0365, .004), (.0365, .020), (.0330, .028), (.0330, .150), (.0365, .158), (.0365, .172), (.034, .176), (.034, .176), (0, .176)], 24, 'alu'); out = [('trim', m, FRAME, True), ('trim', head, FRAME, False)]
    q = outline([(.075, .505, .02), (.150, .520, .02), (.185, .455, .02), (.190, .375, .02), (.165, .300, .02), (.118, .285, .02), (.098, .345, .03), (.088, .420, .03)], step=.02); pl = plate(q, .016, lambda P: np.stack([np.full(len(P), .1235), P[:, 1], P[:, 0]], 1), .04, 2, holes=[ring(.014, 14) + (.142, .345)]); out.append(('trim', dye(pl, 'alu'), FRAME, True)); out.append(('trim', rev((.126, *PIV[1:]), (1, 0, 0), [(0, 0), (.0195, 0), (.0195, 0), (.0195, .014), (.0195, .014), (.012, .015), (.012, .015), (0, .012)], 8, 'steel'), FRAME, True))
    for a, b, r in (((.108, .690, .060), (.092, .772, .420), .0105), ((.116, .540, .125), (.092, .768, .400), .0095)): out.append(('trim', rod(a, b, r, seg=10, name='darkmetal'), FRAME, True))
    out.append(('trim', rod((-.118, .70, .02), (.118, .70, .02), .013, name='alu'), FRAME, False)); out.append(('trim', dye(box(.17, .115, .36, .02, 1).xf(T4((0, .655, -.105), rx=-.06)), 'interior'), FRAME, False)); out.append(('trim', dye(box(.17, .10, .26, .02, 1).xf(T4((0, .715, .285), rx=-.10)), 'interior'), FRAME, False)); return out
def creased(m, deg=38):
    from coarse import creased as cr
    N = cr(m.v, m.f, deg); return Mesh(m.v[m.f.ravel()], np.arange(3 * len(m.f)).reshape(-1, 3), N, uv=m.at['uv'][m.f.ravel()])
@njit
def _engine(x, y, z, T):
    d = rbox(x, y - .372, z + .070, .126, .092, .165, .030); c, s = .906, .423; a, b = y - .560, z + .185; u, v = a * c - b * s, a * s + b * c; d = smin(d, rbox(x, u, v, .172, .120, .072, .014), .030); d = smin(d, rbox(x, u - .125, v, .180, .026, .080, .016), .006)
    for k in range(5): q = smax(abs(u + .055 - .021 * k) - .0045, max(abs(x) - .1755, abs(v) - .0755), .002); d = smin(d, q, .003)
    d = smin(d, rbox(x, y - .255, z + .060, .072, .052, .115, .025), .03); d = smin(d, rbox(x, y - .435, z - .062, .120, .075, .070, .025), .03)
    r = math.sqrt((y - .352) ** 2 + (z + .005) ** 2); q = smax(r - .0830, abs(x - .126) - .0260, .008); q = smax(q, -smax(r - .052, .1475 - x, .002), .003); d = smin(d, q, .008)      # clutch cover, right
    r = math.sqrt((y - .372) ** 2 + (z + .150) ** 2); d = smin(d, smax(r - .0700, abs(x + .124) - .0300, .012), .008); r = math.sqrt((y - .400) ** 2 + (z - .045) ** 2); d = smin(d, smax(r - .052, abs(x + .108) - .0180, .008), .010)   # generator and sprocket cover, left
    r = math.sqrt((y - .318) ** 2 + (z + .165) ** 2); return smin(d, smax(r - .036, abs(x - .124) - .028, .008), .008)
def engine():
    m = field(_engine, (-.20, .19, -.31), (.20, .72, .15), .0042, 1.2e-3, 'darkmetal', maxlen=.11); c = m.v[m.f].mean(1); k = np.where(((np.hypot(c[:, 1] - .352, c[:, 2] + .005) < .0835) & (c[:, 0] > .127)) | ((np.hypot(c[:, 1] - .372, c[:, 2] + .150) < .0705) & (c[:, 0] < -.127)), 1, 0); m, _ = split_by(m, k); vk = np.zeros(len(m.v)); vk[m.f] = k[:, None]; m.at['uv'] = np.where(vk[:, None] > 0, sw('magnesium'), sw('darkmetal')); out = [('trim', m, FRAME, False)]
    a = np.arange(8) * math.pi / 4; out.append(('trim', bolts([(.1525, .352 + .0705 * math.sin(t), -.005 + .0705 * math.cos(t)) for t in a], (1, 0, 0)), FRAME, False)); out.append(('trim', bolts([(-.1545, .372 + .050 * math.sin(t), -.150 + .050 * math.cos(t)) for t in a[::2] + .4], (-1, 0, 0)), FRAME, False)); return out
def radiator():
    n, k = 13, 2; x = np.linspace(-.150, .150, n); out = []; f = lambda X, v, o: np.stack([X, .365 + .300 * v, -.3180 - .038 * v + .9 * X * X * .8 - o], -1); G_x, V_ = np.meshgrid(x, np.linspace(0, 1, k), indexing='ij'); uv = np.stack([(G_x + .15) / .30, V_], -1)
    for o, fl in ((.014, False), (-.014, True)): g = grid(f(G_x, V_, o), uv=region('rad', uv.reshape(-1, 2)).reshape(n, k, 2)); g = g.flip() if (g.n[:, 2].mean() < 0) == fl else g; out.append(g)
    for v in (0, 1): out.append(dye(sweep(f(x, np.full(n, float(v)), 0.), superring(.0185, .0130, 12, 5)), 'alu' if v else 'black'))
    for s in (-1, 1): out.append(dye(sweep(f(np.full(2, s * .152), np.array([0., 1.]), 0.), superring(.0090, .0170, 10, 5), up=(0, 0, 1)), 'black'))
    h = pipe([(.135, .655, -.335), (.152, .640, -.290), (.150, .560, -.230), (.138, .440, -.200), (.128, .335, -.170)], .0150, 16, 9); return [('trim', join(out + [h]), FRAME, False)]
def exhaust():
    out = []; heat = lambda P, r, n, u0, u1, seg=10: (lambda m, L: (m.at.__setitem__('uv', region('heat', np.stack([u0 + (u1 - u0) * np.clip(m.at['uv'][:, 0] / L, 0, 1), np.full(len(m.v), .5)], 1))), m)[1])(sweep(smooth_path(P, n), ring(r, seg), caps=False), np.linalg.norm(np.diff(np.asarray(P, float), axis=0), axis=1).sum())
    for x in (-.126, -.043, .043, .126): out.append(heat([(x, .575, -.262), (x * .98, .545, -.292), (x * .86, .440, -.284), (x * .62, .300, -.262), (x * .40, .222, -.200), (x * .26, .205, -.090)], .0190, 14, .06, .55))
    out.append(heat([(.0, .206, -.105), (.004, .204, .0), (.030, .202, .120), (.090, .222, .215), (.140, .275, .300), (.162, .350, .390), (.1700, .404, .470)], .0275, 24, .30, 1., 14)); o, e = np.array([.1700, .4040, .4680]), np.array([.1865, .5440, .8150]); d = e - o; L = np.linalg.norm(d); d /= L; S = []
    for q, a, b in ((0, .0300, .0300), (.03, .0320, .0330), (.16, .0480, .0540), (.24, .0500, .0570), (.90, .0520, .0600), (.92, .0520, .0600)): x = np.cross([0, 1, 0], d); x /= np.linalg.norm(x); y = np.cross(d, x); s = superring(a, b, 26, 2.5); S.append(o + d * (q * L) + x * s[:, :1] + y * s[:, 1:])
    can = dye(loft(S, caps=(False, False)), 'titanium'); E = [S[-1] + d * k + (S[-1].mean(0) - S[-1]) * f for k, f in ((0, -.028), (.001, -.040), (.018, -.040), (.026, -.010), (.0285, .10), (.0285, .44))]; cap = dye(loft(E, caps=(False, False)), 'carbonblack'); hole = S[-1].mean(0) + d * .0285; inn = rev(hole - d * .055, d, [(.0245, 0), (.0245, .058), (.0245, .058), (.0275, .0605), (.0290, .058), (.0290, .0)][::-1], 20, 'soot'); inn = join([inn.flip() if False else inn, rev(hole - d * .054, d, [(.0246, 0), (0, .0)], 20, 'hole')])
    strap = dye(sweep(np.r_[S[4], S[4][:1]] * 1. - d * .075, np.array([(-.0016, -.010), (.0016, -.010), (.0016, .010), (-.0016, .010)]), up=d, caps=False), 'black'); hang_ = rod(S[4].mean(0) - d * .075 + (-.030, .052, 0), (.088, .800, .455), .0065, seg=8, name='darkmetal'); return [('trim', m, FRAME, False) for m in (*out, can, cap, inn, strap, hang_)]

# ------------------------------------------------------------------ rear end
@njit
def _arm(x, y, z, T):
    """Swingarm: two beams with an upper brace each, joined in front of the wheel."""
    X = abs(x); q = clamp((z - .115) / (ZR - .115), 0., 1.08); yc = .420 - .105 * q + .018 * math.sin(3.1 * min(q, 1.)); xc = .104 + .022 * sst(.10, .50, q); h = .034 - .010 * q; a = smax(smax(abs(X - xc) - .0130, abs(y - yc) - h, .005), max(.115 - z, z - ZR - .050), .008); d = a
    b = smax(smax(abs(X - xc) - .0100, abs(y - yc - .085 * math.exp(-((q - .42) / .24) ** 2)) - .0125, .005), abs(z - .400) - .185, .010); d = smin(d, b, .016); c = rbox(x, y - .420, z - .262, .112, .030, .040, .015); d = smin(d, c, .022); p = smax(math.sqrt((y - .420) ** 2 + (z - .115) ** 2) - .034, X - .117, .005); d = smin(d, p, .012)
    e = rbox(X - .126, y - RR, z - ZR - .004, .0165, .0290, .048, .006); d = smin(d, e, .008); s = smax(abs(y - RR) - .0110, abs(z - ZR) - .030, .008); return smax(d, -smax(s, .1395 - X, .001), .001)
def rear():
    out = [('trim', field(_arm, (-.16, .25, .06), (.16, .53, .76), .0036, 5.5e-4, 'alu', maxlen=.09), ARM, False), ('trim', rod((-.146, RR, ZR), (.146, RR, ZR), .0120, seg=14), ARM, False), ('trim', join([rev((s * .140, RR, ZR), (s, 0, 0), [(0, 0), (.0175, 0), (.0175, 0), (.0175, .012), (.0175, .012), (0, .013)], 6, 'nut') for s in (-1, 1)]), ARM, False)]; out.append(('trim', caliper(False), ARM, False)); out.append(('trim', rev((.135, .435, .640), (0, 0, 1), [(0, 0), (.004, 0), (.004, .0), (.004, .001), (0, .001)], 6, 'steel'), ARM, False))
    # chain: closed line round both sprockets, a band with side plates
    c0, r0, c1, r1 = np.array([.048, .402]), .0330, np.array([ZR, RR]), .1030; D = c1 - c0; L = np.linalg.norm(D); t = math.atan2(D[1], D[0]); g = math.asin((r1 - r0) / L); A = [np.linspace(t + math.pi / 2 + g, t + math.pi * 1.5 - g, 14), np.linspace(t - math.pi / 2 - g, t + math.pi / 2 + g, 40)]; loop = np.r_[c0 + r0 * np.stack([np.cos(A[0]), np.sin(A[0])], 1), c1 + r1 * np.stack([np.cos(A[1]), np.sin(A[1])], 1)]; loop = np.r_[loop, loop[:1]]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(loop, axis=0), axis=1))]; n = int(round(s[-1] / .01588)); q = np.linspace(0, s[-1], n + 1); P = np.stack([np.interp(q, s, loop[:, k]) for k in (0, 1)], 1); xc = -.1045; ms = [dye(sweep(np.stack([np.full(n + 1, xc), P[:, 1], P[:, 0]], 1), np.array([(-.0035, -.0040), (.0035, -.0040), (.0035, .0040), (-.0035, .0040)]), up=(1, 0, 0), caps=False), 'black')]; o8 = np.array([(-1, -.35), (-.75, -.95), (-.3, -.62), (.3, -.62), (.75, -.95), (1, -.35), (1, .35), (.75, .95), (.3, .62), (-.3, .62), (-.75, .95), (-1, .35)]) * (.0122, .0062); V, N_, F = [], [], []; k = 0
    for i in range(n):
        a, b = P[i], P[i + 1]; u = (b - a) / np.linalg.norm(b - a); w = np.array([-u[1], u[0]]); Q = (a + b) / 2 + o8[:, :1] * u + o8[:, 1:] * w
        for sg in (-1,): X_ = xc + sg * (.0062 if i % 2 else .0048); V.append(np.stack([np.full(12, X_), Q[:, 1], Q[:, 0]], 1)); N_.append(np.tile([sg, 0, 0.], (12, 1))); f = np.array([(0, 1, 2), (0, 2, 9), (0, 9, 11), (9, 10, 11), (2, 3, 8), (2, 8, 9), (3, 4, 5), (3, 5, 6), (3, 6, 8), (6, 7, 8)]); F.append((f if np.cross(V[-1][1] - V[-1][0], V[-1][2] - V[-1][0])[0] * sg > 0 else f[:, ::-1]) + k); k += 12
    ms.append(dye(Mesh(np.concatenate(V), np.concatenate(F), np.concatenate(N_)), 'gold')); out.append(('trim', join(ms), ARM, False))
    nt = 41; a = np.arange(nt * 4) * 2 * math.pi / (nt * 4); rr = np.tile([.0985, .1055, .1055, .0985], nt); sp = plate(np.stack([rr * np.cos(a), rr * np.sin(a)], 1), .0060, lambda P: np.stack([np.full(len(P), xc), P[:, 0] + RR, P[:, 1] + ZR], 1), .035, 1, holes=[ring(.0165, 12) + (.071 * math.cos(i * math.pi / 3), .071 * math.sin(i * math.pi / 3)) for i in range(6)]); out.append(('trim', dye(sp, 'alu'), WR, False)); out.append(('trim', rev((-.099, RR, ZR), (1, 0, 0), [(0, 0), (.050, 0), (.050, 0), (.050, .012), (.044, .020), (.044, .045)], 24, 'darkmetal'), WR, False))
    # shock absorber with a yellow spring
    c = np.linspace(0, 1, 61); h = c * 6 * 2 * math.pi; a, b = np.array([0, .405, .235]), np.array([0, .640, .165]); M = frame(a, y=(1, 0, 0), x=b - a); Ls = np.linalg.norm(b - a); Q = np.stack([.035 + c * (Ls - .08), .0295 * np.cos(h), .0295 * np.sin(h)], 1) @ M[:3, :3].T + a; out.append(('trim', join([dye(sweep(Q, ring(.0052, 5), up=(.3, .2, 1)), 'yellow'), rod(a, b, .0150, seg=12, name='steel'), rev(a, b - a, [(0, .02), (.036, .02), (.036, .02), (.036, .030), (.036, .030), (0, .030)], 18, 'black'), rev(b, a - b, [(0, .02), (.036, .02), (.036, .02), (.036, .040), (.036, .040), (0, .040)], 18, 'gold')]), FRAME, False)); return out
def rearsets():
    q = outline([(.135, .500, .012), (.190, .530, .015), (.262, .455, .02), (.292, .418, .012), (.285, .388, .012), (.240, .388, .015), (.196, .420, .02), (.150, .462, .012)], step=.016); hl = [outline([(.180, .470, .008), (.205, .492, .008), (.240, .450, .008), (.215, .432, .008)], step=.012)]; pl = plate(q, .008, lambda P: np.stack([np.full(len(P), .1480), P[:, 1], P[:, 0]], 1), .03, 2, holes=hl); out = [('trim', dye(pl, 'black'), FRAME, True)]
    k = [(0, 0), (.0100, 0), (.0100, 0), (.0135, .003), (.0135, .014), (.0135, .014), (.0100, .016), (.0100, .092), (.0100, .092), (.0128, .094), (.0128, .101), (.0128, .101), (0, .102)]; p = rev((.152, .410, .265), (1, 0, 0), k, 14, 'alu'); w = (p.v[:, 0] > .1675) & (p.v[:, 0] < .2445); a = np.arctan2(p.v[:, 1] - .410, p.v[:, 2] - .265) / (2 * math.pi) + .5; p.at['uv'][w] = region('knurl', np.stack([a, (p.v[:, 0] - .168) / .077], 1))[w]; out.append(('trim', p, FRAME, True))
    g = outline([(.288, .398, .015), (.262, .470, .03), (.296, .545, .03), (.350, .528, .04), (.366, .450, .06), (.348, .392, .02)], step=.014); hg = plate(g, .0030, lambda P: np.stack([.1560 - .35 * np.maximum(P[:, 0] - .30, 0) ** 1.0 * .3, P[:, 1], P[:, 0]], 1), .02, 2); out.append(('carbon', hg, FRAME, True))
    out.append(('trim', dye(sweep(smooth_path([(.160, .402, .258), (.166, .398, .215), (.172, .392, .165), (.186, .392, .128)], 10), np.array([(-.0035, -.008), (.0035, -.008), (.0035, .008), (-.0035, .008)])), 'alu'), FRAME, True)); out.append(('trim', rod((.180, .392, .126), (.222, .392, .126), .0072, seg=10, name='black'), FRAME, True)); return out
def dash():
    """Housing and screen under the bubble, facing the rider's eyes. The screen carries uv 0..1."""
    c = np.array([0, .9490, -.5830]); n = np.array([0, 1.13, -.32]) - c; n /= np.linalg.norm(n); M = frame(c, z=n, y=(0, 1, 0)); w, h = .146, .0800; bx = dye(box(w + .014, h + .014, .022, .006, 2).xf(M @ T4((0, 0, -.0125))), 'black'); q = np.array([(-w / 2, -h / 2, .0004), (w / 2, -h / 2, .0004), (w / 2, h / 2, .0004), (-w / 2, h / 2, .0004)]); scr = Mesh(q, [[0, 1, 2], [0, 2, 3]], np.tile([0, 0, 1.], (4, 1)), uv=[[0, 0], [1, 0], [1, 1], [0, 1]]).xf(M)
    cap = rev((0, .8853, -.205), (0, 1, .02), [(0, .0012), (.0365, .0012), (.0365, .0012), (.0365, .0002)][::1], 30, 'darkmetal'); a = np.arange(6) * math.pi / 3 + .26; cap = join([dye(lathe([(.0370, 0), (.0370, .0030), (.0370, .0030), (.0355, .0042), (.0215, .0042), (.0215, .0042), (.0205, .0030), (.0205, .0030), (0, .0030)], 36, axis='x').xf(frame((0, .8830, -.205), x=(0, 1, .02), y=(0, 0, 1))), 'black'), bolts([(.0288 * math.cos(t), .8872 - .0288 * math.sin(t) * .02, -.205 + .0288 * math.sin(t)) for t in a], (0, 1, .02), .0042)])
    lamp = dye(box(.066, .0180, .006, .003, 1).xf(T4((0, .9740, .8960), rx=.33)), 'lens'); lamp.at['glow'] = np.full((len(lamp.v), 1), 5.); w_, lip = intake(); bx = join([bx, dye(box(.150, .062, .004, .001, 1).xf(T4((0, .792, -.668))), 'hole'), dye(w_, 'interior'), dye(lip, 'black'), dye(box(.292, .150, .004, .001, 1).xf(T4((0, .790, -.594))), 'interior')]); return [('trim', bx, FRAME, False), ('screen', scr, FRAME, False), ('trim', cap, FRAME, False), ('trim', lamp, FRAME, False)]
