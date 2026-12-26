"""TV cameras from Rovereto to Trento -> assets/rovereto/cams.json [[from metre, x, y, z], ...]. Same idea as build_cams.py, but the view to the car is checked in the measured data (houses, crowns, ground); on the streets shared with the lap the lap's cameras are used."""
import sys, json, numpy as np, numba as nb; sys.path[:0] = ['tools', 'tools/stage']; import grid, city; from grid import D, X0, Z0; from scipy.spatial import cKDTree; from scipy import ndimage as nd; from concurrent.futures import ProcessPoolExecutor
O = 'assets/rovereto/'; T = np.load(D + 'track.npz'); p, nr, y, cf, bl, br = [T[k] for k in ('p', 'nr', 'y', 'cf', 'bl', 'br')]; n = len(p); SH = 22870; OFF = [-160, -125, -95, -70, -50, -34, -20, -8, 6, 20, 36, 55, 80]; M = json.load(open(O + 'track.json')); st = np.zeros(n, np.uint8)
for a, b, k in M['structures']: st[a:b + 1] = 1 if k == 'bridge' else 2
R = np.fromfile(O + 'trees.bin', np.dtype([('p', '<f4', 3), ('h', 'u1'), ('r', 'u1'), ('t', 'u1'), ('s', 'u1')])); tk = cKDTree(R['p'][:, [0, 2]]); SJ = json.load(open(O + 'street.json')); pt = cKDTree(np.array([[a[0], a[2]] for a in SJ['people']])); ct = cKDTree(np.array([[a[0], a[2]] for a in SJ['cars']])); stand = cKDTree(np.array([p[s] + nr[s] * (1 if j else -1) * ((br if j else bl)[s] + 4) for s, j, *_ in SJ['stands']])); u = np.linspace(.06, .97, 60)[None, :]; H_ = 230
@nb.njit
def crowns(P, h, r, x0, z0, top, base):
    for i in range(len(P)):
        x = (P[i, 0] - x0) * 2; z = (P[i, 2] - z0) * 2; q = r[i] * 2 + 1.2
        for b in range(max(0, int(z - q)), min(top.shape[0] - 1, int(z + q) + 1)):
            for a in range(max(0, int(x - q)), min(top.shape[1] - 1, int(x + q) + 1)):
                if (a - x) ** 2 + (b - z) ** 2 < q * q: top[b, a] = max(top[b, a], P[i, 1] + h[i]); base[b, a] = min(base[b, a], P[i, 1] + h[i] * .22)
