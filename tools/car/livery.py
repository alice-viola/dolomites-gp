"""Paint scheme: the zones of all liveries cut into one mesh with crisp edges, panel lines as a distance channel, decal placement."""
import math
import numpy as np
from scipy.interpolate import PchipInterpolator
from geo import *
import body as BD
from trim import sticker_uv
# Paint slots: every zone of the car has its own slot, a livery (js/car/liveries.js) gives each slot a colour and a metalness. The values here are only the fallback.
SLOT = dict(top=('#b4bac3', .75), cover=('#b4bac3', .75), spine=('#b4bac3', .75), ring=('#d9dce0', .85), edge=('#d3121a', 0), line=('#0b0d12', .3), flank=('#0b0d12', .3), deck=('#0b0d12', .3), pod=('#0b0d12', .3), low=('#0b0d12', .3), sweep=('#0b0d12', .3),
            fwmain=('#0b0d12', .3), fwflap=('#0b0d12', .3), fwplate=('#0b0d12', .3), fwplate2=('#0b0d12', .3), rwmain=('#0b0d12', .3), rwflap=('#0b0d12', .3), rwplate=('#0b0d12', .3), rwplate2=('#0b0d12', .3), rwbeam=('#0b0d12', .3), board=('#0b0d12', .3), flip=('#0b0d12', .3), flipplate=('#0b0d12', .3), winglet=('#0b0d12', .3), wingletplate=('#0b0d12', .3), mirror=('#0b0d12', .3), bead=('#0b0d12', .3),
            helm=('#eceef0', 0), helm2=('#12236e', .2), helmsep=('#c4c8ce', .3), suit=('#cfcdc6', 0), suit1=('#17181b', 0), suit2=('#d3121a', 0), belt=('#17181b', 0),
            black=('#0c0c0e', 0), visor=('#0d0f16', 0), suitdark=('#141417', 0), suede=('#26272b', 0), glove=('#15171d', 0), pad=('#17191e', 0))
HEX = {k: v[0] for k, v in SLOT.items()}; PAL = {k: i for i, k in enumerate(SLOT)}; PALETTE = list(HEX.values()); METAL = [v[1] for v in SLOT.values()]
PART = dict(body=0, fwmain=1, fwflap=2, fwplate=3, rwmain=4, rwflap=5, rwplate=6, board=7, flip=8, flipplate=9, winglet=10, mirror=11, nosecam=12, wingletplate=13, bead=14, rwbeam=15)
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
    """Colour everything where fn > 0, with a separation line of width sep around it."""
    for g, c in (((lambda P: fn(P) + sep), 'helmsep'), (fn, col)) if sep else ((fn, col),):
        if fine: m = refine(m, lambda q, r: np.abs(g(q)) < r * 1.1, fine)
        m, p = cut(m, g, 2e-4); m.fa['col'][p] = PAL[c]
    return m

# ------------------------------------------------------------------ body zones
lin = lambda *p: (lambda z, q=np.array(p, float): PchipInterpolator(q[:, 0], q[:, 1])(np.clip(z, q[0, 0], q[-1, 0])))
YB = lin((-2.262, .243), (-2.2, .260), (-2.1, .288), (-1.9, .333), (-1.7, .377), (-1.5, .421), (-1.3, .463), (-1.1, .503), (-.9, .545), (-.7, .592), (-.5, .632), (-.3, .640), (-.1, .632), (.1, .614), (.3, .588), (.5, .552), (.7, .508), (.9, .460), (1.1, .412), (1.35, .350), (1.6, .29))      # shoulder line: lower border of the nose top, cockpit sides and engine cover
YD = lambda z: np.interp(z, Z0 + DZ * np.arange(NZ), BD.TAB[BD.R['yP']]) - .026      # just under the upper edge of the side pods
YL = lin((-.50, .300), (-.31, .235), (.0, .152), (.25, .122), (.45, .124), (.60, .160), (.75, .232), (.90, .322), (1.05, .400), (1.3, .46))      # lower border of the pod flank, rising with the bottle shape
def onskin(fn):
    """The same border, but measured along the surface: fn divided by its slope on the skin."""
    def g(P):
        e = 2e-4; n = grad(BD.F, BD.TAB, P, 5e-4); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; G = np.stack([fn(P + np.eye(3)[a] * e) - fn(P - np.eye(3)[a] * e) for a in range(3)], 1) / (2 * e); G -= (G * n).sum(1)[:, None] * n; return fn(P) / np.maximum(np.linalg.norm(G, axis=1), .12)
    return g
