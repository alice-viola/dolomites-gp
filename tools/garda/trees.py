"""Trees of the valley: tops of the measured crowns, trees of the street map that were planted later, the lap's own trees inside the lap's square -> assets/garda/trees.bin + trees.json (same format as build_trees.py; x and z in steps of 1/16 m, so that numbers 30 km from the origin stay exact)."""
import sys, json, os, math, numpy as np; np.seterr(all='ignore'); sys.path[:0] = ['tools', 'tools/garda']; import grid, city; from geo import ll2xz; from grid import D, X0, Z0; from scipy import ndimage as nd; from scipy.spatial import cKDTree; from PIL import Image, ImageDraw; from concurrent.futures import ProcessPoolExecutor
T = np.load(D + 'track.npz'); P = T['p']; tree = cKDTree(P); O = 'assets/garda/'; M = 40
def block(b):
    i0, j0 = b[0] * 1024, b[1] * 1024; r0, c0, r1, c1 = max(0, i0 - M), max(0, j0 - M), min(grid.NZ * 2, i0 + 1024 + M), min(grid.NX * 2, j0 + 1024 + M); A = np.asarray(grid.arr('dsm', np.uint16, .5)[r0:r1, c0:c1]).astype(np.float32); B = np.asarray(grid.arr('dtm', np.uint16, .5)[r0:r1, c0:c1]).astype(np.float32); ok = (A > 0) & (B > 0)
    if ok.sum() < 200: return np.zeros((0, 6))
    chm = np.clip(np.where(ok, (A - B) / 100, 0), 0, 42); inb = nd.binary_dilation(np.asarray(grid.arr('standing', np.uint8, .5)[r0:r1, c0:c1]) > 0, iterations=3); chm[inb] = 0; op = nd.minimum_filter(chm, 3); chm = np.where(op > 1.2, chm, 0) # wires, poles, thin edges
    out = []
    for sig, win, hmin, lo, hi in ((1.6, 9, 2.8, 0, 260), (3., 17, 3., 260, 520), (4., 25, 4., 520, 1500)):
        S = nd.gaussian_filter(chm, sig); m = nd.maximum_filter(S, win); i, j = np.where((S >= m) & (S > hmin)); g = (i >= i0 - r0) & (i < i0 - r0 + 1024) & (j >= j0 - c0) & (j < j0 - c0 + 1024); i, j = i[g], j[g]
        if not len(i): continue
        x, z = X0 + (j + c0 + .5) * .5, Z0 + (i + r0 + .5) * .5; d = tree.query(np.c_[x, z])[0]; g = (d >= lo) & (d < hi); i, j, x, z, d = i[g], j[g], x[g], z[g], d[g]
        if not len(i): continue
        h = np.maximum(nd.maximum_filter(chm, 5)[i, j], 3); H, W = chm.shape; ring = np.mean([chm[np.clip(i + a, 0, H - 1), np.clip(j + c, 0, W - 1)] for a, c in ((4, 0), (-4, 0), (0, 4), (0, -4), (3, 3), (-3, 3), (3, -3), (-3, -3))], 0); out.append(np.c_[x, z, h, ring, d, np.full(len(x), lo)])
    return np.concatenate(out) if out else np.zeros((0, 6))
