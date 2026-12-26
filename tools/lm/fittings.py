"""Everything of the Le Mans car that is not skin, glass or wheel: ducts, lamps, floor, sills, diffuser, tail with gearbox, wing, mirrors, small parts.
parts() -> [(group, mesh, bone, glow slot, both sides)]; right half where both = True. Frame of the car."""
from body import *
INT, HOLE = 'interior', 'hole'
def dye(m, n): m.set('uv', sw(n)); return m
def tint(m, c): m = Mesh(m.v, m.f, m.n); m.set('ci', float(CL.PAL[c])); m.set('pl', 1.); m.set('uv', [.9999, .0001]); return m
def slab(sx, sy, sz, M=None):
    """Plain box with flat faces (12 triangles)."""
    V, F, N = [], [], []; h = np.array([sx, sy, sz]) / 2
    for a in range(3):
        for s in (-1, 1):
            u, v = (a + 1) % 3, (a + 2) % 3; q = np.zeros((4, 3)); q[:, a] = s * h[a]; q[:, u] = np.array([-1, 1, 1, -1]) * h[u]; q[:, v] = np.array([-1, -1, 1, 1]) * h[v]; n = np.zeros(3); n[a] = s; k = len(V) * 4; V.append(q); N.append(np.tile(n, (4, 1))); F += [[k, k + 1, k + 2], [k, k + 2, k + 3]] if s > 0 else [[k, k + 2, k + 1], [k, k + 3, k + 2]]
    m = Mesh(np.concatenate(V), F, np.concatenate(N)); return m if M is None else m.xf(M)
def quad(a, b, c, d, reg=None):
    """Flat face a, b, c, d (counter-clockwise seen from its front)."""
    P = np.array([a, b, c, d], float); n = np.cross(P[1] - P[0], P[2] - P[0]); n /= np.linalg.norm(n); m = Mesh(P, [[0, 1, 2], [0, 2, 3]], np.tile(n, (4, 1)))
    if reg: m.set('uv', region(reg, np.array([(0, 0), (1, 0), (1, 1), (0, 1.)])))
    return m
def tube(P, r, seg=10, n=None, caps=False): P = np.array(P, float); P = smooth_path(P, n) if n else P; d = P[-1] - P[0]; return sweep(P, ring(r, seg), up=(0, 0, 1) if abs(d[2]) < .8 * np.linalg.norm(d) else (0, 1, 0), caps=caps)
def front_z(x, y): z = np.linspace(-2.40, -1.2, 2401); d = SH.BODY.pts(np.stack([0 * z + x, 0 * z + y, z], 1), TAB); return z[np.nonzero(d < 0)[0][0]]
def top_y(x, z): y = np.linspace(1.05, .3, 1501); d = SH.BODY.pts(np.stack([0 * y + x, y, 0 * y + z], 1), TAB); return y[np.nonzero(d < 0)[0][0]]
def side_at(y, z): x = np.linspace(1.05, .3, 1501); d = SH.BODY.pts(np.stack([x, 0 * x + y, 0 * x + z], 1), TAB); return x[np.nonzero(d < 0)[0][0]]
def normal(p): n = grad(SH.BODY, TAB, np.array([p], float), 5e-4)[0]; return n / np.linalg.norm(n)
def patch(p, n, r, reg='screw', u=None, k=8): return CL.patch(np.array(p, float), np.array(n, float), r, reg, u, k)

# ------------------------------------------------------------------ dark ducts behind the openings of the skin
def ducts(fast):
    out = []
    for name, O, lo, hi, depth, back in POCKETS:
        d = dense(SH.BODY, lo, hi, .010 if fast else .0062, [O]); V, A = simplify(d.v, d.f, d.n, 0, 9e-4, .12, 8., sym=True)[:2]; m = field_normals(SH.BODY, TAB, V, A, True); q = Mesh(m.v, m.f, np.tile([0, 0, -1.], (len(m.v), 1))) if name == 'lamp' else m; w = strip(q, depth); w = Mesh(w.v, w.f[:, ::-1], -w.n); f = Mesh(m.v - q.n * depth, m.f, m.n)       # the walls of the lamp bucket run straight back
        if back in ('mesh', 'rad'): lo_, hi_ = f.v.min(0), f.v.max(0); a = (f.v[:, 0] - lo_[0]) / (hi_[0] - lo_[0]); b = (f.v[:, 1] - lo_[1]) / (hi_[1] - lo_[1]); f.set('uv', region(back, np.stack([a, b], 1)))
        else: dye(f, back)
        out += [('trim', dye(w, 'satin' if name == 'lamp' else INT), 0, 0, True), ('trim', f, 0, 0, True)]
    return out
