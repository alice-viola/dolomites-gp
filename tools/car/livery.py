"""Paint scheme: colour zones cut into the mesh with crisp edges, panel lines as a distance channel, decal placement.
Zones are 'feathers': flame-like tongues that flow rearwards, a nod to the burning eagle of Trento."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from geo import *
import body as BD
from trim import sticker_uv
HEX = dict(blue='#08257a', yellow='#ffcb00', white='#f2f2ec', navy='#051040', black='#0c0c0e', visor='#0d0f16', suit='#cfcdc6', suitdark='#141417', suede='#26272b', glove='#15171d', belt='#1b3fae', pad='#17191e', red='#c01414', hyellow='#ffcb00', ink='#06103a')
PAL = {k: i for i, k in enumerate(HEX)}; PALETTE = list(HEX.values()); METAL = [dict(blue=.45, navy=.45, yellow=.08).get(k, 0) for k in HEX]
PART = dict(body=0, fwmain=1, fwflap=2, fwplate=3, rwmain=4, rwflap=5, rwplate=6, board=7, flip=8, flipplate=9, winglet=10, mirror=11, nosecam=12, wingletplate=13, bead=14)
SEP = .0070     # width of the white separation

def feather(z, y, pts):
    """Tapered tongue around a centre line. pts: (z, centre, half width). Positive inside, metres."""
    p = np.array(pts, float); c = PchipInterpolator(p[:, 0], p[:, 1]); t = PchipInterpolator(p[:, 0], p[:, 2]); a, b = p[0, 0], p[-1, 0]; q = np.clip(z, a, b); s = c(q, 1); lo, hi = np.maximum(a - z, 0), np.maximum(z - b, 0)
    f = t(q) - np.abs(y - c(q) - s * (hi - lo)) / np.sqrt(1 + s * s); f = np.where(np.maximum(lo, hi) > .034, -.05, f); return np.minimum(f - (lo + hi) * .15, np.minimum(1. if p[0, 2] < .013 else z - a, 1. if p[-1, 2] < .013 else b - z))
tabz = lambda name: (lambda z: np.interp(z, Z0 + DZ * np.arange(NZ), BD.TAB[BD.R[name]]))
YT, YS = tabz('yT'), tabz('yS')

def start(m, col):
    m.fa = dict(col=np.full(len(m.f), PAL[col]), ln=np.zeros(len(m.f), np.int64), part=m.fa.get('part', np.zeros(len(m.f), np.int64))); return m
def zone(m, fn, col, sep=SEP, fine=None):
    """Colour everything where fn > 0, with a white separation of width sep around it."""
    for g, c in (((lambda P: fn(P) + sep), 'white'), (fn, col)) if sep else ((fn, col),):
        if fine: m = refine(m, lambda q, r: np.abs(g(q)) < r * 1.1, fine)
        m, p = cut(m, g, 2e-4); m.fa['col'][p] = PAL[c]
    return m

# ------------------------------------------------------------------ body zones
def body_zones(m):
    # nose: yellow tip that runs back as three tongues; coordinate = distance from the centre line around the section
    def unroll(P): return np.abs(P[:, 0]) + .85 * np.maximum(0, YT(P[:, 2]) - .012 - P[:, 1])
    wn = PchipInterpolator([-2.6, -2.02, -1.90, -1.75, -1.55, -1.30, -1.05, -.84], [.40, .30, .108, .082, .066, .046, .024, 0.])
    n1 = lambda P: np.where(P[:, 2] < -.84, (wn(np.minimum(P[:, 2], -.84)) - unroll(P)) * .95, -.05)
    n2 = lambda P: feather(P[:, 2], unroll(P), [(-2.03, .175, .060), (-1.86, .170, .034), (-1.6, .172, .021), (-1.35, .186, .012), (-1.02, .214, 0)])
    m = zone(m, lambda P: np.maximum(n1(P), n2(P)), 'yellow')
    # flanks: three flames rising towards the tail
    side = lambda P: P[:, 1] + 0 * P[:, 0]
    f1 = lambda P: feather(P[:, 2], side(P), [(-.60, .085, .040), (-.2, .105, .052), (.15, .125, .062), (.5, .165, .060), (.85, .235, .043), (1.15, .315, .022), (1.42, .400, 0)])
    f2 = lambda P: feather(P[:, 2], side(P), [(-.12, .165, .012), (.1, .213, .024), (.4, .277, .023), (.65, .338, .012), (.84, .390, 0)])
    f3 = lambda P: feather(P[:, 2], side(P), [(.12, .262, .0), (.28, .300, .011), (.44, .343, .010), (.64, .402, 0)])
    pod = lambda P: np.minimum(np.abs(P[:, 0]) - .135, P[:, 2] + .48)
    m = zone(m, lambda P: np.minimum(np.maximum(np.maximum(f1(P), f2(P)), f3(P)), pod(P)), 'yellow')
    # airbox crown and spine
    ts = PchipInterpolator([.1, .20, .34, .6, .95, 1.36], [.090, .078, .050, .030, .014, 0.])
    crown = lambda P: np.where((P[:, 2] > .1) & (P[:, 2] < 1.36), (ts(np.clip(P[:, 2], .1, 1.36)) - (YS(P[:, 2]) + .022 * np.clip((.35 - P[:, 2]) / .15, 0, 1) - P[:, 1])) * .9, -.05)
    m = zone(m, crown, 'yellow')
    # lower chassis in navy behind the front wheels
    nv = lambda P: np.minimum(feather(P[:, 2], P[:, 1], [(-1.75, .285, .010), (-1.45, .300, .034), (-1.1, .262, .070), (-.8, .20, .11), (-.45, .13, .10), (-.30, .10, .06)]), .32 - np.abs(P[:, 0]))
    return zone(m, nv, 'navy', sep=0)

# ------------------------------------------------------------------ panel gaps: (implicit function, region mask)
def lines():
    x, y, z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2])
    def rr(cx, cz, a, b, r):   # rounded rectangle in plan
        def f(P): qx, qz = np.abs(x(P) - cx) - a + r, np.abs(z(P) - cz) - b + r; return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - r
        return f
    top = lambda P: (y(P) > YT(z(P)) - .05) * 1. - .5
    L = [(lambda P: z(P) + 1.655 + .10 * (y(P) - .4), lambda P: z(P) + 1.9, .048),                                         # nose cone joint
         (rr(0, -1.36, .085, .135, .025), lambda P: np.minimum(top(P), -z(P) - 1.1), .062),                                  # dash hatch
         (lambda P: z(P) + .205 + .30 * (y(P) - .3), lambda P: x(P) - .315, .075),                                          # pod leading piece
         (lambda P: z(P) - .425 + .35 * (y(P) - .6), lambda P: np.minimum(.29 - x(P), y(P) - .40), .070),                    # airbox / engine cover
         (lambda P: y(P) - (.560 + .0 * z(P)) + .12 * np.maximum(z(P) - .15, 0) - .05 * np.clip(-z(P), 0, .4), lambda P: np.minimum(np.minimum(z(P) + .40, .43 - z(P)), .32 - x(P)), .085),
         (lambda P: z(P) - .905 - .25 * (x(P) - .2), lambda P: np.minimum(z(P) - .6, 1.3 - z(P)), .070),
         (lambda P: np.hypot(z(P) - .300, y(P) - .600) - .036, lambda P: np.minimum(np.minimum(x(P) - .08, .3 - x(P)), .06 - np.hypot(z(P) - .300, y(P) - .600)), 0)]   # refuelling flap                    # tail cone
    return L

LW = .0045
def panel(m, i, f, mask, fine=None):
    """Cut a strip of +-LW around the line, split along its middle, so that the distance channel is exact there."""
    strip = lambda P: np.minimum(LW - np.abs(f(P)), mask(P))
    if fine: m = refine(m, lambda c, r: strip(c) > -r * 1.1, fine)
    m, p = cut(m, strip, 2e-4); m.fa['ln'][p] = 2 * i + 1; m, q = cut(m, lambda P: f(P) * np.clip(1 + strip(P) / 4e-4, 0, 1), 1e-4); m.fa['ln'][q & (m.fa['ln'] == 2 * i + 1)] = 2 * i + 2; return m
def line_distance(m, L):
    d = np.ones(len(m.v)); e = 1e-4
    for f, mask, _ in L:
        G = np.stack([f(m.v + np.eye(3)[a] * e) - f(m.v - np.eye(3)[a] * e) for a in range(3)], 1) / (2 * e); G -= (G * m.n).sum(1)[:, None] * m.n; q = np.abs(f(m.v)) / np.maximum(np.linalg.norm(G, axis=1), .3) / .016; d = np.where(mask(m.v) > -1e-4, np.minimum(d, q), d)
    return d

def finish(m, L=(), err=1.5e-4, maxlen=.09, field=None, sym=False, imp=None, bw=100.):
    """Region-aware simplification, exact normals from the field when there is one, then vertices split by colour."""
    rid = np.unique(m.fa['col'] * 65536 + m.fa['ln'] * 64 + m.fa['part'], return_inverse=True)[1].ravel(); o = np.array([np.nonzero(rid == i)[0][0] for i in range(rid.max() + 1)]); fa = {k: a[o] for k, a in m.fa.items()}
    V, F, N, R = simplify(m.v, m.f, m.n, 0, err, maxlen, bw, sym=sym, rid=rid, imp=imp)
    if field:
        fld, T = field; P = project(fld, T, V, 1e-3, 2); far = np.linalg.norm(P - V, axis=1) > 1.6 * err; P[far] = V[far]      # in thin walls the projection can jump to the other side
        if sym: P[np.abs(V[:, 0]) < 1e-7, 0] = 0
        X = lambda Q: np.cross(Q[F[:, 1]] - Q[F[:, 0]], Q[F[:, 2]] - Q[F[:, 0]]); i = np.unique(F[(X(P) * X(V)).sum(1) <= 0]); P[i] = V[i]
        r = settle(field_normals(fld, T, P, F, sym), err)
    else: r = settle(Mesh(V, F, N), err)
    r.fa = {k: a[R] for k, a in fa.items()}; r, _ = split_by(r, r.fa['col'] * 64 + r.fa['part']); vc = np.empty(len(r.v)); vc[r.f] = r.fa['col'][:, None]; r.at['ci'] = vc[:, None]; r.at['pl'] = np.clip(line_distance(r, L), 0, 1)[:, None] if len(L) else np.ones((len(r.v), 1)); return r

def importance(m):
    """Where the eye goes: cockpit rim, intake lips, nose tip, thin ducts. Hidden inner walls count little."""
    c = m.v[m.f].mean(1); x, y, z = np.abs(c[:, 0]), c[:, 1], c[:, 2]; w = np.ones(len(c)); o = np.array([BD.opening(a, b) for a, b in zip(x, z)]); rim = (np.abs(o) < .055) & (y > YT(z) - .07) & (z > -.86) & (z < .3)
    w[rim] = 14; w[(z > .1) & (z < .36) & (y > .77)] = 6; w[(z < -.28) & (z > -.60) & (x > .27)] = np.maximum(w[(z < -.28) & (z > -.60) & (x > .27)], 4); w[z < -2.28] = 5; w[(z > .15) & (z < .5) & (x > .42) & (y > .50)] = 2; w[(z > .85) & (x > .12) & (y > .38)] = 2; w[z > 1.38] = 3; w[m.fa['part'] == 63] = .05; w[(m.fa['part'] == 63) & rim] = 3; w[(m.fa['part'] != 63) & (m.n[m.f[:, 0], 1] < -.8) & (z > -.5)] = .1; w[(m.fa['part'] != 63) & (m.n[m.f[:, 0], 1] > -.8) & (y < .15) & (z > -.5)] = 2.5; return w

def body_paint(h, err):
    """Right half of the bodywork: dense iso-surface, cut, simplified. Returns painted skin and dark interior."""
    V, A = mesh_sdf(BD.F, BD.TAB, (-.012, .03, -2.46), (.76, .96, 1.62), h, lip=2.2); V, A = clip_x0(BD.F, BD.TAB, V, A); G = grad(BD.F, BD.TAB, V, 5e-4); G /= np.maximum(np.linalg.norm(G, axis=1), 1e-9)[:, None]
    m = start(Mesh(V, A, G), 'blue'); m, inn = cut(m, lambda P: np.maximum(-BD.OUT.pts(P, BD.TAB) - .0062, .0020 - np.abs(BD.duct(P))), 2e-4); m.fa['part'][inn] = 63; L = lines(); m = body_zones(m)
    for i, (f, k, *_) in enumerate(L): m = panel(m, i, f, k)
    m.fa['ln'][m.fa['part'] == 63] = 0; m.fa['col'][m.fa['part'] == 63] = PAL['black']
    m = finish(m, L, err, .11, (BD.F, BD.TAB), True, importance(m), bw=30.); i = m.fa['part'] == 63; return m.pick(~i), m.pick(i), join([fasteners(m.pick(~i), L), stickers()])

# ------------------------------------------------------------------ fasteners and small stickers: textured patches on the trim sheet
def patch(c, n, r, reg, u=None, k=8):
    """Tiny disc with a drawn screw head."""
    a = np.linspace(0, 2 * np.pi, k, endpoint=False) + np.pi / k; u = np.cross(n, [.3, .9, .2] if u is None else u); u /= np.linalg.norm(u); w = np.cross(n, u); q = np.stack([np.cos(a), np.sin(a)], 1) / np.cos(np.pi / k); P = c + (u * q[:, :1] + w * q[:, 1:]) * r; V = np.r_[P, c[None]] + n * .0005
    f = np.stack([np.arange(k), (np.arange(k) + 1) % k, np.full(k, k)], 1); return Mesh(V, f, np.tile(n, (k + 1, 1)), uv=sticker_uv(reg, np.r_[q * .5 + .5, [[.5, .5]]]))
def fasteners(m, L):
    out = []
    for f, mask, gap in L:
        if not gap: continue
        g = f(m.v) - .0105; e = np.unique(np.sort(np.r_[m.f[:, [0, 1]], m.f[:, [1, 2]], m.f[:, [2, 0]]], 1), axis=0); e = e[g[e[:, 0]] * g[e[:, 1]] < 0]; t = (g[e[:, 0]] / (g[e[:, 0]] - g[e[:, 1]]))[:, None]; P = m.v[e[:, 0]] * (1 - t) + m.v[e[:, 1]] * t; N = m.n[e[:, 0]] * (1 - t) + m.n[e[:, 1]] * t; N /= np.linalg.norm(N, axis=1)[:, None]
        ok = (mask(P) > .008) & (P[:, 0] > .004) & (P[:, 1] > .14); P, N = P[ok], N[ok]
        if not len(P): continue
        # walk along the line: nearest-neighbour chain, one fastener every `gap` metres
        left = list(range(len(P))); cur = int(np.argmax(P[:, 1] - 2 * P[:, 0])); left.remove(cur); d = gap / 2
        while left:
            D = np.linalg.norm(P[left] - P[cur], axis=1); j = int(D.argmin())
            if D[j] > .10: break
            d += D[j]; cur = left.pop(j)
            if d >= gap: out.append(patch(P[cur], N[cur], .0048, 'screw')); d = 0.
    return join(out)
def sticker(c, u, w, h, reg, k=3):
    """Small label wrapped onto the body near c (metres), reading along u."""
    c = np.array(c, float); P = project(BD.F, BD.TAB, c[None], 2e-3, 12); G = grad(BD.F, BD.TAB, P, 5e-4); n = G[0] / np.linalg.norm(G[0]); u = np.array(u, float); u -= (u @ n) * n; u /= np.linalg.norm(u); v = np.cross(n, u); s, t = np.meshgrid(np.linspace(0, 1, k), np.linspace(0, 1, k), indexing='ij'); Q = P[0] + u * ((s.reshape(-1, 1) - .5) * w) + v * ((t.reshape(-1, 1) - .5) * h); Q = project(BD.F, BD.TAB, Q, 2e-3, 6); G = grad(BD.F, BD.TAB, Q, 5e-4); G /= np.linalg.norm(G, axis=1)[:, None]
    i = np.arange(k * k).reshape(k, k); a, b, c_, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel(); return Mesh(Q + G * .0006, np.r_[np.stack([a, b, c_], 1), np.stack([a, c_, d], 1)], G, uv=sticker_uv(reg, np.stack([s.ravel(), t.ravel()], 1)))
def stickers():
    b = (0, 0, -1); return join([sticker((.225, .600, -.985), b, .030, .030, 'flash'), sticker((.235, .597, -.945), b, .030, .030, 'estop'), sticker((.13, .70, .335), b, .034, .034, 'estop'), sticker((.60, .500, -.10), (0, 0, -1), .060, .015, 'nostep'), sticker((.115, .47, -1.605), b, .046, .0115, 'jack'), sticker((.66, .27, .16), b, .050, .0125, 'nostep')])

# ------------------------------------------------------------------ decals. ATLAS: name -> pixel rectangle in a 2048 sheet (drawn by js/car/textures.js)
ATLAS = dict(trento=[0, 0, 1536, 300], bondone=[0, 300, 1280, 210], eagle=[0, 512, 1024, 640], ten=[1024, 512, 512, 440], ten2=[1536, 612, 512, 340], v10=[1536, 0, 512, 260], fersina=[1280, 300, 768, 130], adige=[1280, 430, 512, 82], tyrebrand=[1536, 512, 512, 100], trento2=[0, 1152, 2048, 270], brand2=[0, 1482, 1024, 160], marzola=[1024, 952, 512, 100], calisio=[1536, 952, 512, 100], vigolana=[1024, 1052, 512, 100], tn=[1536, 1052, 512, 100])
def cut_rect(m, q, w, h, depth, n, face):
    """Conforming cut along a projected rectangle: corners become vertices, then edges crossing a side are split. Returns mesh, inside flags."""
    fn = np.cross(m.v[m.f[:, 1]] - m.v[m.f[:, 0]], m.v[m.f[:, 2]] - m.v[m.f[:, 0]]); a, b, c = q(m.v); A, Bb, C = a[m.f], b[m.f], c[m.f]
    m.fa['_c'] = ((fn @ n > face * np.linalg.norm(fn, axis=1)) & (np.abs(C).min(1) < depth) & (A.min(1) < w / 2) & (A.max(1) > -w / 2) & (Bb.min(1) < h / 2) & (Bb.max(1) > -h / 2)).astype(np.int64)
    for p in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        a, b, c = q(m.v); i = np.nonzero(m.fa['_c'])[0]; f = m.f[i]; x0, y0, x1, y1, x2, y2 = a[f[:, 0]] - p[0], b[f[:, 0]] - p[1], a[f[:, 1]] - p[0], b[f[:, 1]] - p[1], a[f[:, 2]] - p[0], b[f[:, 2]] - p[1]; D = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0); D = np.where(np.abs(D) < 1e-14, 1e-14, D); w0 = (x1 * y2 - x2 * y1) / D; w1 = (x2 * y0 - x0 * y2) / D; w2 = 1 - w0 - w1; ok = np.nonzero(np.minimum(np.minimum(w0, w1), w2) > 1e-4)[0]
        if not len(ok): continue
        zc = (w0 * c[f[:, 0]] + w1 * c[f[:, 1]] + w2 * c[f[:, 2]])[ok]; j = ok[np.abs(zc).argmin()]; k = i[j]; W = np.array([w0[j], w1[j], w2[j]]); t = m.f[k].copy(); nv = len(m.v); L = lambda z: np.r_[z, (W @ z[t])[None]]
        m.v, m.n = L(m.v), L(m.n); m.n[-1] /= np.linalg.norm(m.n[-1]); m.at = {y: L(z) for y, z in m.at.items()}; m.f = np.r_[m.f, [[t[1], t[2], nv], [t[2], t[0], nv]]]; m.f[k] = [t[0], t[1], nv]; m.fa = {y: np.r_[z, [z[k], z[k]]] for y, z in m.fa.items()}
    for ax, sg in ((0, -1), (0, 1), (1, -1), (1, 1)):
        P = q(m.v); d = P[ax] - sg * (w, h)[ax] / 2; l = P[1 - ax]; lim = (h, w)[ax] / 2 + 1e-6; f = m.f[m.fa['_c'] > 0]; e = np.unique(np.sort(np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1), axis=0); d0, d1 = d[e[:, 0]], d[e[:, 1]]; x = (d0 * d1 < 0) & (np.abs(d0) > 2e-6) & (np.abs(d1) > 2e-6); e, d0, d1 = e[x], d0[x], d1[x]; t = d0 / (d0 - d1); y = l[e[:, 0]] + (l[e[:, 1]] - l[e[:, 0]]) * t; x = np.abs(y) < lim; m = split_edges(m, e[x], t[x])
    a, b, c = q(m.v[m.f].mean(1)); ins = (m.fa.pop('_c') > 0) & (np.abs(a) < w / 2) & (np.abs(b) < h / 2) & (np.abs(c) < depth); return m, ins

def decal(m, name, o, u, v, w, depth, face=.10, h=None, mirror=False, part=None):
    """Project an atlas picture (width w metres) onto the faces around o; u = reading direction, v = up."""
    r = ATLAS[name]; u = np.array(u, float); u /= np.linalg.norm(u); v = np.array(v, float); v -= (v @ u) * u; v /= np.linalg.norm(v); n = np.cross(u, v); o = np.array(o, float); h = h or w * r[3] / r[2]; q = lambda P: ((P - o) @ u, (P - o) @ v, (P - o) @ n)
    ok = np.isin(m.fa['part'], [PART[p] for p in part.split()]); rest = m.pick(~ok); m, ins = cut_rect(m.pick(ok), q, w, h, depth, n, face)
    if not ins.any(): print('decal', name, 'missed'); return join([m, rest])
    a, b = m.pick(~ins), m.pick(ins); s, t, _ = q(b.v); s = -s if mirror else s; b.at['uv'] = np.stack([(r[0] + (s / w + .5) * r[2]) / 2048, 1 - (r[1] + (.5 - t / h) * r[3]) / 2048], 1); return join([a, b, rest])
def sides(m, name, o, w, depth, up=(0, 1, 0), dir_=(0, 0, -1), flip=False, **k):
    """Same picture on both sides of the car, readable on each: tail to nose on the right, nose to tail on the left (or mirrored when flip)."""
    X = np.array([-1, 1, 1.]); o = np.array(o, float); d = np.array(dir_, float); up = np.array(up, float); return decal(decal(m, name, o, d, up, w, depth, **k), name, o * X, -d * X, up * X, w, depth, mirror=flip, **k)

# ------------------------------------------------------------------ painted parts other than the body
def part_paint(m, k):
    """m: raw part (one side or whole)."""
    K = np.concatenate([np.round(m.v / 2e-6), np.round(m.n * 300)], 1).astype(np.int64); _, i, inv = np.unique(K, axis=0, return_index=True, return_inverse=True); f = inv.ravel()[m.f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    base = dict(fwflap='yellow', rwflap='yellow', flipplate='yellow', mirror='yellow', winglet='yellow', wingletplate='blue', nosecam='black').get(k, 'blue'); m = start(Mesh(m.v[i], f, m.n[i]), base); m.fa['part'][:] = PART[k]
    if k in ('bead', 'mirror'): m.at['ci'] = np.full((len(m.v), 1), float(PAL[base])); m.at['pl'] = np.ones((len(m.v), 1)); return m        # already as light as it can be
    zy = lambda *p: (lambda Q: feather(Q[:, 2], Q[:, 1], p)); fine = .011
    if k == 'fwplate': m = zone(m, zy((-2.60, .06, .045), (-2.45, .085, .050), (-2.3, .135, .048), (-2.12, .215, .036), (-1.93, .325, .012)), 'yellow', fine=fine)
    if k == 'rwplate': m = zone(m, lambda Q: np.maximum(zy((1.70, .26, .10), (1.84, .34, .085), (1.96, .46, .062), (2.06, .62, .034), (2.12, .78, .0))(Q), zy((1.60, .50, .045), (1.70, .555, .037), (1.80, .628, .020), (1.885, .702, .0))(Q)), 'yellow', fine=fine)
    if k == 'board': m = zone(m, zy((-1.25, .13, .05), (-1.05, .15, .055), (-.85, .165, .050), (-.65, .19, .034), (-.45, .245, .0)), 'yellow', fine=fine)
    return finish(m, (), 1.3e-4 if k in ('rwplate', 'fwplate') else 2.0e-4, .16)

def decals(m, fine=True):
    """All pictures; fine=False leaves out the small ones."""
    m.at['uv'] = np.tile([.9999, .0001], (len(m.v), 1)); s, c = .5, .866
    m = sides(m, 'trento', (.67, .408, -.030), .60, .20, part='body')                         # side pod flanks
    m = sides(m, 'eagle', (.10, .662, .650), .53, .115, dir_=(0, .30, -1), flip=True, part='body')   # engine cover
    m = sides(m, 'fersina', (.25, .530, -.885), .38, .12, dir_=(0, -.13, -1), part='body')    # tub, ahead of the mirrors
    m = decal(m, 'ten', (0, .45, -1.900), (-1, 0, 0), (0, .24, 1), .150, .12, part='body')     # nose, read from the front
    m = sides(m, 'ten2', (.497, .795, 1.945), .155, .02, part='rwplate')                      # rear wing end plates, outside
    m = sides(m, 'ten2', (.684, .285, -2.155), .105, .05, part='fwplate')
    m = decal(m, 'trento2', (0, .855, 2.004), (1, 0, 0), (0, s, c), .76, .05, part='rwflap'); m = decal(m, 'trento2', (0, .846, 1.988), (-1, 0, 0), (0, s, c), .90, .05, part='rwflap')
    m = decal(m, 'bondone', (0, .762, 1.785), (-1, 0, 0), (0, .16, 1), .62, .05, part='rwmain')
    for x in (-.40, .40): m = decal(m, 'bondone', (x, .145, -2.345), (-1, 0, 0), (0, .14, 1), .44, .06, part='fwmain')
    m = sides(m, 'adige', (.6895, .300, 1.035), .22, .03, dir_=(0, -.80, -1), up=(0, 1, -.8), part='flipplate')
    if not fine: return m
    m = sides(m, 'v10', (.08, .52, 1.16), .16, .058, dir_=(0, .25, -1), part='body')
    m = sides(m, 'vigolana', (.497, .362, 2.018), .104, .03, part='rwplate')
    m = sides(m, 'tyrebrand', (.690, .098, -2.27), .20, .05, part='fwplate')
    m = sides(m, 'marzola', (.318, .322, -.965), .170, .06, dir_=(-.30, .0, -1), face=.3, part='board')
    m = sides(m, 'calisio', (.29, .606, -.02), .24, .12, dir_=(0, -.06, -1), part='body')
    m = sides(m, 'tn', (.20, .385, -1.06), .15, .12, dir_=(0, .05, -1), part='body')
    return m
