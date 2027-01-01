"""Smooth line on the real road from the football grounds of Villa Lagarina to the Lago di Cei: centred on the road that the heights and the photo show, kept off the houses, and no turn tighter than RMIN, so that every vehicle gets round the hairpins. The road behind the finish is for braking. -> data/cei/centerline.npz: p t nr psi kap fl fr clear, START, FIN"""
import sys, json, numpy as np; sys.path[:0] = ['tools', 'tools/cei']; import grid, osm, bld; from grid import X0, Z0
from scipy import ndimage as nd, sparse as sp; from scipy.sparse.linalg import splu; from scipy.spatial import cKDTree; from PIL import Image, ImageDraw
def resample(P, ds): s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; q = np.arange(int(s[-1] / ds) + 1) * ds; return np.c_[np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])]
def ortho():
    B = [list(b) for b in grid.blocks(np.load('raw/cei/route.npz')['p'])]; O = {}
    def f(x, z):
        i, j = ((z - Z0) // 512).astype(int), ((x - X0) // 512).astype(int); out = np.full(x.shape + (3,), 128, np.uint8)
        for a, b in {*zip(i.ravel().tolist(), j.ravel().tolist())}:
            if [a, b] not in B: continue
            if (a, b) not in O: O[a, b] = np.asarray(Image.open(grid.photo(a, b)).convert('RGB'))
            m = (i == a) & (j == b); out[m] = O[a, b][np.clip(((z[m] - Z0 - a * 512) * 1.5).astype(int), 0, 767), np.clip(((x[m] - X0 - b * 512) * 1.5).astype(int), 0, 767)]
        return out
    return f
def refine(q, W=5.5, hw=3.2):
    """centre the line on the road that the ground model and the photo show: flat, smooth and not green"""
    n = len(q); t = np.gradient(nd.gaussian_filter1d(q, 3, axis=0, mode='nearest'), axis=0); t /= np.hypot(*t.T)[:, None]; nr = np.c_[-t[:, 1], t[:, 0]]; o = np.arange(-W - hw, W + hw + .01, .25); X = q[:, 0][:, None] + nr[:, 0][:, None] * o; Z = q[:, 1][:, None] + nr[:, 1][:, None] * o
    h = grid.sample(grid.arr('dtm', np.uint32, .5), X, Z, .5) / 100; e = cKDTree(RT['p']).query(q)[1] * 2; br = np.any([(e >= a - 6) & (e <= b + 6) for a, b in BRIDGE], 0); inside = np.any([(e >= a - 8) & (e <= b + 8) for a, b in TUNNEL], 0); h[br] = (grid.sample(grid.arr('dsm', np.uint32, .5), X, Z, .5) / 100)[br]; h = nd.uniform_filter1d(h, 3, axis=0); c = ortho()(X, Z).astype(float); g = nd.uniform_filter1d(np.clip((2 * c[..., 1] - c[..., 0] - c[..., 2]) / (c.sum(-1) + 30) * 9 - .25, 0, 1), 5, axis=0)
    k = int(hw / .25); D = np.arange(k, len(o) - k); cost = np.zeros((n, len(D))); w = np.arange(-k, k + 1) * .25
    for a, i in enumerate(D):
        H = h[:, i - k:i + k + 1]; m = H.mean(1, keepdims=True); b = np.clip(((H - m) * w).sum(1) / (w * w).sum(), -.07, .07)[:, None]; e = np.abs(H - m - b * w); cost[:, a] = np.minimum(e, .4).mean(1) / .08 + 1.3 * g[:, i - k:i + k + 1].mean(1)
    df = grid.sample(grid.arr('df', np.float32, .5), X, Z, .5)[:, D]; wall = np.clip(4.6 - df, 0, 7) ** 2 * .14; tight = df.max(1) < 3.9; cost[tight] *= .3; cost += wall # in the villages: the middle between the houses
    d = o[D]; cost[inside] = .3 * np.abs(d); cost += .012 * d * d; cost = nd.uniform_filter1d(cost, 9, axis=0); F = cost[0].copy(); back = np.zeros(cost.shape, int); nd_ = len(d)
    for i in range(1, n): # cheapest path, at most 0.25 m sideways every 2 m
        c = np.stack([np.r_[1e9, F[:-1]] + .5, F, np.r_[F[1:], 1e9] + .5]); j = c.argmin(0); back[i] = np.arange(nd_) + j - 1; F = c[j, np.arange(nd_)] + cost[i]
    a = np.zeros(n, int); a[-1] = F.argmin()
    for i in range(n - 1, 0, -1): a[i - 1] = back[i][a[i]]
    v = nd.gaussian_filter1d(d[a], 6, mode='nearest'); bad = cost[np.arange(n), a] > 1.6; L, m = nd.label(nd.binary_closing(bad, np.ones(15))); print('line moved sideways: median', np.median(np.abs(v)).round(2), 'max', np.abs(v).max().round(1), 'm; rough places (s):', [(int(i[0] * 2), int(i[-1] * 2), round(float(cost[i, a[i]].mean()), 1)) for i in (np.where(L == z)[0] for z in range(1, m + 1)) if len(i) > 8]); return q + nr * v[:, None]
A0, AS, AF, A1 = 0, 120, 11930, 12410 # metres of the route: first point (the end of Via Giardini), start (between the two football grounds), finish (the shore of the lake), last point
BRIDGE = [(1086, 1098), (2054, 2086), (2314, 2340)] # metres of the route, over three streams: the ground model shows what lies below, the surface model the deck
TUNNEL = [(5580, 5612)] # the road goes through a spur of rock (not on the map): the heights show the rock above, so the line of the map counts
SIDE = [(11480, 0), (11510, 5), (11530, 6), (11550, 8.5), (11562, 8.5), (11572, 5.5), (11585, 0)] # the map lies on the next terrace here: metre of the route, metres to the right
EAVES = [(1362, 26), (2082, 26)] # metre of the route, radius: here the roofs reach over the street, or a bridge passes close to a house, and only the walls count
RT = np.load('raw/cei/route.npz'); own = RT['p'][A0 // 2:A1 // 2].copy(); s_ = np.arange(len(own)) * 2.; d_ = np.gradient(nd.gaussian_filter1d(own, 3, axis=0, mode='nearest'), axis=0); own += np.c_[-d_[:, 1], d_[:, 0]] / np.hypot(*d_.T)[:, None] * np.interp(s_ + A0, *np.array(SIDE).T)[:, None]; RMIN = 9.5
# solid things: houses, and the islands of the roundabouts that the road goes round
B = [b for b in osm.houses() if b['t'].get('building') != 'roof' and not str(b['t'].get('layer', '0')).startswith('-')]; isl = []
for e, t, g in osm.ways('roads', lambda t: t.get('junction') in ('roundabout', 'circular')):
    c = g.mean(0)
    if np.hypot(*(own - c).T).min() < 60 and (g[0] == g[-1]).all(): d = g - c; r = np.hypot(*d.T); isl.append(c + d * np.maximum(0, 1 - 3.6 / r)[:, None]); print('roundabout', c.round(), 'radius', r.mean().round(1))
sm = lambda A, q: grid.sample(A, q[:, 0], q[:, 1], .5); DF = grid.arr('df', np.float32, .5, new=True); SOL = grid.arr('solid', np.uint8, .5, new=True); BB = np.array([[*np.min([r.min(0) for r in b['o']], 0), *np.max([r.max(0) for r in b['o']], 0)] for b in B])
for (x0, z0, x1, z1), (a0, b0, a1, b1) in grid.windows(own, 256, 60, 40):
    w, h = int((a1 - a0) * 2), int((b1 - b0) * 2); im = Image.new('L', (w, h)); dr = ImageDraw.Draw(im); f = lambda r: [((x - a0) * 2, (z - b0) * 2) for x, z in r]
    for k in np.where((BB[:, 0] < a1) & (BB[:, 2] > a0) & (BB[:, 1] < b1) & (BB[:, 3] > b0))[0]: [dr.polygon(f(r), fill=1) for r in B[k]['o']]; [dr.polygon(f(r), fill=0) for r in B[k]['h']]
    for r in isl: dr.polygon(f(r), fill=2)
    a = np.array(im); i, j = grid.cell(a0, b0, .5); q = lambda n: grid.sample(grid.arr(n, np.uint32, .5), a0 + (np.arange(w) + .5)[None] * .5, b0 + (np.arange(h) + .5)[:, None] * .5, .5)
    roof = (q('dsm') - q('dtm') > 260) & nd.binary_dilation(a == 1, iterations=5)
    for m, r in EAVES: u, v = RT['p'][m // 2]; roof &= np.hypot(a0 + (np.arange(w) + .5)[None] * .5 - u, b0 + (np.arange(h) + .5)[:, None] * .5 - v) > r
    a[roof & (a == 0)] = 1 # measured roofs next to the outlines
    s = a > 0; d = (np.minimum(nd.distance_transform_edt(~s), 80) - np.minimum(nd.distance_transform_edt(s), 80)) * .5; i, j = grid.cell(x0, z0, .5); u, v = int((z0 - b0) * 2), int((x0 - a0) * 2); DF[i:i + 512, j:j + 512] = d[u:u + 512, v:v + 512]; SOL[i:i + 512, j:j + 512] = a[u:u + 512, v:v + 512]
def bend(b, R, w3=40., it=60, p=None, U=None):
    """closest line to b whose turns are not tighter than R: least squares with a limit on every second difference. The points slide along b and stay 2 m apart, so that the limit is the same everywhere"""
    B = resample(b, .25); sb = np.arange(len(B)) * .25; T = np.gradient(nd.gaussian_filter1d(B, 4, axis=0, mode='nearest'), axis=0); T /= np.hypot(*T.T)[:, None]; at = lambda A, u: np.c_[np.interp(u, sb, A[:, 0]), np.interp(u, sb, A[:, 1])]; new = p is None; p = resample(b, 2.) if new else p; u = np.linspace(0, sb[-1], len(p)) if new else U; m = 0
    for k in range(it):
        n = len(p)
        if m != n: d2 = sp.diags([1., -2., 1.], [0, 1, 2], shape=(n - 2, n)); d3 = sp.diags([-1., 3., -3., 1.], [0, 1, 2, 3], shape=(n - 3, n)); r = 30.; lu = splu((sp.identity(n) + w3 * d3.T @ d3 + r * d2.T @ d2).tocsc()); z = v = np.zeros((n - 2, 2)); m = n
        for _ in range(3): u = np.maximum.accumulate(np.clip(u + ((p - at(B, u)) * at(T, u)).sum(1) * .7, 0, sb[-1]))
        q = at(B, u); lim = np.hypot(*np.diff(p, axis=0).T).mean() ** 2 / R
        for _ in range(60): p = lu.solve(q + r * d2.T @ (z - v)); e = d2 @ p + v; z = e * np.minimum(1, lim / np.maximum(np.hypot(*e.T)[:, None], 1e-9)); v = e - z
        p[0], p[-1] = B[0], B[-1]; l = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; g = np.linspace(0, l[-1], round(l[-1] / 2) + 1); p = np.c_[np.interp(g, l, p[:, 0]), np.interp(g, l, p[:, 1])]; u = np.interp(g, l, u)
    return p, at(B, u), u
def swing(p, R, most=4.):
    """the narrowest hairpins are opened outwards, where the real road is widest: every bend tighter than R moves out by what is missing"""
    p = resample(p, 1.); t = np.gradient(nd.gaussian_filter1d(p, 2.5, axis=0, mode='nearest'), axis=0); t /= np.hypot(*t.T)[:, None]; k = nd.gaussian_filter1d(np.gradient(np.unwrap(np.arctan2(t[:, 1], t[:, 0]))), 3); o = np.clip(R - 1 / np.maximum(np.abs(k), 1e-6), 0, most); f = lambda m: nd.gaussian_filter1d(nd.maximum_filter1d(o * m, 13), 4); return p + np.c_[-t[:, 1], t[:, 0]] * (f(k < 0) - f(k > 0))[:, None]
def tight(b, R):
    """step by step to the wanted radius, else the line jumps across a hairpin"""
    p = u = None
    for r in np.arange(5., R, .5): p, q, u = bend(b, r, it=25, p=p, U=u)
    return bend(b, R, it=60, p=p, U=u)
raw = own.copy(); own = tight(own, 7.)[0]; own = refine(own, W=7.); base = resample(swing(own, RMIN + 1.5), 2.); n = len(base); need = 4.
G = lambda q: np.c_[sm(DF, q + [.5, 0]) - sm(DF, q - [.5, 0]), sm(DF, q + [0, .5]) - sm(DF, q - [0, .5])]
p, q, u = tight(base, RMIN); B0 = resample(base, .25); u0 = np.arange(len(B0)) * .25
for it in range(12): # houses push the line away, the rest of it follows
    b = B0.copy() if not it else b
    c = p[cKDTree(p).query(b)[1]]; m = nd.gaussian_filter1d(np.clip(np.clip(need - sm(DF, c), 0, 4)[:, None] * .5, 0, .6) * G(c), 6., axis=0); b = b + m; l = np.r_[0, np.cumsum(np.hypot(*np.diff(b, axis=0).T))]; u = np.interp(u, u0, l); u0 = l; p, q, u = bend(b, RMIN, it=8, p=p, U=u)
p, q, u = bend(b, RMIN, it=40, p=p, U=u); q = cKDTree(B0).query(p)[0]; print('line moved from the middle of the road: median', np.median(q).round(2), 'most', [(int(i * 2), round(float(q[i]), 1)) for i in range(20, len(p) - 20) if q[i] > 1.2 and q[i] == q[i - 20:i + 21].max()])
P = resample(p, .05); l = (len(P) - 1) * .05; P = resample(P, l / round(l))[:round(l)]
t = np.gradient(P, axis=0); t /= np.hypot(*t.T)[:, None]; psi = np.unwrap(np.arctan2(t[:, 0], -t[:, 1])); kap = nd.gaussian_filter1d(np.gradient(psi), 2); nr = np.c_[-t[:, 1], t[:, 0]]; n = len(P); clear = sm(DF, P); from scipy.spatial import cKDTree; KT = cKDTree(P); at = lambda m: int(KT.query(RT['p'][m // 2])[1]); START, FIN = at(AS), at(AF)
print('length', n, 'start', START, 'finish', FIN, 'min radius', (1 / np.abs(kap).max()).round(1)); g = np.where(clear < 3.4)[0]; g = np.split(g, np.where(np.diff(g) > 3)[0] + 1) if len(g) else []; print('closer than 3.4 m to a wall:', [(int(a[0]), int(a[-1]), round(float(clear[a].min()), 1)) for a in g])
print('tight corners (s, radius, + right):', [(i, round(1 / kap[i])) for i in range(20, n - 20) if abs(kap[i]) > 1 / 13 and abs(kap[i]) == np.abs(kap[i - 20:i + 21]).max()])
def ray(sg, m=14):
    out = np.full(n, float(m)); st = np.arange(0, m, .25); V = np.stack([SOL[grid.cell(*(P + nr * sg * a).T, .5)] for a in st]) > 0; h = V.any(0); out[h] = st[V.argmax(0)[h]]; return out
np.savez('data/cei/centerline.npz', p=P, t=t, nr=nr, psi=psi, kap=kap, fl=ray(-1), fr=ray(1), clear=clear, START=START, FIN=FIN)