# ------------------------------------------------------------------ lamps
def head_lamps():
    out = []
    for x, y, r in ((.618, .409, .062), (.774, .436, .066)):
        o = np.array([x, y, front_z(x, y) + .088]); M = frame(o, x=(0, .10, -1), y=(0, 1, 0)); a = r - .004
        q = np.linspace(a, .009, 9); bowl = [(x_, -.046 + .041 * (x_ / a) ** 2) for x_ in q]       # paraboloid: the light sits in its focus
        L = [('trim', dye(lathe([(r + .010, -.040), (r + .010, .002), (r + .007, .007), (r + .002, .007), (a, .002), (a, -.006)], 30), 'satin'), 0), ('trim', dye(lathe(bowl, 30), 'chrome'), 6), ('trim', dye(lathe([(.0078, -.046), (.0078, -.028), (.0060, -.0235), (.0030, -.0215), (0, -.021)], 12), 'chrome'), 8), ('clear', lathe([(a, .000), (a * .8, .0035), (a * .5, .0062), (0, .0075)], 24), 0)]
        for g, m, t in L:
            if g == 'clear': m.at = dict(uv=np.tile([0., 2.], (len(m.v), 1)))
            out.append((g, m.xf(M), 0, t, True))
    return out
def cover_screws():
    """Small screws that hold the lamp covers, in the black band round them."""
    o = np.asarray(outline([(.532, .358, .035), (.536, .430, .045), (.640, .506, .070), (.795, .548, .070), (.893, .490, .050), (.905, .396, .040), (.820, .338, .040), (.610, .322, .045)], .03, .004))[:, :2]; c = o.mean(0); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[o, o[:1]], axis=0), axis=1))]; out = []
    for u in (np.arange(11) + .5) / 11 * s[-1]:
        i = min(np.searchsorted(s, u), len(o) - 1); p = o[i]; t = o[(i + 2) % len(o)] - o[i - 2]; t /= np.linalg.norm(t); n = np.array([t[1], -t[0]]); n = n if n @ (p - c) > 0 else -n; p = p + n * .0062; q = np.array([p[0], p[1], front_z(*p)]); N = normal(q); out.append(patch(q + N * .0004, N, .0034, k=8))
    return [('trim', join(out), 0, 0, True)]
def cowl():
    """Rubber lip at the foot of the windscreen: hides the bonnet where the driver would look along it."""
    x = np.linspace(-.52, .52, 41); P = []
    for q in x:
        z = np.arange(-1.16, -.60, .002); p = np.array([(abs(q), top_y(abs(q), k), k) for k in z]); i = np.nonzero(windows(p) + .013 > .0045)[0][0]; P.append((q, p[i, 1], p[i, 2]))
    P = np.array(P); P[1:-1, 1:] = (P[:-2, 1:] + 2 * P[1:-1, 1:] + P[2:, 1:]) / 4; N = np.array([normal((abs(p[0]), p[1], p[2])) * (1 if p[0] >= 0 else -1, 1, 1) for p in P]); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; b = np.cross(t, N); b *= np.sign(b[:, 2:3]); h = np.clip((.52 - np.abs(x)) / .10, 0, 1)[:, None] ** .6
    prof = [(-.0055, -.0030), (-.0040, .0050), (-.0012, .0088), (.0016, .0086), (.0060, -.0030)]; R_ = np.stack([P + b * u + N * (np.where(h > 0, v * h, -.003) if v > 0 else v) for u, v in prof], 1); m = grid(R_); m = m if (m.n * np.array([0, 1, 0])).sum(1).mean() > 0 else m.flip(); return [('trim', dye(m, 'satin'), 0, 0, False)]
