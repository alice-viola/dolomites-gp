"""Smooth line through the real streets from the regional border to Torbole (elastic band kept off houses and roundabout islands); inside tunnels the line of the map, because the heights and the photo show the mountain above. 520 m of the lake front behind the finish are for braking. -> data/garda/centerline.npz: p t nr psi kap fl fr clear, FIN (metre of the finish), parts (structures of the map in metres of this line)"""
import sys, json, numpy as np; sys.path[:0] = ['tools', 'tools/garda']; import grid, osm, bld; from grid import X0, Z0
from scipy import ndimage as nd, sparse as sp; from scipy.sparse.linalg import splu; from PIL import Image, ImageDraw
def resample(P, ds): s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; q = np.arange(int(s[-1] / ds) + 1) * ds; return np.c_[np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])]
def ortho():
    B = [list(b) for b in grid.blocks(np.load('raw/garda/route.npz')['p'])]; O = {}
    def f(x, z):
        i, j = ((z - Z0) // 512).astype(int), ((x - X0) // 512).astype(int); out = np.full(x.shape + (3,), 128, np.uint8)
        for a, b in {*zip(i.ravel().tolist(), j.ravel().tolist())}:
            if [a, b] not in B: continue
            if (a, b) not in O: O[a, b] = np.asarray(Image.open(grid.photo(a, b)).convert('RGB'))
            m = (i == a) & (j == b); out[m] = O[a, b][np.clip(((z[m] - Z0 - a * 512) * 1.5).astype(int), 0, 767), np.clip(((x[m] - X0 - b * 512) * 1.5).astype(int), 0, 767)]
        return out
    return f
def refine(q, inside, W=5.5, hw=3.2):
    """centre the line on the road that the ground model and the photo show: flat, smooth and not green"""
    n = len(q); t = np.gradient(nd.gaussian_filter1d(q, 3, axis=0, mode='nearest'), axis=0); t /= np.hypot(*t.T)[:, None]; nr = np.c_[-t[:, 1], t[:, 0]]; o = np.arange(-W - hw, W + hw + .01, .25); X = q[:, 0][:, None] + nr[:, 0][:, None] * o; Z = q[:, 1][:, None] + nr[:, 1][:, None] * o
    h = grid.sample(grid.arr('dtm', np.uint16, .5), X, Z, .5) / 100; h = nd.uniform_filter1d(h, 3, axis=0); c = ortho()(X, Z).astype(float); g = nd.uniform_filter1d(np.clip((2 * c[..., 1] - c[..., 0] - c[..., 2]) / (c.sum(-1) + 30) * 9 - .25, 0, 1), 5, axis=0)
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
own = np.load('raw/garda/route.npz')['p']; FE = own[-1]; W_ = {e['id']: osm.geom(e['geometry']) for e in json.load(open('raw/garda/roads.json'))['elements'] if e['id'] in (521529602, 130594943, 130594944)}
own = np.r_[own, *[W_[i][1:] for i in (521529602, 130594943, 130594944)]]; own = resample(own, 2.); PARTS = json.load(open('tools/garda/osm_parts.json')); s_ = np.arange(len(own)) * 2.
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
    a = np.array(im); i, j = grid.cell(a0, b0, .5); q = lambda n: grid.sample(grid.arr(n, np.uint16, .5), a0 + (np.arange(w) + .5)[None] * .5, b0 + (np.arange(h) + .5)[:, None] * .5, .5)
    roof = (q('dsm') - q('dtm') > 260) & nd.binary_dilation(a == 1, iterations=5); a[roof & (a == 0)] = 1 # measured roofs next to the outlines
    s = a > 0; d = (np.minimum(nd.distance_transform_edt(~s), 80) - np.minimum(nd.distance_transform_edt(s), 80)) * .5; i, j = grid.cell(x0, z0, .5); u, v = int((z0 - b0) * 2), int((x0 - a0) * 2); DF[i:i + 512, j:j + 512] = d[u:u + 512, v:v + 512]; SOL[i:i + 512, j:j + 512] = a[u:u + 512, v:v + 512]
inside = np.zeros(len(own), bool)
for a, b, k, _ in PARTS: inside |= (s_ > a - 4) & (s_ < b + 4) & (k != 'bridge')
inside |= s_ < 134 # nothing measured west of the border
raw = own.copy(); own = refine(own, inside); base = own; n = len(base); pull = np.full(n, .035); ins = nd.gaussian_filter1d(inside.astype(float), 4)
D1 = sp.diags([-np.ones(n), np.ones(n - 1)], [0, 1], shape=(n - 1, n)); D2 = sp.diags([1., -2., 1.], [0, 1, 2], shape=(n - 2, n)); D3 = sp.diags([-1., 3., -3., 1.], [0, 1, 2, 3], shape=(n - 3, n)); narrow = nd.gaussian_filter1d(nd.binary_dilation(sm(DF, base) < 3.6, np.ones(15)).astype(float), 6); w3 = np.exp(np.log(900) * (1 - narrow) + np.log(150) * narrow)[2:-1]; w2 = np.exp(np.log(60) * (1 - narrow) + np.log(16) * narrow)[1:-1]; lu = splu((sp.diags(1 + pull) + D2.T @ sp.diags(w2) @ D2 + D3.T @ sp.diags(w3) @ D3).tocsc()); p = base.copy(); need = 4.3
G = lambda q: np.c_[sm(DF, q + [.5, 0]) - sm(DF, q - [.5, 0]), sm(DF, q + [0, .5]) - sm(DF, q - [0, .5])]
for it in range(1500):
    d = sm(DF, p); push = np.clip(np.clip(need - d, 0, 4)[:, None] * .6, 0, 1.2) * G(p); push = nd.gaussian_filter1d(push, 1.5, axis=0) * (1 - ins)[:, None]; p = lu.solve(p + push * 1.6 + pull[:, None] * base)
P = resample(p, .05); l = (len(P) - 1) * .05; P = resample(P, l / round(l))[:round(l)]
t = np.gradient(P, axis=0); t /= np.hypot(*t.T)[:, None]; psi = np.unwrap(np.arctan2(t[:, 0], -t[:, 1])); kap = nd.gaussian_filter1d(np.gradient(psi), 2); nr = np.c_[-t[:, 1], t[:, 0]]; n = len(P); clear = sm(DF, P); from scipy.spatial import cKDTree; KT = cKDTree(P); at = lambda s: int(KT.query(raw[min(int(round(s / 2)), len(raw) - 1)])[1]); FIN = int(KT.query(FE)[1]); parts = [[at(a) if a > 0 else 0, at(b), k, nm] for a, b, k, nm in PARTS]
print('length', n, 'finish', FIN, 'min radius', (1 / np.abs(kap).max()).round(1)); g = np.where(clear < 3.4)[0]; g = np.split(g, np.where(np.diff(g) > 3)[0] + 1) if len(g) else []; print('closer than 3.4 m to a wall:', [(int(a[0]), int(a[-1]), round(float(clear[a].min()), 1)) for a in g])
print('tight corners (s, radius, + right):', [(i, round(1 / kap[i])) for i in range(20, n - 20) if abs(kap[i]) > 1 / 60 and abs(kap[i]) == np.abs(kap[i - 20:i + 21]).max()])
def ray(sg, m=14):
    out = np.full(n, float(m)); st = np.arange(0, m, .25); V = np.stack([SOL[grid.cell(*(P + nr * sg * a).T, .5)] for a in st]) > 0; h = V.any(0); out[h] = st[V.argmax(0)[h]]; return out
np.savez('data/garda/centerline.npz', p=P, t=t, nr=nr, psi=psi, kap=kap, fl=ray(-1), fr=ray(1), clear=clear, FIN=FIN); json.dump(parts, open('data/garda/parts.json', 'w'), ensure_ascii=False); print(*parts, sep='\n')
