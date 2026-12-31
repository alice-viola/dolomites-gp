"""What the engine sound bounces off: distance to the houses left and right, their height, water nearby -> assets/bondone/acoustic.bin, f32 x 4 every 4 m."""
import sys, json, numpy as np; sys.path[:0] = ['tools', 'tools/bondone']; import grid; from grid import D, X0, Z0; from scipy.spatial import cKDTree
T = np.load(D + 'track.npz'); p, nr, y = T['p'], T['nr'], T['y']; n = len(p); ST = grid.arr('standing', np.uint8, .5); DS = grid.arr('dsm', np.uint32, .5); i = np.arange(0, n, 4); r = np.arange(1.5, 60, .5)[None, :]; DD, H = [], []
S = lambda a, x, z: np.asarray(a[np.clip(((z - Z0) * 2).astype(int), 0, a.shape[0] - 1), np.clip(((x - X0) * 2).astype(int), 0, a.shape[1] - 1)])
for sd in (-1, 1):
    X = p[i, 0][:, None] + sd * nr[i, 0][:, None] * r; Z = p[i, 1][:, None] + sd * nr[i, 1][:, None] * r; hit = S(ST, X, Z) > 0; any_ = hit.any(1); k = hit.argmax(1); kk = np.clip(k + 4, 0, r.shape[1] - 1); a = np.arange(len(i)); DD.append(np.where(any_, r[0][k], 60.)); H.append(np.clip(np.where(any_, S(DS, X[a, kk], Z[a, kk]) / 100. - grid.Y0 - y[i], 0.), 0, 60))
for a, b, k in json.load(open('assets/bondone/track.json'))['structures']: # walls of a tunnel
    if k == 'tunnel': m = (i >= a) & (i <= b); DD[0][m] = DD[1][m] = 5; H[0][m] = H[1][m] = 5
W = np.unpackbits(np.load(D + 'water2.npy'), axis=1); a, b = np.nonzero(W); q = np.c_[-16384 + (b + .5) * 2, -12288 + (a + .5) * 2][::7]; riv = np.clip(1 - cKDTree(q).query(p[i])[0] / 70, 0, 1) if len(q) else np.zeros(len(i))
near = np.minimum(*DD); h = np.where(DD[0] < DD[1], *H); sm = lambda a: np.convolve(np.r_[a[:2], a, a[-2:]], np.ones(5) / 5, 'valid'); out = np.c_[sm(DD[0]), sm(DD[1]), sm(h), sm(riv)].astype('<f4'); out.tofile('assets/bondone/acoustic.bin'); print('samples', len(i), 'canyon share', round(float((near < 8).mean()), 2), 'river share', round(float((riv > .2).mean()), 2), 'median height', round(float(np.median(h[near < 12])), 1))
for s in (150, 700, 2400, 6400, 8100, 12000, 17300): print(s, out[s // 4].round(2).tolist())