def tail_z(y): return 2.2305 - .22 * (.66 - y)
def tail_lamps():
    out = []
    for i, (x, y) in enumerate(((.650, .588), (.806, .600))):
        M = frame((x, y, tail_z(y) - .034), x=(0, -.139, .990), y=(0, .990, .139)); r = .054; out.append(('trim', dye(lathe([(r + .008, -.010), (r + .008, .012), (r + .005, .017), (r + .001, .017), (r - .001, .010)], 28), 'satin').xf(M), 0, 0, True))
        out.append(('trim', dye(lathe([(r, .009), (r * .88, .012), (r * .86, .0095), (r * .66, .0125), (r * .64, .010), (r * .44, .013), (r * .42, .0105), (r * .20, .0135), (0, .0138)], 28), 'lens').xf(M), 0, 9 if i == 0 else 7, True))
    c = (0, .449, 2.204); out.append(('trim', dye(slab(.128, .064, .030, T4(c)), 'black'), 0, 0, False)); out.append(('trim', quad((-.058, .422, 2.2214), (.058, .422, 2.2214), (.058, .476, 2.2214), (-.058, .476, 2.2214), 'gear'), 0, 5, False)); return out
def vanes():
    out = []
    for X_ in (0, .13, .26): z = -1.470 + .30 * X_ * X_; y = top_y(X_, z); out.append(('trim', dye(slab(.0045, .060, .235, T4((X_, y - .046, z + .015), rx=math.radians(-13))), 'satin'), 0, 0, X_ > 0))
    return out
# ------------------------------------------------------------------ floor with splitter, sills, diffuser
def flat(pts, y, t, r=.02, step=.30, edge=3): return plate(outline(pts, r, .08), t, lambda Q: np.stack([Q[:, 0], np.full(len(Q), y), Q[:, 1]], 1), step, edge)
def floor():
    a = [(0, -2.311, 0), (.30, -2.306, .3), (.62, -2.278, .3), (.86, -2.205, .2), (.958, -2.09, .12), (.990, -1.90, .1), (.994, -1.702, .01), (.500, -1.702, .02), (.500, -.958, .02), (.945, -.958, .01), (.940, 0, .3), (.955, .925, .01), (.505, .925, .02), (.505, 1.262, 0), (0, 1.262, 0)]; return [('carbon', flat(a, .069, .018), 0, 0, True)]
def sills():
    """Black skirt between the wheels with a lip at its foot."""
    z = np.r_[np.linspace(-.957, .926, 13)]; base = np.array([side_at(.156, q) for q in z]); sec = [(.1595, -.0035), (.1585, .0025), (.1520, .0050), (.1180, .0050), (.0980, .0085), (.0880, .0230), (.0820, .0260), (.0660, .0260), (.0605, .0215), (.0600, -.060), (.1500, -.060)]; S_ = np.array([[(b + x, y, q) for y, x in sec] for b, q in zip(base, z)]); return [('carbon', loft(S_, caps=(False, False)), 0, 0, True)] + [('carbon', Mesh(s := S_[i], [[0, k, k + 1][::1 if i else -1] for k in range(1, len(sec) - 1)], np.tile([0, 0, 1. if i else -1.], (len(sec), 1))), 0, 0, True) for i in (0, -1)]