def one(c):
    ST, DS = grid.arr('standing', np.uint8, .5), grid.arr('dsm', np.uint16, .5); city.bc.GS = grid.arr('gs', np.float32, 1., 1); city.bc.MID = np.load(D + 'mid.npz')['h']; i0, j0 = max(0, int((p[c, 1] - Z0 - H_) * 2)), max(0, int((p[c, 0] - X0 - H_) * 2)); B = np.asarray(ST[i0:i0 + 4 * H_, j0:j0 + 4 * H_]) > 0; ds = np.asarray(DS[i0:i0 + 4 * H_, j0:j0 + 4 * H_]) / 100. - 190; x0, z0 = X0 + j0 / 2, Z0 + i0 / 2; top, base = np.full(B.shape, -999.), np.full(B.shape, 9999.); k = tk.query_ball_point(p[c], H_ * 1.3); crowns(R['p'][k].astype(np.float64), R['h'][k] / 6., R['r'][k] / 20., x0, z0, top, base); Bd = nd.binary_dilation(B, iterations=2)
    g1 = np.asarray(grid.arr('gs', np.float32, 1., 1)[i0 // 2:i0 // 2 + 2 * H_ + 1, j0 // 2:j0 // 2 + 2 * H_ + 1]); S = lambda a, x, z: a[np.clip(((z - z0) * 2).astype(int), 0, a.shape[0] - 1), np.clip(((x - x0) * 2).astype(int), 0, a.shape[1] - 1)]; G = lambda x, z: g1[np.clip((z - z0 + .5).astype(int), 0, g1.shape[0] - 1), np.clip((x - x0 + .5).astype(int), 0, g1.shape[1] - 1)]
    k = np.clip(c + np.array(OFF), 0, n - 1)
    def seen(q, Y): # share of the car that the camera sees at each distance
        v = []
        for dh in (.35, .9): X = q[0] + (p[k, 0] - q[0])[:, None] * u; Z = q[1] + (p[k, 1] - q[1])[:, None] * u; H = Y + (y[k] + dh - Y)[:, None] * u; v.append(~(((S(B, X, Z)) & (S(ds, X, Z) > H + .1)).any(1) | ((S(top, X, Z) > H - .2) & (S(base, X, Z) < H + .3)).any(1) | (G(X, Z) > H + .05).any(1)))
        s = (v[0] * .5 + v[1] * .5) * 99.; s[(st[k] == 2) != (st[c] == 2)] = 0; return s
    r = []
    for sd in (-1, 1):
        b = bl[c] if sd < 0 else br[c]
        for e in (1.0, 2.4, 4.2, 6.5):
            q = p[c] + nr[c] * sd * (b + e)
            if S(Bd, q[:1], q[1:])[0] or st[c] == 2 or (st[c] == 1 and e > 1.5) or stand.query(q)[0] < 17: continue
            g = max(city.ground(*q), y[c]) if st[c] == 0 else y[c]
            if g > y[c] + 9: continue
            for h in (1.9, 3.4, 5.0, 7.5):
                if h < 3 and (pt.query(q)[0] < 1.6 or ct.query(q)[0] < 2.6): continue
                s = seen(q, g + h)
                if (s > 50).sum() >= 4: r.append((s.sum() / 99 - .22 * abs(h - 3), sd, h, [c, round(float(q[0]), 2), round(float(g + h), 2), round(float(q[1]), 2)], s.round().astype(int).tolist()))
    r.sort(key=lambda a: -a[0]); pick = []
    for a in r:
        if len(pick) < 4 and sum(b[1] == a[1] for b in pick) < 3 and not any(b[1] == a[1] and b[2] == a[2] for b in pick): pick.append(a)
    for sd in (-1, 1): # on a lamp post or a wall just inside the barrier
        q = p[c] + nr[c] * sd * ((bl[c] if sd < 0 else br[c]) - .15); Y = y[c] + (2.8 if st[c] == 2 else 5.0); s = seen(q, Y); pick.append((0, sd, 0, [c, round(float(q[0]), 2), round(float(Y), 2), round(float(q[1]), 2)], (s * .8).round().astype(int).tolist()))
    return [(a[3], a[4]) for a in pick]
def main():
    with ProcessPoolExecutor(6) as ex: Q = [q for r in ex.map(one, range(30, SH, 60), chunksize=8) for q in r]
    cand, vis = [q[0] for q in Q], np.array([q[1] for q in Q], np.float32) / 99; G = np.arange(0, SH, 10); L = len(G); V = np.zeros((len(cand), L), np.float32); print('candidates', len(cand))
    for i, c in enumerate(cand): q = np.interp(G - c[0], OFF, vis[i], left=0, right=0); d = np.hypot(p[G, 0] - c[1], p[G, 1] - c[3]); V[i] = np.clip((q - .45) / .45, 0, 1) * np.interp(d, [4, 9, 120, 170], [.55, 1, 1, .7]) * (1. - .02 * abs(c[2] - y[c[0]] - 3)) - 1.5 * (q < .25)
    sc = V[:, 0].copy(); back = np.zeros(V.shape, np.int32); own = np.arange(len(cand))
    for g in range(1, L): m = int(sc.argmax()); cut = sc[m] - 6.5; k = sc >= cut; back[:, g] = np.where(k, own, m); sc = np.where(k, sc, cut) + V[:, g]
    i = int(sc.argmax()); path = [i]
    for g in range(L - 1, 0, -1): i = int(back[i, g]); path.append(i)
    path = path[::-1]; out = []; last = -1
    for g, i in zip(G, path):
        if i != last: out.append([int(g), *cand[i][1:]]); last = i
    seen = np.array([V[i, g] for g, i in enumerate(path)]); mine = [[a + 12345, *c] for a, *c in json.load(open('assets/cams.json')) if SH - 60 <= a + 12345 < n] + [[a + 25863, *c] for a, *c in json.load(open('assets/cams.json')) if a + 25863 < n - 30]; out = [o for o in out if o[0] < mine[0][0]] + mine; json.dump(out, open(O + 'cams.json', 'w')); q = np.diff([o[0] for o in out] + [n]); print('cameras', len(out), 'of them the lap\'s', len(mine), 'shot length min/median/max', q.min(), int(np.median(q)), q.max(), 'car clearly visible', round(float((seen > .5).mean() * 100)), '%; hidden at', [int(G[g]) for g in range(L) if seen[g] < .2][:40])
if __name__ == '__main__': main()