def body_zones(m):
    x, y, z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2]); behind = lambda P: np.minimum(z(P) + .50, np.maximum(x(P) - .33, z(P) + .30))
    m = zone(m, behind, 'pod', 0); m = zone(m, lambda P: np.minimum(YL(z(P)) - y(P), behind(P)), 'low', 0)
    m = zone(m, lambda P: np.minimum(feather(z(P), y(P), [(-.42, .292, 0), (-.15, .276, .018), (.15, .278, .032), (.45, .306, .040), (.75, .345, .034), (1.05, .388, .020), (1.30, .420, 0)]), behind(P)), 'sweep', 0)
    m = zone(m, lambda P: np.minimum(y(P) - YD(z(P)), np.minimum(z(P) + .50, np.maximum(x(P) - .20, z(P) + .40))), 'deck', 0)
    bd = lambda P: y(P) - YB(z(P)); sk = onskin(bd); we = lin((-2.262, .030), (-2.15, .021), (-2.0, .0135), (-1.8, .0105), (-1.4, .0090), (-1.15, .0075), (-.95, .0065))
    m = zone(m, bd, 'top', 0); m = zone(m, lambda P: np.minimum(np.minimum(sk(P) + we(z(P)), -bd(P)), -.95 - z(P)), 'edge', 0); m = zone(m, lambda P: np.minimum(np.minimum(sk(P) + .0065, -bd(P)), np.minimum(z(P) + .95, 1.40 - z(P))), 'line', 0)
    m = zone(m, lambda P: np.minimum(bd(P), z(P) - .135 - .42 * (y(P) - .64)), 'cover', 0)
    ts = lin((.1, .060), (.34, .052), (.6, .036), (.95, .022), (1.36, .012)); m = zone(m, lambda P: np.minimum(ts(z(P)) - (YS(z(P)) - y(P)), np.minimum(z(P) - .24, 1.42 - z(P))), 'spine', 0)
    return zone(m, lambda P: np.minimum(.0200 - (z(P) - .185 - .22 * np.maximum(y(P) - .82, -.05)), y(P) - .802), 'ring', 0)