def roof_y(z): s = np.clip((z - 1.24) / 1.09, 0, 1); return .070 + .320 * s ** 1.75          # starts inside the floor, 8 mm below its upper side
def diffuser():
    out = []; z = np.linspace(1.24, 2.33, 12); x = np.linspace(0, .508, 5); 
    prof = [0, .085, .120, .150, .175, .330, .508]; h = lambda X_, q: roof_y(q) * 1. - (roof_y(q) - .070) * .55 * (1 - np.clip((X_ - .085) / .090, 0, 1) ** 2 * (3 - 2 * np.clip((X_ - .085) / .090, 0, 1))); up = np.array([[(X_, h(X_, q), q) for X_ in prof] for q in z]); m = grid(up); m = m if m.n[:, 1].mean() < 0 else m.flip(); out.append(('carbon', m, 0, 0, True)); lip = up[-1]; e = grid(np.stack([lip, lip + (0, .004, .006), lip + (0, .012, .006), lip + (0, .016, 0)])); e = e if e.n[:, 2].mean() > 0 else e.flip(); out.append(('carbon', e, 0, 0, True)); t = grid(np.stack([up[-1] + (0, .016, 0), up[-4] + (0, .016, 0)])); t = t if t.n[:, 1].mean() > 0 else t.flip(); out.append(('carbon', t, 0, 0, True))
    for X_, z0, low in ((.232, 1.62, .086), (.345, 1.62, .086), (.508, 1.262, .066)):
        q = np.linspace(z0, 2.33, 7); o = np.r_[[(a, float(h(X_, a)) + (.014 if X_ > .5 else .004)) for a in q], [(2.330, low + .030), (2.300, low), (z0 + .02, low)]]; out.append(('carbon', plate(outline([(*p, 0) for p in o], 0, .5), .006 if X_ < .5 else .010, lambda Q, X_=X_: np.stack([np.full(len(Q), X_), Q[:, 1], Q[:, 0]], 1), .5, 1), 0, 0, True))
    return out
# ------------------------------------------------------------------ tail: lamp panel, slats, dark bay, gearbox, dampers, links, exhaust
@njit
def _panel(x, y, z, T):
    X = abs(x); pl = abs((z - 2.196 + .22 * (.66 - y)) * .977) - .005; b = SH._body(x, y, z, T); d = smax(pl, b + .0045, .002); d = smax(d, .494 - y, .004); hole = smax(X - .505, abs(y - .570) - .058, .012); return smax(d, -hole, .003)
PANEL = vec(_panel)
@njit
def _gear(x, y, z, T):
    w = .100 + .030 * sst(1.86, 1.60, z); d = rbox(x, y - .335, z - 1.80, w, .118, .330, .030); r = math.sqrt(x * x + (y - .345) ** 2); bell = smax(r - (.225 - .55 * (z - 1.50)), abs(z - 1.565) - .070, .010); d = smin(d, bell, .030)
    c = smax(math.sqrt(x * x + ((y - .325) * .86) ** 2) - .096, abs(z - 2.132) - .020, .006); d = smin(d, c, .006); c = smax(math.sqrt(x * x + (y - .375) ** 2) - .030, abs(z - 2.160) - .022, .006); d = smin(d, c, .005); c = smax(math.sqrt(x * x + (y - .270) ** 2) - .024, abs(z - 2.155) - .016, .005); d = smin(d, c, .005)
    for k in range(6): zc = 1.665 + .073 * k; d = smin(d, rbox(x, y - .335, z - zc, w + .011, .131, .0035, .003), .006)
    return smin(d, rbox(x, y - .335, z - 1.85, .125, .0040, .26, .003), .006)
