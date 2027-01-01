"""Every building of Borgo Sacco, Cornalè, Isera, Reviano and Patone: outline from the map moved onto the measured roof, heights, roof type and roof colour measured -> assets/patone/city.bin + city.json. The method is the lap's (tools/build_city.py), only the maps under it are others."""
import sys, json, math, time, os, functools, numpy as np; sys.path[:0] = ['tools', 'tools/patone']; import grid, osm
# build_city.py opens the source data of the lap when it is imported. They are not on GitHub, and setup() replaces every one of them: without them it gets those of this race, and empty pictures that stop the script if anything still asks for one
LAP = {'data/track.npz': 'data/patone/track.npz', 'data/retain.npz': 'data/patone/retain.npz', 'data/ground.npy': None, 'raw/dsmf.npy': None, 'data/ortho_small.npy': None}; _load = np.load
def _open(f, *a, **k): return _load(f, *a, **k) if f not in LAP or os.path.exists(f) else _load(LAP[f]) if LAP[f] else np.empty((0, 0))
np.load = _open; import build_city as bc; np.load = _load
from grid import D, X0, Z0; from scipy.spatial import cKDTree; from multiprocessing import Pool; from PIL import Image, ImageDraw
MX, MZ, MS = -20480, 6144, 8; OLDS = set()
@functools.lru_cache(8)
def photo(bi, bj):
    f = grid.photo(bi, bj)
    if os.path.exists(f): return np.asarray(Image.open(f).convert('RGB')), 1.5
    x, z = X0 + bj * 512, Z0 + bi * 512; g = f'raw/patone/ortho/m_{z // 2048}_{x // 2048}.jpg'
    if not os.path.exists(g): return None, 1
    u, v = (x % 2048) // 2, (z % 2048) // 2; return np.asarray(Image.open(g).convert('RGB').crop((u, v, u + 256, v + 256))), .5
