"""Everything of the endurance car that is not skin, glass or wheel: ducts, lamps, floor, sills, diffuser, tail with gearbox, wing, mirrors, small parts.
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
def side_at(y, z): x = np.linspace(1.05, .02, 2061); d = SH.BODY.pts(np.stack([x, 0 * x + y, 0 * x + z], 1), TAB); return x[np.nonzero(d < 0)[0][0]]
def normal(p): n = grad(SH.BODY, TAB, np.array([p], float), 5e-4)[0]; return n / np.linalg.norm(n)
def patch(p, n, r, reg='screw', u=None, k=8): return CL.patch(np.array(p, float), np.array(n, float), r, reg, u, k)

# ------------------------------------------------------------------ dark ducts behind the openings of the skin
def ducts(fast):
    out = []
    for name, O, lo, hi, depth, back in POCKETS:
        d = dense(SH.BODY, lo, hi, .010 if fast else .0062, [O]); V, A = simplify(d.v, d.f, d.n, 0, 9e-4, .12, 8., sym=True)[:2]; m = field_normals(SH.BODY, TAB, V, A, True); straight = name in ('lamp', 'mouth', 'duct'); q = Mesh(m.v, m.f, np.tile([0, 0, -1.], (len(m.v), 1))) if straight else m; t = depth(m.v) if callable(depth) else np.full(len(m.v), depth)
        w = strip(q, t); w = Mesh(w.v, w.f[:, ::-1], -w.n); f = Mesh(m.v - q.n * t[:, None], m.f, q.n)       # the walls of the lamp bucket run straight back to one flat wall
        if back in ('mesh', 'rad'): lo_, hi_ = f.v.min(0), f.v.max(0); a = (f.v[:, 0] - lo_[0]) / (hi_[0] - lo_[0]); b = (f.v[:, 1] - lo_[1]) / max(hi_[1] - lo_[1], 1e-6); f.set('uv', region(back, np.stack([a, b], 1)))
        else: dye(f, back)
        out += [('trim', dye(w, 'satin' if name in ('lamp', 'duct') else INT), 0, 0, True), ('trim', f, 0, 0, True)]
    return out
# ------------------------------------------------------------------ lamps
def head_lamps():
    """Two round lamps behind each cover and a small amber one above them."""
    out = []
    for x, y, z, r in ((.629, .350, -1.890, .069), (.806, .350, -1.872, .069)):
        M = frame((x, y, z), x=(0, .04, -1), y=(0, 1, 0)); a = r - .004; q = np.linspace(a, .009, 9); bowl = [(x_, -.046 + .041 * (x_ / a) ** 2) for x_ in q]       # paraboloid: the light sits in its focus
        L = [('trim', dye(lathe([(r + .006, -.001), (r + .005, .005), (r + .001, .006), (a, .002), (a, -.006)], 30), 'chrome'), 0), ('trim', dye(lathe([(r + .0065, -.110), (r + .0065, -.0005), (r + .005, .0005)], 24), 'matt'), 0), ('trim', dye(lathe(bowl, 30), 'chrome'), 6), ('trim', dye(lathe([(.0078, -.046), (.0078, -.028), (.0060, -.0235), (.0030, -.0215), (0, -.021)], 12), 'chrome'), 8), ('clear', lathe([(a, .000), (a * .8, .0035), (a * .5, .0062), (0, .0075)], 24), 0)]
        for g, m, t in L:
            if g == 'clear': m.at = dict(uv=np.tile([0., 2.], (len(m.v), 1)))
            out.append((g, m.xf(M), 0, t, True))
    M = frame((.722, .437, -1.866), x=(0, .04, -1), y=(0, 1, 0)); out.append(('trim', dye(lathe([(.0185, -.020), (.0185, .003), (.0165, .006), (.010, .009), (0, .010)], 16).xf(M), 'amber'), 0, 0, True)); return out
def cover_screws():
    """Screws at the corners of the lamp covers."""
    out = []
    for p in ((.513, .452), (.845, .474), (.545, .2215), (.893, .2290)): q = np.array([p[0], p[1], front_z(*p)]); N = normal(q); out.append(patch(q + N * .0004, N, .0062, k=8))
    return [('trim', join(out), 0, 0, True)]
def on_skin(x, z, h=0.): p = np.array([x, top_y(abs(x), z), z]); n = normal((abs(p[0]), p[1], p[2])) * (1 if x >= 0 else -1, 1, 1); return p + n * h, n
def screen_foot():
    """Bright bead in the black band at the foot of the windscreen, its clips, and the wiper."""
    o = lambda f: np.array(f)[:, :2]; band, glas = o(SH._band)[:9], o(SH._glas)[:7]; w = lambda P, n: (lambda s: np.stack([np.interp(np.linspace(0, s[-1], n), s, P[:, k]) for k in (0, 1)], 1))(np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); c = .52 * w(band, 14) + .48 * w(glas, 14); half_ = [on_skin(x, z, .0015)[0] for x, z in c]; P = np.array([p * (-1, 1, 1) for p in half_[::-1]] + half_[1:]); out = [('trim', dye(sweep(P, ring(.0032, 5), up=(0, 1, 0), caps=False), 'alu'), 0, 0, False)]
    for k in (2, 6): p, n = on_skin(*(c[k] * .5 + c[k] * .5), .0045); d = c[k + 1] - c[k - 1]; out.append(('trim', dye(slab(.0030, .030, .017, frame(p, x=n, y=np.cross(n, (d[0], 0, d[1])))), 'alu'), 0, 0, True))
    A = np.array([on_skin(x, z, h)[0] for x, z, h in ((.030, -1.262, .030), (.024, -1.170, .034), (.000, -1.010, .032), (-.024, -.880, .028))]); B_ = np.array([on_skin(x, z, .010)[0] for x, z in ((.018, -1.130), (-.002, -.995), (-.024, -.860), (-.046, -.735), (-.055, -.690))]); pv = on_skin(.030, -1.268, 0.)[0]
    out.append(('trim', dye(join([tube(A, .0050, 6, 7), tube(A + (.012, .001, 0), .0032, 5, 7), tube(B_, .0045, 5, 9), slab(.012, .014, .05, frame(A[-1] - (0, .008, 0), x=(1, 0, 0), y=normal((.02, A[-1][1], A[-1][2]))))]), 'black'), 0, 0, False)); out.append(('trim', dye(lathe([(.020, -.004), (.020, .022), (.015, .034), (0, .036)], 12, 'y').xf(T4(pv)), 'black'), 0, 0, False)); return out
def lamp_box(c, w, h, d, sw_, glow, back='black'):
    """Rectangular lamp facing backwards: dark housing, lens with rounded corners."""
    p = plate(outline([(-w / 2, -h / 2, .008), (w / 2, -h / 2, .008), (w / 2, h / 2, .008), (-w / 2, h / 2, .008)], .008, .02), d, lambda Q: np.stack([Q[:, 0] + c[0], Q[:, 1] + c[1], np.full(len(Q), c[2])], 1), .2, 2); f = 1.16; b = slab(w * f, h * 1.24, .012, T4((c[0], c[1], c[2] - d / 2 - .004))); return [('trim', dye(b, back), 0, 0, c[0] != 0), ('trim', dye(p, sw_), 0, glow, c[0] != 0)]
def tail_lamps(): return lamp_box((.322, .400, 1.856), .116, .040, .022, 'lens', 7) + lamp_box((0, .500, 1.846), .124, .046, .022, 'lens', 9) + lamp_box((.352, .474, 1.850), .048, .036, .022, 'amber', 0) + [('trim', quad((-.055, .4835, 1.8585), (.055, .4835, 1.8585), (.055, .4925, 1.8585), (-.055, .4925, 1.8585), 'gear'), 0, 5, False)]
# ------------------------------------------------------------------ floor with splitter, boards at the sides, diffuser
def flat(pts, y, t, r=.02, step=.30, edge=3): return plate(outline(pts, r, .08), t, lambda Q: np.stack([Q[:, 0], np.full(len(Q), y), Q[:, 1]], 1), step, edge)
def floor():
    a = [(0, -2.326, 0), (.46, -2.330, .05), (.585, -2.315, .10), (.700, -2.252, .14), (.790, -2.164, .14), (.878, -2.032, .14), (.930, -1.880, .14), (.952, -1.690, .02), (.520, -1.690, .02), (.520, -.985, .02), (.905, -.985, .02), (.912, .940, .02), (.520, .940, .02), (.520, 1.017, 0), (0, 1.017, 0)]
    b = [(.830, -1.030, .006), (.956, -1.036, .010), (.965, -.20, .5), (.972, .20, .5), (.968, 1.012, .010), (.830, 1.005, .006)]; g = [(.838, -.985, 0), (.905, -.985, 0), (.931, -.842, 0), (.838, -.842, 0)]
    out = [('trim', dye(flat(a, .069, .018, step=.5), 'splitter'), 0, 0, True), ('trim', dye(flat(b, .073, .016, step=.7, edge=2), 'board'), 0, 0, True)]
    q = np.array([(.896, .080, -.978), (.930, .080, -.842), (.926, .252, -.842), (.900, .252, -.978)]); out.append(('trim', dye(both_faces(quad(*q[[0, 3, 2, 1]])), 'board'), 0, 0, True)); return out
def both_faces(m, t=.0025): a, b = m.copy(), m.copy().flip(); a.v = a.v + a.n * t; b.v = b.v + b.n * t; return join([a, b])
def roof_y(z): s = np.clip((z - 1.02) / .965, 0, 1); return .078 + .305 * s ** 1.45
KEEL = [(0, 0.), (.052, 0.), (.080, .060), (.168, 1.)]          # share of the height at x: the lower part of the gearbox sits in a trough between the two tunnels
def diffuser():
    """Two tunnels that rise from the floor, the trough between them, the outer fences rolled over at their upper edge."""
    out = []; z = np.r_[np.linspace(1.02, 1.70, 8), 1.76, 1.982]; X_ = np.array([0, .045, .062, .082, .108, .138, .165, .190, 0.30, .42, .515, .548, .565, .5812]); drop = np.array([0, 0, .02, .09, .34, .68, .93, 1., 1., 1., .985, .93, .80, .60]); P = []
    for q in z: xs = X_ * (1 - .058 * np.clip((1.76 - q) / .06, 0, 1)); k = (q - 1.02) / .965; b = .078 + .092 * k ** 1.3; r = roof_y(q) + .012 * k * np.clip((.36 - xs) / .2, 0, 1); P.append(np.stack([xs, np.where(xs < .19, b + (r - b) * drop, .078 + (r - .078) * drop - 0 * xs), np.full(len(xs), q)], 1))
    P = np.array(P); m = grid(P); m = m if m.n[:, 1].mean() < 0 else m.flip(); top_ = m.copy().flip(); top_.v = top_.v + top_.n * .006; out += [('carbon', m, 0, 0, True), ('carbon', top_, 0, 0, True)]; e = np.stack([P[-1], P[-1] + (top_.v.reshape(P.shape)[-1] - P[-1]) + (0, 0, .001)]); g = grid(e); out.append(('carbon', g if g.n[:, 2].mean() > 0 else g.flip(), 0, 0, True))
    f = outline([(1.735, .092, .02), (1.735, .3055, .02), (1.985, .3050, .004), (1.988, .110, .020), (1.965, .090, .015)], .02, .1); out.append(('carbon', plate(f, .007, lambda Q: np.stack([.5815 + .010 * np.clip((.30 - Q[:, 1]) / .2, 0, 1), Q[:, 1], Q[:, 0]], 1), .3, 1), 0, 0, True)); return out
# ------------------------------------------------------------------ open bay at the tail: frame, gearbox, arms that carry the lamps
@njit
def _gear(x, y, z, T):
    z = z + .225; w = .078 + .040 * sst(1.86, 1.60, z); d = rbox(x, y - .325, z - 1.80, w, .118, .330, .030); r = math.sqrt(x * x + (y - .345) ** 2); c = smax(math.sqrt(x * x + ((y - .340) * .80) ** 2) - .076, abs(z - 2.132) - .020, .006); d = smin(d, c, .006)
    c = smax(math.sqrt(x * x + (y - .385) ** 2) - .028, abs(z - 2.160) - .022, .006); d = smin(d, c, .005); c = smax(math.sqrt(x * x + (y - .270) ** 2) - .022, abs(z - 2.155) - .016, .005); d = smin(d, c, .005)
    for k in range(6): zc = 1.665 + .073 * k; d = smin(d, rbox(x, y - .325, z - zc, w + .009, .128, .0035, .003), .006)
    for k in range(3): d = smin(d, rbox(abs(x) - .022 * k, y - .335, z - 2.142, .0025, .095, .014, .002), .004)
    return d
GEAR = vec(_gear)
def bars(L, r=.0085, seg=6): return dye(join([tube([a, b], r, seg) for a, b in L]), 'framesteel')
def tail(fast):
    q = 1.35 if fast else 1.; out = [('trim', dye(sdf_mesh(GEAR, TAB, (-.20, .15, 1.24), (.20, .49, 1.97), .0072 * q, err=1.1e-3, maxlen=.12), 'gearbox'), 0, 0, False)]
    out.append(('trim', join([patch((a * x, .340 + b * y, 1.9286), (0, 0, 1), .0055, k=6) for x, y in ((.033, .066), (.0605, .017)) for a in (-1, 1) for b in (-1, 1)]), 0, 0, False))          # bolts between the ribs
    z = 1.835; A, B_, C, E = (.148, .545, z), (.126, .345, z), (.085, .215, z), (.168, .372, z)          # frame round the gearbox
    out.append(('trim', bars([(A, B_), (B_, C), (A, (.060, .505, z)), ((.105, .478, z), (.050, .345, z)), (B_, (.040, .245, z)), (A, (.150, .545, 1.45)), (B_, (.128, .345, 1.45))]), 0, 0, True)); out.append(('trim', bars([((-.148, .545, z), A), ((-.126, .345, z), B_)]), 0, 0, False))
    F = [((.170, .565, z), (.172, .372, z)), ((.176, .508, z), (.330, .452, z + .004)), ((.180, .486, z), (.262, .432, z + .004)), ((.375, .430, z + .004), (.500, .368, z - .01)), ((.176, .374, z), (.500, .362, z - .01)), ((.262, .432, z + .004), (.375, .432, z + .004)), ((.262, .432, z + .004), (.252, .374, z)), ((.386, .425, z + .004), (.394, .368, z))]; out.append(('trim', bars(F, .0080), 0, 0, True))
    out.append(('trim', dye(slab(.080, .150, .10, T4((.312, .500, 1.62))), 'magnesium'), 0, 0, True)); out.append(('trim', dye(slab(.0055, .090, .012, T4((.1615, .592, 1.838))), 'orangeplate'), 0, 0, True)); out.append(('trim', dye(tube([(-.05, .33, 1.86), (-.012, .47, 1.905), (.045, .565, 1.90), (.080, .665, 1.93)], .0060, 6, 9), 'black'), 0, 0, False))
    w = np.linspace(0, 1, 13); prof = [(.0165 + .0035 * math.cos(i * math.pi), .20 * t) for i, t in enumerate(w)]; out.append(('trim', dye(lathe(prof, 9, 'y').xf(T4((.160, .372, 1.800), rx=-.1)), 'yellow'), 0, 0, True)); return out
# ------------------------------------------------------------------ wing: one large plank on two lattice struts, end plates like a fish
def section(n=13):
    """Side view (z, y) of the wing, front edge first over the upper side: blunt rear edge 34 mm high."""
    t = np.linspace(0, 1, n); up = np.stack([1.930 + .515 * t ** 1.35, .766 + .030 * np.sqrt(np.clip(t ** 1.35, 0, 1)) + .052 * t ** 1.35 + .0], 1); lo = np.stack([1.930 + .515 * t ** 1.35, .766 - .062 * np.sqrt(np.clip(t ** 1.35 * 1.0, 0, 1)) * (1 - t ** 1.35) + .046 * t ** 2.7], 1); return up, lo
def wing():
    up, lo = section(); s = np.r_[up, lo[::-1][:-1]]; x = np.linspace(-.980, .980, 5); L = []
    for a in (up, np.array([up[-1], lo[-1]]), lo[::-1]): g = loft(np.stack([np.stack([np.full(len(a), q), a[:, 1], a[:, 0]], 1) for q in x]), caps=(False, False)) if False else grid(np.stack([np.stack([np.full(len(a), q), a[:, 1], a[:, 0]], 1) for q in x])); L.append(g)
    mid = np.array([0, .766, 2.18]); L[0] = L[0] if L[0].n[:, 1].mean() > 0 else L[0].flip(); L[1] = L[1] if L[1].n[:, 2].mean() > 0 else L[1].flip(); L[2] = L[2] if L[2].n[:, 1].mean() < 0 else L[2].flip(); out = [('paint:wing', join(L), 0, 0, False, 'petrol')]
    ep = outline([(1.925, .758, .030), (1.950, .797, .040), (2.065, .842, .10), (2.150, .864, .20), (2.245, .886, .20), (2.420, .894, .035), (2.462, .800, .30), (2.485, .668, .040), (2.450, .633, .040), (2.290, .628, .20), (2.150, .652, .20), (2.067, .664, .20), (1.985, .693, .10), (1.942, .722, .040)], .02, .035); out.append(('paint:plate', plate(ep, .009, lambda Q: np.stack([np.full(len(Q), .9845), Q[:, 1], Q[:, 0]], 1), .2, 3), 0, 0, True, 'petrol'))
    x = .150; N = dict(a=(1.800, .575), b=(1.905, .742), c=(1.985, .748), d=(2.018, .665), e=(2.005, .540), f=(1.835, .470), g=(2.150, .594), h=(2.178, .667), i=(2.200, .752), j=(1.925, .650)); P = lambda k: (x, N[k][1], N[k][0]); B_ = [('a', 'b'), ('b', 'd'), ('a', 'd'), ('c', 'd'), ('d', 'e'), ('e', 'f'), ('d', 'g'), ('e', 'g'), ('g', 'h'), ('h', 'i'), ('j', 'e')]
    out.append(('trim', bars([(P(a), P(b)) for a, b in B_], .0072), 0, 0, True)); out.append(('trim', dye(slab(.030, .006, .33, T4((x, .741, 2.055), rx=-.02)), 'framesteel'), 0, 0, True)); return out
# ------------------------------------------------------------------ lower panel in front of the rear wheels: right bare metal with the exhaust, left an outlet
def face(y, z): return side_at(y, z)
def side_panels():
    out = []; zs = [.243, .407, .466, .625, .680, .700, .860, .940]; yl, yh = .080, .334
    def sheet(z0, z1, y0, y1, dx=-.004, sw_='baremetal', n=3): t = np.linspace(z0, z1, n); g = grid(np.array([[(face(y, q) + dx, y, q) for y in (y0, (y0 + y1) / 2, y1)] for q in t])); return ('trim', dye(g if g.n[:, 0].mean() > 0 else g.flip(), sw_), 0, 0, False)
    out += [sheet(.243, .275, yl, yh), sheet(.283, .403, yl + .006, yh - .006, .001), sheet(.403, .411, yl, yh), sheet(.462, .496, yl, yh), sheet(.500, .620, yl + .006, yh - .006, .001), sheet(.620, .630, yl, yh), sheet(.676, .700, yl, yh), sheet(.700, .862, .3100, yh), sheet(.700, .862, yl, .0920), sheet(.862, .917, yl, yh), sheet(.275, .283, yl, yh, -.007, 'satin', 2), sheet(.496, .500, yl, yh, -.007, 'satin', 2)]
    for a, b in ((.700, .745), (.862, .836)):          # slanted corners of the opening
        for y0, y1 in ((.0920, .150), (.3100, .252)): q = [(face(y0, a) - .004, y0, a), (face(y0, b) - .004, y0, b), (face(y1, a) - .004, y1, a)]; m = Mesh(np.array(q), [[0, 1, 2]], np.tile([1., 0, 0], (3, 1))); fn = np.cross(m.v[1] - m.v[0], m.v[2] - m.v[0]); m = m if fn[0] > 0 else Mesh(m.v, m.f[:, ::-1], m.n); out.append(('trim', dye(m, 'baremetal'), 0, 0, False))
    b = [(.840, .076, .236), (.840, .076, .915), (.840, .338, .915), (.840, .338, .236)]; m = quad(*b); m = m if m.n[0, 0] > 0 else quad(*b[::-1]); out.append(('trim', dye(m, 'soot'), 0, 0, False))          # dark wall behind it, floor and ceiling of the gap
    for y, n in ((.0790, 1), (.3350, -1)): c = [(.838, y, .240), (.972, y, .240), (.972, y, .916), (.838, y, .916)]; m = quad(*c); m = m if m.n[0, 1] * n > 0 else quad(*c[::-1]); out.append(('trim', dye(m, 'soot'), 0, 0, False))
    for z, n in ((.2425, 1), (.9165, -1)): c = [(.838, .078, z), (.962, .078, z), (.962, .336, z), (.838, .336, z)]; m = quad(*c); m = m if m.n[0, 2] * n > 0 else quad(*c[::-1]); out.append(('trim', dye(m, 'soot'), 0, 0, False))
    d = np.array([.94, -.02, .34]); d /= np.linalg.norm(d); c = np.array([.936, .203, .782]); M = frame(c, x=d, y=(0, 1, 0)); r = .046; out.append(('trim', dye(lathe([(r, -.110), (r, -.004), (r - .001, .002), (r - .005, .002), (r - .006, -.004), (r - .006, -.100)], 22).xf(M), 'heat'), 0, 0, False)); out.append(('trim', dye(lathe([(r - .006, -.085), (0, -.086)], 18).xf(M), 'soot'), 0, 0, False))
    # left: the skin steps in behind a sharp edge and comes out again
    z = np.r_[np.linspace(.668, .905, 9)]; k = (z - .668) / .237; dep = .100 * (1 - k ** 1.25); y = np.linspace(.086, .326, 3); g = grid(np.array([[(face(b, q) - e, b, q) for b in y] for q, e in zip(z, dep)])); L = [(g if g.n[:, 0].mean() > 0 else g.flip(), 'petrol')]; q = [(face(.086, .668), .086, .668), (face(.086, .668) - .100, .086, .668), (face(.326, .668) - .100, .326, .668), (face(.326, .668), .326, .668)]; m = quad(*q); L.append((m if m.n[0, 2] > 0 else quad(*q[::-1]), 'satin'))
    for b, n in ((.086, 1), (.326, -1)): e = np.array([[(face(b, q), b, q), (face(b, q) - e_, b, q)] for q, e_ in zip(z, dep)]); m = grid(e); L.append((m if m.n[:, 1].mean() * n > 0 else m.flip(), 'petrol'))
    for m, c_ in L: out.append(('paint:skin', m.mirror(), 0, 0, False, c_))
    return out
# ------------------------------------------------------------------ mirrors, snorkels, small parts
def small():
    out = []; ell = lambda a, b, n=14: np.stack([np.cos(np.arange(n) * math.tau / n) * a, np.sin(np.arange(n) * math.tau / n) * b], 1)
    # mirror: a flat oval head like a periscope, pointing backwards from the top of a thin stalk (measured in four photos); the glass sends the view of the driver straight back
    def oval(xc, yc, a, b, n, k=26): t = np.arange(k) * math.tau / k; f = lambda q: np.sign(q) * np.abs(q) ** (2 / n); return np.stack([xc + a * f(np.cos(t)), yc + b * f(np.sin(t))], 1)
    xm, yb, zb = .776, .838, -1.2195; c = np.array([xm, .876, zb]); T_ = c - np.array(D.EYE); T_ /= np.linalg.norm(T_); n = np.array([0, 0, 1.]) - T_; n /= np.linalg.norm(n)
    back = lambda P, z, w=1.: np.c_[P, z - .044 * w * (xm + .086 - P[:, 0]) / .172]          # the open end is cut at an angle, towards the driver
    S_ = [back(oval(xm, (yt + yb) / 2, a, (yt - yb) / 2, e), z, w) for z, a, yt, e, w in ((-1.3390, .008, .851, 2., 0), (-1.3365, .021, .862, 2., 0), (-1.3300, .036, .874, 2.1, 0), (-1.3180, .052, .888, 2.2, 0), (-1.3000, .066, .901, 2.4, .12), (-1.2750, .077, .910, 2.6, .40), (-1.2450, .084, .9135, 2.7, .75), (zb, .086, .914, 2.7, 1.))]
    m = loft(np.array(S_), caps=(True, False)); out.append(('paint:mirror', m if ((m.v - c) * m.n).sum(1).mean() > 0 else m.flip(), 0, 0, True, 'petrol'))
    def disc(P, z, nm, col): k = len(P); g = Mesh(back(np.r_[P, [[xm, .876]]], z), [[i, (i + 1) % k, k] for i in range(k)], np.tile(nm, (k + 1, 1))); f = np.cross(g.v[1] - g.v[0], g.v[k] - g.v[0]); return dye(g if f[2] > 0 else Mesh(g.v, g.f[:, ::-1], g.n), col)
    out += [('trim', disc(S_[-1][:, :2], zb + .0002, [0, 0, 1.], 'satin'), 0, 0, True), ('trim', disc(oval(xm, .876, .0815, .0335, 2.7), zb + .0016, n, 'mirror'), 0, 0, True)]
    S_ = [np.stack([xm + q[:, 0], np.full(14, y), zc + q[:, 1]], 1) for y, a, b, zc in ((.660, .034, .050, -1.361), (.692, .029, .0440, -1.3550), (.704, .0245, .0400, -1.3510), (.718, .0195, .0335, -1.3435), (.734, .0165, .0280, -1.3370), (.752, .0150, .0220, -1.3300), (.774, .0142, .0185, -1.3250), (.806, .0142, .0180, -1.3215), (.828, .0155, .0185, -1.3205), (.842, .0200, .0200, -1.3180)) for q in [ell(a, b, 14)]]
    m = loft(np.array(S_), caps=(False, False)); ax_ = np.array([xm, 0, -1.33]); out.append(('paint:mirror', m if (((m.v - ax_) * (1, 0, 1)) * m.n).sum(1).mean() > 0 else m.flip(), 0, 0, True, 'petrol'))
    # snorkels beside the engine cover, open to the front
    S_ = []; t = np.linspace(0, math.pi, 11)
    for z, w, h in ((.918, .051, .082), (.930, .054, .092), (.965, .056, .096), (1.010, .054, .086), (1.055, .047, .064), (1.090, .036, .037), (1.116, .018, .008)): xc = .478 - .20 * (z - .918); S_.append(np.array([(xc + w * math.cos(a) * (1 - .10 * math.sin(a)), top_y(xc + w * math.cos(a), z) - .006 + (h + .006) * math.sin(a) ** .62, z) for a in t]))
    m = grid(np.array(S_)); out.append(('trim', dye(m if m.n[:, 1].mean() > 0 else m.flip(), 'satin'), 0, 0, True)); f = S_[0]; k = np.r_[f, [f.mean(0) * (1, 1, 1)]]; g = Mesh(k, [[i, i + 1, len(f)] for i in range(len(f) - 1)] + [[len(f) - 1, 0, len(f)]], np.tile([0, 0, -1.], (len(k), 1))); fn = np.cross(g.v[g.f[3, 1]] - g.v[g.f[3, 0]], g.v[g.f[3, 2]] - g.v[g.f[3, 0]]); g = g if fn[2] < 0 else Mesh(g.v, g.f[:, ::-1], g.n); out.append(('trim', dye(g, 'hole'), 0, 0, True))
    # filler on the engine cover, rings round the small round holes beside it, discs on the side
    def disc(p, n, prof, s_, k=18): return ('trim', dye(lathe(prof, k).xf(frame(p, x=n, y=(0, 0, 1) if abs(n[2]) < .9 else (0, 1, 0))), s_), 0, 0, abs(p[0]) > 1e-6)
    p = np.array([0, top_y(0, 1.084), 1.084]); out.append(disc(p, normal(p), [(.033, -.002), (.033, .003), (.029, .0045), (.027, .0025), (0, .0025)], 'darkmetal', 20)); y = np.linspace(.82, .90, 81); p = np.array([[side_at(b, .209), b, .209] for b in y]); p = p[np.hypot(p[:, 0] - .322, p[:, 1] - .868).argmin()]; n = normal(p); out.append(disc(p, n, [(.0330, -.001), (.0325, .0025), (.0285, .0042), (.0238, .0030), (.0225, -.004)], 'alu', 20))
    for b, q, r, s_ in ((.467, -.843, .0215, 'amber'), (.378, .890, .0130, 'darkmetal')): p = np.array([side_at(b, q), b, q]); out.append(disc(p, normal(p), [(r, -.001), (r, .0020), (r * .8, .0036), (r * .55, .0026), (0, .0034)], s_, 16))
    y = top_y(0, -.205); out.append(('trim', dye(lathe([(.014, -.004), (.013, .010), (.0032, .022), (.0016, .300), (0, .302)], 6, 'y').xf(T4((0, y, -.205), rx=math.radians(6))), 'black'), 0, 0, False)); y = top_y(.120, .06); out.append(('trim', dye(lathe([(.012, -.004), (.011, .008), (.0028, .018), (.0014, .170), (0, .172)], 6, 'y').xf(T4((.120, y, .06), rx=math.radians(10))), 'black'), 0, 0, False))
    return out
def parts(fast=False): return ducts(fast) + head_lamps() + cover_screws() + screen_foot() + tail_lamps() + floor() + diffuser() + tail(fast) + wing() + side_panels() + small()