GEAR = vec(_gear)
def tail(fast):
    q = 1.35 if fast else 1.; out = [('trim', dye(sdf_mesh(PANEL, TAB, (-.012, .47, 2.09), (.99, .74, 2.24), .0058 * q, err=7e-4, maxlen=.20, sym=True, lip=2.4), 'satin'), 0, 0, True), ('trim', dye(sdf_mesh(GEAR, TAB, (-.24, .11, 1.48), (.24, .59, 2.20), .0068 * q, err=1.0e-3, maxlen=.10), 'magnesium'), 0, 0, False)]
    for k, y in enumerate(np.linspace(.522, .618, 5)): out.append(('trim', dye(slab(1.02, .0035, .052, T4((0, y, tail_z(y) - .042), rx=math.radians(24))), 'black'), 0, 0, False))
    out.append(('trim', quad((-.52, .50, 2.085), (.52, .50, 2.085), (.52, .650, 2.115), (-.52, .650, 2.115), 'mesh'), 0, 0, False)); b = lambda *p: out.append(('trim', dye(quad(*p), 'soot'), 0, 0, True)); b((.501, .07, 2.20), (.501, .07, 1.48), (.501, .72, 1.48), (.501, .72, 2.20)); b((0, .07, 1.48), (.501, .07, 1.48), (.501, .72, 1.48), (0, .72, 1.48))
    a = [out[-2], out[-1]]; out[-2:] = [(g, m if (m.n[0] @ d) > 0 else m.flip(), bn, s, t) for (g, m, bn, s, t), d in zip(a, (np.array([-1., 0, 0]), np.array([0, 0, 1.])))]
    n = np.arange(8) * math.tau / 8 + .3; out.append(('trim', join([patch((.082 * math.cos(a), .325 + .094 * math.sin(a), 2.1536), (0, 0, 1), .0082, k=6) for a in n]), 0, 0, False))
    w = np.linspace(0, 1, 19); prof = [(.0265 + .0045 * math.cos(i * math.pi), 1.66 + .235 * t) for i, t in enumerate(w)]; spring = dye(lathe(prof, 10, 'x').xf(frame((0, 0, 0), x=(0, 0, 1), y=(0, 1, 0))).xf(T4((.062, .497, 0))), 'yellow'); body_ = dye(lathe([(.016, 1.58), (.016, 1.90), (.024, 1.905), (.024, 2.02), (.010, 2.03), (0, 2.03)], 10).xf(frame((0, 0, 0), x=(0, 0, 1), y=(0, 1, 0))).xf(T4((.062, .497, 0))), 'alu'); out += [('trim', spring, 0, 0, True), ('trim', body_, 0, 0, True)]
    for p, e, r in (((.10, .470, 1.52), (.615, .505, 1.350), .0125), ((.10, .470, 1.80), (.615, .505, 1.372), .0125), ((.10, .195, 1.50), (.615, .180, 1.340), .0145), ((.10, .195, 1.93), (.615, .180, 1.395), .0145), ((.10, .400, 1.95), (.600, .400, 1.520), .0100), ((.10, .355, 1.331), (.615, .355, 1.331), .0210)):
        m = tube([p, e], r, 8); m.at = dict(uv=np.tile(sw('black' if r > .02 else 'darkmetal'), (len(m.v), 1)), w=((m.v[:, 0] - p[0]) / (e[0] - p[0]))[:, None]); out.append(('trim', m, 4, 0, True))
    # exhaust, on the right only
    P = smooth_path([(.150, .520, 1.50), (.215, .505, 1.72), (.268, .478, 1.98), (.288, .468, 2.248)], 12); m = sweep(P, ring(.0560, 22), up=(0, 1, 0), caps=False); k = (m.v[:, 2] - 1.50) / .75; m.at = dict(uv=region('heat', np.stack([np.clip(1.02 - k, .02, 1), np.full(len(k), .5)], 1))); out.append(('trim', m, 0, 0, False)); d = P[-1] - P[-2]; M = frame(P[-1], x=d, y=(0, 1, 0)); out.append(('trim', dye(lathe([(.0560, -.012), (.0585, -.008), (.0585, .002), (.0560, .005), (.0515, .003), (.0510, -.010)], 22).xf(M), 'heat'), 0, 0, False)); out.append(('trim', dye(lathe([(.0510, -.010), (.0500, -.120), (0, -.125)], 18).xf(M), 'soot'), 0, 0, False)); return out
def lip():
    """Black strip along the upper edge of the tail."""
    x = np.linspace(0, .948, 22); P = np.array([(q, top_y(q, 2.2215), 2.2215) for q in x]); N = np.array([normal(p) for p in P]); a, b = np.array([0, 0, 1.]), .0035; h = (np.clip((.948 - x) / .11, 0, 1) ** .7)[:, None]; R4 = np.stack([P - N * .004 - a * b, P + N * (.0145 * h - .002) - a * b * .6, P + N * (.0155 * h - .002) + a * b * .6, P - N * .004 + a * b], 1); out = []
    for i, d in ((0, -a), (1, None), (2, a)): g = grid(R4[:, i:i + 2]); g = g if (g.n * (N[0] if d is None else d)).sum(1).mean() > 0 else g.flip(); out.append(g)
    m = join(out); m.set('uv', sw('black')); return [('trim', m, 0, 0, True)]
# ------------------------------------------------------------------ wing
FLAP = (2.392, .8630, .190, 36.)                                # middle (z, y), chord, angle
def section(c, y, z, deg, t, cam, n=15, te=.012):
    """Aerofoil in the side view for down force: chord c around (z, y), trailing edge up by deg."""
    q = foil(n, t, cam, te=te); a = math.radians(deg); u = (q[:, 0] - .5) * c; v = -q[:, 1] * c; return np.stack([y + u * math.sin(a) + v * math.cos(a), z + u * math.cos(a) - v * math.sin(a)], 1)