def roofrgb(X, Z):
    bi, bj = int((np.median(Z) - Z0) // 512), int((np.median(X) - X0) // 512); im, k = photo(bi, bj)
    if im is None: return np.array([150, 110, 90])
    return np.median(im[np.clip(((Z - Z0 - bi * 512) * k).astype(int), 0, im.shape[0] - 1), np.clip(((X - X0 - bj * 512) * k).astype(int), 0, im.shape[1] - 1)], 0)
def ground(x, z):
    """the drawn surface: 1 m nodes along the road, the 8 m grid of the valley further out"""
    i, j = int(round(z - Z0)), int(round(x - X0))
    if 0 <= i <= grid.NZ and 0 <= j <= grid.NX:
        v = float(bc.GS[i, j])
        if v != 0: return v
    u, v = min(max((x - MX) / MS, 0), 3071), min(max((z - MZ) / MS, 0), 3071); j, i = int(u), int(v); u -= j; v -= i; h = bc.MID; return float((h[i, j] * (1 - u) + h[i, j + 1] * u) * (1 - v) + (h[i + 1, j] * (1 - u) + h[i + 1, j + 1] * u) * v)
def setup(ids=None, her=None, olds=()):
    T = np.load(D + 'track.npz'); bc.TR = T; bc.P, bc.NR, bc.TT, bc.bl, bc.br, bc.TY = [T[k] for k in ('p', 'nr', 't', 'bl', 'br', 'y')]; bc.tree = cKDTree(bc.P); bc.RW = dict(np.load(D + 'retain.npz')); bc.X0, bc.Z0, bc.Y0 = X0, Z0, grid.Y0; bc.dsm = grid.arr('dsm', np.uint32, .5); bc.NI, bc.NJ = bc.dsm.shape
    bc.GS = grid.arr('gs', np.float32, 1., 1); bc.MID = np.load(D + 'mid.npz')['h']; bc.gnd = ground; bc.roofrgb = roofrgb; bc.DEEP = lambda d: 1.4 if d < 230 else 3.2; bc.ST = np.zeros(len(bc.P), bool)
    for a, b, k in json.load(open('assets/patone/track.json'))['structures']: bc.ST[max(0, a - 4):b + 5] = True
    O = set(olds); bc.isold = lambda c, id: id in O; bc.IDR = grid.arr('idr', np.int32, .5); bc.HER = her; bc.IDS = ids
def old_houses(B):
    """old cores: houses that touch at least three others near the middle of a village"""
    E = json.load(open('raw/patone/land.json'))['elements']; from geo import ll2xz; V = np.array([[float(v) for v in ll2xz(e['lat'], e['lon'])] for e in E if e['type'] == 'node' and e.get('tags', {}).get('place') in ('village', 'town', 'hamlet', 'suburb', 'square', 'isolated_dwelling')]); par = list(range(len(B)))
    def root(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    I = bc.IDR
    for k, b in enumerate(B):
        r = np.concatenate(b['o']); lo, hi = r.min(0) - 1.5, r.max(0) + 1.5; j0, i0 = int((lo[0] - X0) * 2), int((lo[1] - Z0) * 2); j1, i1 = int((hi[0] - X0) * 2) + 1, int((hi[1] - Z0) * 2) + 1
        if i0 < 1 or j0 < 1 or i1 > I.shape[0] - 2 or j1 > I.shape[1] - 2: continue
        w = np.asarray(I[i0:i1, j0:j1]); m = w == k + 1; e = np.zeros_like(m); e[1:] |= m[:-1]; e[:-1] |= m[1:]; e[:, 1:] |= m[:, :-1]; e[:, :-1] |= m[:, 1:]; e[2:] |= m[:-2]; e[:-2] |= m[2:]; e[:, 2:] |= m[:, :-2]; e[:, :-2] |= m[:, 2:]
        for q in np.unique(w[e & (w > 0) & ~m]): par[root(int(q) - 1)] = root(k)
    G = {}; [G.setdefault(root(i), []).append(i) for i in range(len(B))]; C = np.array([b['o'][0].mean(0) for b in B]); d = cKDTree(V).query(C)[0]; T = np.load(D + 'track.npz')['p']; s = cKDTree(T).query(C); O = set()
    for g in G.values():
        for i in g:
            k = B[i]['t'].get('building', '')
            if k in ('apartments', 'industrial', 'garages', 'garage', 'retail', 'warehouse', 'school', 'terrace', 'semidetached_house'): continue
            if len(g) >= 4 and d[i] < 420 or len(g) >= 9: O.add(B[i]['id'])
    return O
if __name__ == '__main__':
    t0 = time.time(); LM = set() # none of the lap's landmarks is near
    OWN = set(json.load(open('tools/patone/landmarks.json'))) if os.path.exists('tools/patone/landmarks.json') else set()
    H = osm.houses(); LMB = [b for b in H if b['id'] in LM or b['id'] in OWN]; B = [b for b in H if b['id'] not in LM and b['id'] not in OWN and not b['t'].get('layer', '0').startswith('-') and b['t'].get('location') != 'underground']; ids = [b['id'] for b in B]; print(len(H), 'houses,', len(LMB), 'made by hand', flush=True)
    I = grid.arr('idr', np.int32, .5, new=True); SOL = grid.arr('standing', np.uint8, .5, new=True); bc.IDR = I; dsm = grid.arr('dsm', np.uint32, .5); her = np.full(len(B), -99.)
    def draw(b, k):
        r = np.concatenate(b['o']); lo, hi = r.min(0) - 1, r.max(0) + 1; j0, i0 = max(0, int((lo[0] - X0) * 2)), max(0, int((lo[1] - Z0) * 2)); j1, i1 = min(I.shape[1], int((hi[0] - X0) * 2) + 2), min(I.shape[0], int((hi[1] - Z0) * 2) + 2)
        if j1 - j0 < 2 or i1 - i0 < 2: return
        im = Image.new('L', (j1 - j0, i1 - i0)); d = ImageDraw.Draw(im); f = lambda q: [((x - X0) * 2 - j0, (z - Z0) * 2 - i0) for x, z in q]; [d.polygon(f(q), fill=1) for q in b['o']]; [d.polygon(f(q), fill=0) for q in b['h']]; m = np.asarray(im) > 0; SOL[i0:i1, j0:j1][m] = 1
        if k is not None:
            I[i0:i1, j0:j1][m] = k + 1; h = np.asarray(dsm[i0:i1, j0:j1])[m]; h = h[h > 5000]
            if len(h) > 3: her[k] = np.percentile(h, 35) / 100 - grid.Y0
    for k, b in enumerate(B): draw(b, k)
    for b in LMB: draw(b, None)
    O = old_houses(B); print('old houses', len(O), 'measured', int((her > -90).sum()), round(time.time() - t0, 1), 's', flush=True)
    order = sorted(range(len(B)), key=lambda i: (int((B[i]['o'][0][:, 1].mean() - Z0) // 512), int((B[i]['o'][0][:, 0].mean() - X0) // 512)))
    with Pool(8, setup, (ids, her, O)) as pool: R = pool.map(bc.one, [B[i] for i in order], chunksize=30)
    er = [r for r in R if isinstance(r, tuple)]; print('errors', len(er), er[:5]); R = [r for r in R if isinstance(r, dict)]; setup(ids, her, O); print('built', round(time.time() - t0, 1), 's', flush=True)
    bc.write(R, I, ids, her, 'assets/patone', t0)