# ------------------------------------------------------------------ panel gaps: (implicit function, region mask)
def lines():
    x, y, z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2])
    def rr(cx, cz, a, b, r):   # rounded rectangle in plan
        def f(P): qx, qz = np.abs(x(P) - cx) - a + r, np.abs(z(P) - cz) - b + r; return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - r
        return f
    top = lambda P: (y(P) > YT(z(P)) - .05) * 1. - .5
    L = [(lambda P: z(P) + 1.655 + .10 * (y(P) - .4), lambda P: np.minimum(z(P) + 1.9, y(P) - .30), .048),                                         # nose cone joint
         (rr(0, -1.36, .062, .135, .022), lambda P: np.minimum(top(P), -z(P) - 1.1), .062),                                  # dash hatch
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
    w[rim] = 14; w[(z > .1) & (z < .30) & (y > .79)] = 6; w[(z < -.28) & (z > -.60) & (x > .27)] = np.maximum(w[(z < -.28) & (z > -.60) & (x > .27)], 4); w[z < -2.15] = 5; w[(z > .85) & (x > .12) & (y > .38)] = 2; w[z > 1.38] = 3; w[m.fa['part'] == 63] = .05; w[(m.fa['part'] == 63) & rim] = 3; w[(m.fa['part'] != 63) & (m.n[m.f[:, 0], 1] < -.8) & (z > -.5)] = .1; w[(m.fa['part'] != 63) & (m.n[m.f[:, 0], 1] > -.8) & (y < .15) & (z > -.5)] = 2.5; return w

def body_paint(h, err):
    """Right half of the bodywork: dense iso-surface, cut, simplified. Returns painted skin and dark interior."""
    V, A = mesh_sdf(BD.F, BD.TAB, (-.012, .03, BD.ZN - .03), (.76, 1.03, 1.62), h, lip=2.2); V, A = clip_x0(BD.F, BD.TAB, V, A); G = grad(BD.F, BD.TAB, V, 5e-4); G /= np.maximum(np.linalg.norm(G, axis=1), 1e-9)[:, None]
    m = start(Mesh(V, A, G), 'flank'); m, inn = cut(m, lambda P: -BD.OUT.pts(P, BD.TAB) - .0062, 2e-4); m.fa['part'][inn] = 63; L = lines(); m = body_zones(m)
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
def skin_x(y, z):
    """Outermost x of the bodywork at (y, z)."""
    x = np.linspace(.02, .74, 1500); d = BD.F.pts(np.stack([x, np.full(1500, y), np.full(1500, z)], 1), BD.TAB); i = np.nonzero(d < 0)[0]; return float(x[i[-1]]) + .00024
def stickers():
    b = (0, 0, -1); at = lambda y, z: (skin_x(y, z), y, z)
    return join([sticker(at(.496, -.985), b, .028, .028, 'flash'), sticker(at(.503, -.945), b, .028, .028, 'estop'), sticker(at(.735, .345), b, .030, .030, 'estop'), sticker(at(.500, .02), b, .055, .0138, 'nostep'), sticker(at(.355, -1.70), b, .042, .0105, 'jack'), sticker(at(.24, .22), b, .046, .0115, 'nostep')])

# ------------------------------------------------------------------ decals. ATLAS: name -> pixel rectangle in a 2048 sheet (drawn by js/car/textures.js)
ATLAS = dict(big=[0, 0, 2048, 404], fade=[0, 404, 1400, 64], flank=[0, 468, 1400, 330], num=[1400, 404, 340, 440], num2=[1740, 404, 308, 340], cover=[0, 798, 1400, 622], emblem=[1400, 844, 256, 256], deck=[1656, 744, 392, 356], nose1=[1400, 1100, 648, 160], nose2=[1400, 1260, 648, 160], flap=[0, 1420, 1024, 200], fplate=[1024, 1420, 1024, 200], rplate=[0, 1620, 700, 428], mirror=[700, 1620, 420, 150], board=[700, 1770, 640, 278], beam=[1340, 1620, 708, 110], v10=[1340, 1730, 400, 250], name=[1740, 1730, 308, 90], small=[1740, 1820, 308, 90])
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
    m = start(Mesh(m.v[i], f, m.n[i]), k); m.fa['part'][:] = PART[k]
    if k in ('bead', 'mirror'): m.at['ci'] = np.full((len(m.v), 1), float(PAL[k])); m.at['pl'] = np.ones((len(m.v), 1)); return m        # already as light as it can be
    if k == 'fwplate': m = zone(m, lambda Q: .186 + .03 * (Q[:, 2] + 2.57) - Q[:, 1], 'fwplate2', 0, fine=.011)
    if k == 'rwplate': m = zone(m, lambda Q: .650 - Q[:, 1], 'rwplate2', 0, fine=.011)
    return finish(m, (), 1.3e-4 if k in ('rwplate', 'fwplate') else 2.0e-4, .16)

def decals(m, fine=True):
    """All pictures; fine=False leaves out the small ones."""
    m.at['uv'] = np.tile([.9999, .0001], (len(m.v), 1)); s, c = math.sin(math.radians(29)), math.cos(math.radians(29))
    m = sides(m, 'flank', (.66, .404, -.085), .62, .20, part='body')                                   # side pod flanks
    m = sides(m, 'cover', (.10, .715, .660), .60, .115, dir_=(0, .36, -1), part='body')               # engine cover
    m = decal(m, 'num', (0, .57, -1.005), (-1, 0, 0), (0, .22, 1), .145, .12, h=.215, part='body')            # nose, read from the front and stretched for that flat angle: number, two words, emblem
    m = decal(m, 'nose1', (0, .45, -1.580), (-1, 0, 0), (0, .25, 1), .165, .12, h=.108, part='body')
    m = decal(m, 'emblem', (0, .33, -2.030), (-1, 0, 0), (0, .30, 1), .085, .12, h=.130, part='body')
    y0, z0 = .796 + .097 * s, 1.866 + .097 * c
    m = decal(m, 'big', (0, y0 - .012, z0 + .004), (1, 0, 0), (0, s, c), .97, .05, h=.187, part='rwflap'); m = decal(m, 'big', (0, y0 + .012, z0 - .004), (-1, 0, 0), (0, s, c), .97, .05, h=.187, part='rwflap')
    m = decal(m, 'fade', (0, .735, 1.765), (1, 0, 0), (0, .30, 1), .97, .075, face=.02, h=.262, part='rwmain'); m = decal(m, 'fade', (0, .745, 1.765), (-1, 0, 0), (0, .16, 1), .97, .075, face=.02, h=.262, part='rwmain')
    m = sides(m, 'rplate', (.497, .684, 1.868), .290, .02, part='rwplate')                             # rear wing end plates, outside
    m = sides(m, 'flap', (.372, .285, -2.125), .340, .07, dir_=(-1, 0, 0), up=(0, .50, 1), face=.2, part='fwflap')
    m = sides(m, 'fplate', (.676, .252, -2.235), .400, .06, part='fwplate')
    if not fine: return m
    m = decal(m, 'nose2', (0, .40, -1.830), (-1, 0, 0), (0, .25, 1), .135, .12, h=.092, part='body')
    m = sides(m, 'deck', (.470, .56, -.130), .250, .12, dir_=(-1, 0, 0), up=(0, .12, 1), face=.5, part='body')
    m = sides(m, 'board', (.340, .400, -.870), .190, .08, dir_=(-.50, .0, -1), face=.3, part='board')
    m = sides(m, 'mirror', (.362, .698, -.720), .118, .05, dir_=(-1, 0, .16), up=(0, 1, 0), face=.4, part='mirror')
    m = sides(m, 'beam', (.300, .497, 1.990), .270, .05, dir_=(1, 0, 0), up=(0, .30, .95), face=.2, part='rwbeam')
    m = sides(m, 'num2', (.700, .600, 1.105), .070, .03, part='flipplate')
    m = sides(m, 'v10', (.08, .50, 1.18), .125, .058, dir_=(0, .25, -1), part='body')
    m = sides(m, 'name', (.29, .664, -.20), .132, .12, dir_=(0, -.02, -1), part='body')
    m = sides(m, 'small', (.24, .555, -.76), .120, .12, dir_=(0, -.16, -1), part='body')
    return m