def wing():
    out = []
    for c, y, z, a, t, cam, col in ((.275, .7990, 2.196, 7., .115, .075, 'orange'), (FLAP[2], FLAP[1], FLAP[0], FLAP[3], .090, .060, 'orange')):
        s = section(c, y, z, a, t, cam); x = np.linspace(-.972, .972, 7); out.append(('paint:wing', loft(np.stack([np.c_[np.full(len(s), q), s] for q in x]), caps=(False, False)), 0, 0, False, col))
    s = np.array([(0, 0), (.0035, 0), (.0035, .018), (0, .018)]); a = math.radians(FLAP[3]); o = np.array([FLAP[1] + .5 * FLAP[2] * math.sin(a), FLAP[0] + .5 * FLAP[2] * math.cos(a)]); g = slab(1.944, .017, .0030, T4((0, o[0] + .004, o[1] + .0016), rx=math.radians(-12))); out.append(('paint:wing', g, 0, 0, False, 'black'))
    ep = outline([(2.030, .742, .06), (2.120, .690, .10), (2.440, .664, .03), (2.471, .690, .02), (2.471, .955, .035), (2.330, .948, .10), (2.060, .848, .06)], .02, .06); out.append(('paint:plate', plate(ep, .010, lambda Q: np.stack([np.full(len(Q), .9785), Q[:, 1], Q[:, 0]], 1), .2, 2), 0, 0, True, 'green'))
    fn = outline([(1.760, .62, 0), (2.190, .60, 0), (2.205, .655, .01), (2.300, .790, .02), (2.120, .790, .03), (1.980, .700, .15)], .02, .06); out.append(('carbon', plate(fn, .013, lambda Q: np.stack([np.full(len(Q), .440), Q[:, 1], Q[:, 0]], 1), .2, 2), 0, 0, True)); return out
