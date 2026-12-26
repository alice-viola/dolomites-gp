"""House outlines of the street map are up to 4 m beside the measured roofs: find for every group of touching houses the shift that fits the heights best -> data/rovereto/shift.json {house id: [dx, dz]}"""
import sys, json, numpy as np; sys.path[:0] = ['tools', 'tools/stage']; import grid, osm; from scipy import ndimage as nd; from scipy.spatial import cKDTree; from PIL import Image, ImageDraw
P = np.load('data/rovereto/centerline.npz')['p'] if len(sys.argv) < 2 else np.load('raw/rovereto/route.npz')['p']; T = cKDTree(P[::10]); H = [h for h in osm.houses(raw=True) if T.query(h['o'][0].mean(0))[0] < 520]; n = len(H); BB = np.array([[*np.min([r.min(0) for r in h['o']], 0), *np.max([r.max(0) for r in h['o']], 0)] for h in H]); print(n, 'houses')
A, B = grid.arr('dsm', np.uint16, .5), grid.arr('dtm', np.uint16, .5); C = .5
# groups: outlines that touch (drawn with 0.5 m of thickness)
par = list(range(n))
def root(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
for x0 in np.arange(np.floor(BB[:, 0].min()), BB[:, 2].max(), 250.):
    for z0 in np.arange(np.floor(BB[:, 1].min()), BB[:, 3].max(), 250.):
        q = np.where((BB[:, 0] < x0 + 256) & (BB[:, 2] > x0) & (BB[:, 1] < z0 + 256) & (BB[:, 3] > z0))[0]
        if len(q) < 2: continue
        im = Image.new('I', (512, 512)); d = ImageDraw.Draw(im); [d.polygon([((x - x0) * 2, (z - z0) * 2) for x, z in r], fill=int(i) + 1) for i in q for r in H[i]['o']]; L = np.asarray(im)
        for u, v in ((L[1:], L[:-1]), (L[:, 1:], L[:, :-1]), (L[2:], L[:-2]), (L[:, 2:], L[:, :-2])):
            m = (u != v) & (u > 0) & (v > 0)
            for i, j in {*zip(u[m].tolist(), v[m].tolist())}: par[root(i - 1)] = root(j - 1)
grp = {}; [grp.setdefault(root(i), []).append(i) for i in range(n)]; K = list(grp.values()); print(len(K), 'groups, largest', max(map(len, K)))
R = 9; sh = np.zeros((len(K), 2)); area = np.zeros(len(K)); cen = np.zeros((len(K), 2)); SC = np.zeros((len(K), 2 * R + 1, 2 * R + 1), np.float32); s0 = np.zeros(len(K))
for k, g in enumerate(K):
    x0, z0 = BB[g, :2].min(0) - 8; x1, z1 = BB[g, 2:].max(0) + 8; j0, i0 = int((x0 - grid.X0) * 2), int((z0 - grid.Z0) * 2); w, h = int((x1 - x0) * 2), int((z1 - z0) * 2); X0, Z0 = grid.X0 + j0 * C, grid.Z0 + i0 * C
    if i0 < 0 or j0 < 0 or i0 + h > A.shape[0] or j0 + w > A.shape[1]: continue
    a = A[i0:i0 + h, j0:j0 + w].astype(np.float32); b = B[i0:i0 + h, j0:j0 + w].astype(np.float32); hi = np.where((a > 0) & (b > 0), np.clip((a - b) / 100 - 2.4, -1, 1), 0)
    def ras(L):
        im = Image.new('L', (w, h)); d = ImageDraw.Draw(im)
        for i in L: [d.polygon([((x - X0) * 2, (z - Z0) * 2) for x, z in r], fill=1) for r in H[i]['o']]; [d.polygon([((x - X0) * 2, (z - Z0) * 2) for x, z in r], fill=0) for r in H[i]['h']]
        return np.asarray(im) > 0
    O = ras(g); ot = np.where((BB[:, 0] < x1) & (BB[:, 2] > x0) & (BB[:, 1] < z1) & (BB[:, 3] > z0))[0]; ot = [i for i in ot if i not in g]; oth = nd.binary_dilation(ras(ot), iterations=2) if ot else np.zeros_like(O)
    ring = nd.binary_dilation(O, iterations=5) & ~O & ~oth; core = O & ~nd.binary_erosion(O, iterations=6); W = core.astype(np.float32) - ring * (core.sum() / max(ring.sum(), 1)).clip(.3, 3); q = max(core.sum(), 1)
    P0 = np.pad(hi, R); 
    from numpy.lib.stride_tricks import sliding_window_view as sw
    nz = np.argwhere(W != 0); v = W[nz[:, 0], nz[:, 1]]
    for u in range(2 * R + 1):
        for t in range(2 * R + 1): SC[k, u, t] = (P0[nz[:, 0] + u, nz[:, 1] + t] * v).sum() / q
    area[k] = O.sum() / 4; cen[k] = BB[g].reshape(-1, 4).mean(0)[:2] / 2 + BB[g].reshape(-1, 4).mean(0)[2:] / 2; s0[k] = SC[k, R, R]
ax = (np.arange(2 * R + 1) - R) * C; ok = area > 20; L = np.load('data/centerline.npz')['p']; near = cKDTree(np.r_[L[10560:], L[:420]]).query(cen)[0] < 230; ok &= ~near # the lap's own houses stay where the lap has them
KT = cKDTree(cen[ok]); idx = np.where(ok)[0]; prior = np.zeros((len(K), 2)); lam = 0.
for it in range(6):
    for k in np.where(ok)[0]:
        c = SC[k] - lam * ((ax[:, None] - prior[k, 1]) ** 2 + (ax[None] - prior[k, 0]) ** 2) * np.clip(150 / area[k], .15, 1.5) - .004 * (ax[:, None] ** 2 + ax[None] ** 2); i, j = np.unravel_index(c.argmax(), c.shape); sh[k] = ax[j], ax[i]
    for k in np.where(ok)[0]:
        nb = idx[KT.query_ball_point(cen[k], 90)]; w = np.clip(area[nb], 0, 600) * (nb != k); prior[k] = np.array([np.average(np.sort(sh[nb, a]), weights=w[np.argsort(sh[nb, a])]) for a in (0, 1)]) if w.sum() > 0 else sh[k]
    lam = .03
sc = np.array([SC[k][int(round(sh[k, 1] / C)) + R, int(round(sh[k, 0] / C)) + R] for k in range(len(K))]); print('fit before', np.average(s0, weights=area).round(3), 'after', np.average(sc, weights=area).round(3), 'mean |shift|', np.average(np.hypot(*sh.T), weights=area).round(2)); json.dump({H[i]['id']: sh[k].tolist() for k, g in enumerate(K) for i in g if ok[k] and np.abs(sh[k]).max() > 0}, open('data/rovereto/shift.json', 'w'))