def main():
    rng = np.random.default_rng(5); B = [(i, j) for i in range(grid.BZ) for j in range(grid.BX) if tree.query([X0 + j * 512 + 256, Z0 + i * 512 + 256])[0] < 1900]
    with ProcessPoolExecutor(int(os.environ.get('JOBS', 8))) as ex: R = np.concatenate(list(ex.map(block, B)))
    x, z, h, ring, D0, zone = R.T; print('measured tops', len(R), 'by zone', [int((zone == k).sum()) for k in (0, 260, 520)])
    # nothing between the rows of vines and apple trees: those have their own drawing
    import rows; F = rows.fields(); keep = np.ones(len(R), bool); K = cKDTree(np.c_[x, z])
    for id_, kind, r, holes in F:
        c, q = r.mean(0), np.array(K.query_ball_point(r.mean(0), np.hypot(*(r - r.mean(0)).T).max() + 2), int)
        if not len(q): continue
        a, b = r, np.roll(r, -1, 0); px, pz = x[q][:, None], z[q][:, None]; cr = ((a[None, :, 1] > pz) != (b[None, :, 1] > pz)) & (px < (b[None, :, 0] - a[None, :, 0]) * (pz - a[None, :, 1]) / np.where(b[None, :, 1] == a[None, :, 1], 1e-9, b[None, :, 1] - a[None, :, 1]) + a[None, :, 0]); ins = cr.sum(1) % 2 == 1; keep[q[ins & (h[q] < (4.2 if kind == 'vineyard' else 5.8))]] = False
    x, z, h, ring, D0, zone = R[keep].T
    slope = (h - ring) / 2; conif = (slope > 2.0) & (h > 8); XY = np.c_[x, z]; t = cKDTree(XY); d3 = t.query(XY, k=4)[0]; r = np.clip(d3[:, 1:].mean(1) * .62, 1.1, np.select([zone == 0, zone == 260], [5.5, 6.], 7.5)); r = np.minimum(r, h * .42); typ = np.where(conif, 3, np.where(h / np.maximum(r, 1) > 4.2, 1, 0)); typ[h < 3.6] = 4
    # trees of the street map that the survey did not see
    els = [e for e in json.load(open('raw/garda/land.json'))['elements'] if e['type'] == 'node' and e.get('tags', {}).get('natural') == 'tree']; ox, oz = ll2xz(np.array([e['lat'] for e in els]), np.array([e['lon'] for e in els])); q = np.c_[ox, oz]; dd, kk = t.query(q); ot = np.array([3 if g.get('leaf_type') == 'needleleaved' else 2 if any(s in (g.get('genus', '') + g.get('species', '') + g.get('taxon', '')) for s in ('Cupressus', 'Populus nigra')) else 0 for g in (e['tags'] for e in els)])
    m = dd < 2.6; typ[kk[m]] = np.where(ot[m] > 0, ot[m], typ[kk[m]]); miss = ~m & (tree.query(q)[0] < 900); hh = rng.uniform(5.5, 9.5, miss.sum()); XY = np.r_[XY, q[miss]]; h = np.r_[h, hh]; r = np.r_[r, hh * .32]; typ = np.r_[typ, ot[miss]]
    # crowns grow out of the ground only where they may
    dist, k = tree.query(XY); d = ((XY - P[k]) * T['nr'][k]).sum(1); b = np.where(d < 0, T['bl'][k], T['br'][k]); e = np.where(dist < 30, np.abs(d) - b, 99.); st = np.zeros(len(P), bool); RW = np.load(D + 'retain.npz'); wall = np.where(d < 0, RW['l'][k], RW['r'][k]) > 0
    for a, b_, kind in json.load(open(O + 'track.json'))['structures']: st[a - 2:b_ + 3] = True
    W2 = np.load(D + 'water2.npy', mmap_mode='r') if os.path.exists(D + 'water2.npy') else None
    ok = ~(e < np.where(wall, 1.6, .75)) & ~(st[k] & (dist < 9)) & ~((h > 30) & (dist < 40)); XY, h, r, typ, e, dist = XY[ok], h[ok], r[ok], typ[ok], e[ok], dist[ok]
    close = e < r; h = np.where(close & (h < 6), np.maximum(h, 6.5), h); r = np.where(e < 3, np.minimum(r, e + 2.6), r); typ = np.where((typ == 4) & (e < 2.5), 0, typ); rs = np.random.default_rng(9).random(len(typ)); wood = dist > 45; demote = (typ == 3) & ((dist < 45) | (rs < .45)); typ = np.where(demote, np.where(rs < .25, 1, 0), typ); r = np.where(typ == 3, np.minimum(r, np.minimum(h * .24, np.maximum(e + .2, .8))), r); r = np.where(demote, np.maximum(r, h * .24), r)
    city.bc.GS = grid.arr('gs', np.float32, 1., 1); city.bc.MID = np.load(D + 'mid.npz')['h']; XY = np.round(XY * 16) / 16; y = np.array([city.ground(*p) for p in XY]) - .05
    # a tree on the bank below the road has its crown at the height of the barrier: the crown ends before the barrier
    low = (e < 12) & (T['y'][tree.query(XY)[1]] - y > .8); r = np.where(low, np.minimum(r, np.maximum(e - .15, .1)), r); ok = ~(low & (r < .8)); print('trees below the road made narrower', int((low & ok).sum()), 'dropped', int((~ok).sum())); XY, h, r, typ, y = XY[ok], h[ok], r[ok], typ[ok], y[ok]
    # the view of the lake: of the trees that stand between the eye of the driver and the water one in about 45 m stays, and what grows on the bank ends below the rail
    V = np.zeros(len(P), bool)
    for a, b_ in json.load(open(O + 'track.json')).get('view', []): V[max(0, a - 10):b_ + 10] = True
    LK = grid.arr('lake', np.uint8, 1., 1); dist, k = tree.query(XY); sd = ((XY - P[k]) * T['nr'][k]).sum(1) > 0; u = T['nr'][k] * .8 + np.gradient(P, axis=0)[k] * .6; far = np.zeros(len(XY), bool); m = sd & (dist < 70) & V[k]
    for s in range(0, 260, 6): q = XY[m] + u[m] * s - [X0, Z0]; far[m] |= np.asarray(LK[np.clip(q[:, 1].astype(int), 0, grid.NZ - 1), np.clip(q[:, 0].astype(int), 0, grid.NX - 1)]) > 0
    m &= far; eye = T['y'][k] + .69; top = y + h - eye; bank = m & (y - eye < -1.2) & (h > 1.4); hb = np.where(bank, eye - .55 - y - dist * .03, h); shrub = bank & (hb < 4.5); keep = np.ones(len(XY), bool); keep[shrub & (hb < 1.3)] = False; h = np.where(shrub, np.minimum(h, hb), h); r = np.where(shrub, np.minimum(r, h * .5), r); tall = m & ~shrub & (top > -.3); last = -99
    for q in np.flatnonzero(tall)[np.lexsort((-h[tall], k[tall]))]:
        if k[q] - last < 45 or dist[q] - T['br'][k[q]] < 1.2: keep[q] = False
        else: last = k[q]
    print('between road and lake', int(m.sum()), ': cut to the height of the rail', int((shrub & keep).sum()), ', taken away', int((~keep).sum()), ', tall ones that stay', int((tall & keep).sum())); XY, h, r, typ, y = XY[keep], h[keep], r[keep], typ[keep], y[keep]
    rec = np.zeros(len(XY), np.dtype([('p', '<f4', 3), ('b', 'u1', 4)])); rec['p'] = np.c_[XY[:, 0], y, XY[:, 1]]; rec['b'] = np.c_[np.clip(h * 6, 0, 255), np.clip(r * 20, 0, 255), typ, rng.integers(0, 256, len(XY))].astype(np.uint8)
    X = rec['p'][:, 0].astype(float); Z = rec['p'][:, 2].astype(float)
    ci, cj = np.floor((X + 2048) / 128).astype(int), np.floor((Z + 2560) / 128).astype(int); o = np.lexsort((ci, cj)); rec, ci, cj = rec[o], ci[o], cj[o]; key = cj * 1000 + (ci + 500); u, s, c = np.unique(key, return_index=True, return_counts=True); rec.tofile(O + 'trees.bin'); json.dump(dict(cell=128, n=len(rec), cells=[[int(k % 1000 - 500), int(k // 1000), int(a), int(b)] for k, a, b in zip(u, s, c)]), open(O + 'trees.json', 'w'), separators=(',', ':')); dd = tree.query(np.c_[X, Z])[0]
    print('trees', len(rec), 'by type', np.bincount(rec['b'][:, 2]), 'closer than 60 m', int((dd < 60).sum()), 'closer than 260 m', int((dd < 260).sum()), 'planted later', int(miss.sum()), 'MB', round(rec.nbytes / 1e6, 1))
if __name__ == '__main__': main()