# ------------------------------------------------------------------ mirrors, wiper, aerial, caps, tow rings
def small():
    out = []; x, z = .800, -.955; y = top_y(x, z); c = np.array([x + .012, y + .104, z + .012]); T_ = c - np.array([D.EYE[0], D.EYE[1], D.EYE[2]]); T_ /= np.linalg.norm(T_); n = np.array([0, 0, 1.]) - T_; n /= np.linalg.norm(n); ax = np.array([.10, -.02, 1.]); ax /= np.linalg.norm(ax)          # the glass sends the view straight back
    OV = frame(c, x=ax, y=(0, 1, 0)) @ np.diag([1.25, .80, 1.12, 1.])
    pod = lathe([(0, -.070), (.022, -.066), (.040, -.054), (.0545, -.032), (.0605, -.004), (.0620, .026), (.0620, .034), (.0595, .036)][::1], 26).xf(OV); out.append(('paint:mirror', pod, 0, 0, True, 'orange')); out.append(('trim', dye(lathe([(.0600, .036), (.0570, .036), (.0560, .030)], 26).xf(OV), 'satin'), 0, 0, True)); out.append(('trim', dye(lathe([(.0565, .030), (0, .030)], 26).xf(OV), 'mirror'), 0, 0, True))
    s = np.stack([np.cos(np.arange(12) * math.tau / 12) * .0085, np.sin(np.arange(12) * math.tau / 12) * .0240], 1); P = smooth_path([(x - .012, y - .010, z - .034), (x - .004, y + .030, z - .012), c + (0, -.046, 0)], 9); q = np.linspace(0, 1, 9); out.append(('trim', dye(sweep(P, s, up=(0, 0, 1), scale=1.02 + .75 * np.exp(-q / .13) + .30 * np.clip((q - .72) / .28, 0, 1) ** 2, caps=False), 'satin'), 0, 0, True))
    f = np.array([x - .012, top_y(x - .012, z - .034), z - .034]); nf = normal(f); M = frame(f, x=nf, y=(0, 0, 1)); out.append(('trim', dye(lathe([(1., -.002), (1., .0022), (.93, .0036), (0, .0040)], 24).xf(np.diag([1, .0440, .0245, 1.])).xf(M), 'satin'), 0, 0, True)); out.append(('trim', join([patch((M @ np.array([.0042, s_ * .0345, 0, 1]))[:3], nf, .0052, k=8) for s_ in (-1, 1)]), 0, 0, True))       # foot plate with two screws
    # wiper, parked along the foot of the windscreen
    foot = lambda X_: (lambda zz: np.array([X_, 0, zz]))(np.linspace(-1.1, -.4, 1401)[np.nonzero(SH.screen(np.stack([np.full(1401, abs(X_)), [top_y(abs(X_), q) for q in np.linspace(-1.1, -.4, 1401)], np.linspace(-1.1, -.4, 1401)], 1)) > 0)[0][0]]); B = []
    for X_, up_ in ((-.040, .052), (.10, .046), (.24, .042), (.37, .040)): p = foot(X_) + (0, 0, up_); p[1] = top_y(abs(X_), p[2]); B.append(p + normal(p * (1, 1, 1)) * (1, 1, 1) * .012)
    pv = foot(-.045) + (0, 0, -.022); pv[1] = top_y(.045, pv[2]); m = [tube(B, .0035, 6), tube([pv + (0, .012, 0), (pv + B[1]) / 2 + (0, .022, 0), B[1] + (0, .008, 0), B[2] + (0, .008, 0)], .0052, 6, 7)]; out.append(('trim', dye(join(m), 'black'), 0, 0, False)); out.append(('trim', dye(lathe([(.016, 0), (.016, .012), (.012, .018), (0, .019)], 12, 'y').xf(T4(pv)), 'black'), 0, 0, False))
    y = top_y(0, .30); out.append(('trim', dye(lathe([(.012, -.004), (.011, .008), (.0028, .020), (.0016, .230), (0, .232)], 6, 'y').xf(T4((0, y, .30), rx=math.radians(28))), 'black'), 0, 0, False))
    # fuel cap on the shoulder, door catch, tow rings
    p = np.array([.800, top_y(.800, .30), .300]); n = normal(p); M = frame(p, x=n, y=(0, 0, 1)); out.append(('trim', dye(lathe([(.056, -.001), (.056, .0034), (.052, .0048), (.049, .0048), (.049, .0026), (.044, .0026), (.044, .0052), (.030, .0064), (0, .0068)], 26).xf(M), 'alu'), 0, 0, True)); out.append(('trim', dye(slab(.004, .066, .012, M @ T4((.0084, 0, 0))), 'red'), 0, 0, True))
    p = np.array([side_at(.500, .385), .500, .385]); n = normal(p); out.append(('trim', dye(slab(.004, .018, .050, frame(p + n * .001, x=n, y=(0, 1, 0))), 'satin'), 0, 0, True))
    for q, d in (((.44, .098, -2.262), (0, 0, -1)), ((-.215, .430, 2.215), (0, 0, 1))): t = np.linspace(0, math.tau, 15)[:-1]; R_ = .024; C = np.stack([0 * t, np.cos(t) * R_, np.sin(t) * R_], 1) + np.array(q) + np.array(d) * .012; S6 = ring(.0048, 6); r_ = (C - C.mean(0)) / R_; V = C[:, None] + r_[:, None] * S6[None, :, :1] + np.array([1., 0, 0]) * S6[None, :, 1:]; m = grid(V, cu=True, cv=True); fn = np.cross(m.v[m.f[:, 1]] - m.v[m.f[:, 0]], m.v[m.f[:, 2]] - m.v[m.f[:, 0]]); m = m if (fn * m.n[m.f[:, 0]]).sum() > 0 else Mesh(m.v, m.f[:, ::-1], m.n); m = m if ((m.v - C.mean(0)) * m.n)[np.linalg.norm(m.v - C.mean(0), axis=1) > R_ + .003].sum() > 0 else m.flip(); out.append(('trim', dye(m, 'red'), 0, 0, False))
    return out
def parts(fast=False): return ducts(fast) + vanes() + head_lamps() + cover_screws() + cowl() + tail_lamps() + floor() + sills() + diffuser() + tail(fast) + lip() + wing() + small()
