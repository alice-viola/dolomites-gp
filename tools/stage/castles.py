"""Castel Beseno as a solid from the measured surface (0.5 m), with the hill below it -> assets/rovereto/landmarks.{bin,json}, mid.bin, mid_n.bin, data/rovereto/mid.npz. Castel Pietra and the MART dome are modelled by hand in js/world/landmarks/valle.js. Run after valley.py and castle_get.py."""
import sys, json, os, shutil, numpy as np; np.seterr(all='ignore'); sys.path[:0] = ['tools', 'tools/stage']; import grid, rtin; from grid import D, X0, Z0; from scipy import ndimage as nd; from scipy.spatial import cKDTree; from PIL import Image, ImageDraw
O = 'assets/rovereto/'; GX, GZ, N = -1060., 13850., 513; W = lambda q: [(-1046 + a / 6.43, 13868 + b / 6.43) for a, b in q] # the outline was read off lab/castle.py's picture
RING = W([(90, 1060), (165, 895), (470, 560), (590, 395), (700, 270), (880, 40), (905, 0), (925, 25), (960, 70), (1000, 150), (1010, 215), (975, 285), (890, 312), (862, 302), (832, 420), (832, 480), (810, 590), (834, 690), (792, 768), (650, 840), (560, 847), (530, 900), (500, 1012), (370, 1044), (277, 1092), (277, 1190)]); ROUND = [(-1018.8, 14045.3, 17.), (-1016.4, 14010.3, 4.6), (-952.2, 13932., 4.6), (-905.3, 13871.4, 5.)]
def mask():
    im = Image.new('L', (N, N)); d = ImageDraw.Draw(im); f = lambda x, z: ((x - GX) * 2, (z - GZ) * 2); d.polygon([f(*p) for p in RING], fill=1)
    for x, z, r in ROUND: a, b = f(x, z); d.ellipse([a - 2 * r, b - 2 * r, a + 2 * r, b + 2 * r], fill=1)
    return np.asarray(im) > 0
def cut(name): i, j = int(round((GZ - Z0) * 2)), int(round((GX - X0) * 2)); return np.asarray(grid.arr(name, np.uint16, .5)[i:i + N, j:j + N]) / 100. - 190
def castle():
    M = mask(); S, G = nd.median_filter(cut('dsm'), 3), nd.median_filter(cut('dtm'), 5); S = np.maximum(S, G); H = S.copy(); out = ~M; near = nd.binary_dilation(M, iterations=2) & out; low = nd.minimum_filter(G, 7); H[out] = G[out] - 30; H[near] = low[near] - 4; tol = np.full((N, N), .3); tol[out & ~near] = 1e9; e = rtin.errors(H, tol, np.zeros((N, N), bool)); T = []; st = np.zeros((4096, 6), np.int64)
    for a in (0, 256):
        for b in (0, 256): o = np.zeros((140000, 6), np.int64); k = rtin.tile(e, a, b, None, o, st); t = o[:k].reshape(-1, 3, 2) + [a, b]; T.append(t[M[t[..., 1], t[..., 0]].any(1)])
    t = np.concatenate(T); P = np.stack([GX + .25 + t[..., 0] * .5, H[t[..., 1], t[..., 0]], GZ + .25 + t[..., 1] * .5], -1); n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); f = n[:, 1] < 0; P[f] = P[f][:, ::-1]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); L = np.linalg.norm(n, axis=1); ok = L > 1e-6; P, n, t = P[ok], (n[ok].T / L[ok]).T, t[ok]; c = P.mean(1); ij = np.clip(((c[:, [2, 0]] - [GZ, GX]) * 2).astype(int), 0, N - 1); up = (S - G)[ij[:, 0], ij[:, 1]]
    gy, gx = np.gradient(nd.gaussian_filter(S, 1.2), .5); sl = np.degrees(np.arctan(np.hypot(gx, gy))); flat = nd.uniform_filter(S, 5); res = np.sqrt(np.maximum(nd.uniform_filter(S * S, 5) - flat ** 2, 0)) # roofs: smooth, sloping, high above the court
    r = (S - G > 2.6) & (sl > 5) & (sl < 47) & (res < 1.2); r = nd.binary_opening(r, np.ones((4, 4))); lb, k = nd.label(r); big = nd.sum(r, lb, range(1, k + 1)) > 60; r = np.r_[False, big][lb]; roof = r[ij[:, 0], ij[:, 1]] & (n[:, 1] > .62); wall = (n[:, 1] < .74) & ~roof; top = ~roof & ~wall & (up > 1.6)
    wide = nd.binary_opening((S - G > 1.6) & ~r, np.ones((11, 11)))[ij[:, 0], ij[:, 1]] & top # terraces of the bastions: grass
    rng = np.random.default_rng(3); q = np.hypot(n[:, 0], n[:, 2]); q[q < 1e-6] = 1; u = np.where(wall[:, None, None], np.stack([(P[..., 0] * (n[:, 2] / q)[:, None] - P[..., 2] * (n[:, 0] / q)[:, None]), P[..., 1]], -1), P[..., [0, 2]])
    lay = np.where(roof, LAY['coppi'], np.where(wall, LAY['rubble'], np.where(top & ~wide, LAY['ashlar'], LAY['plasterOld']))); hx = lambda s: np.array([int(s[i:i + 2], 16) / 255 for i in (1, 3, 5)]); lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); col = np.where(roof[:, None], hx('#a5714f'), np.where(wall[:, None], hx('#c9bda6'), np.where((top & ~wide)[:, None], hx('#c6bca8'), hx('#77804c')))); C = np.sqrt(lin(col)); C = np.repeat(C[:, None], 3, 1); foot = np.where(wall[:, None], .62 + .38 * np.clip((P[..., 1] - low[t[..., 1].clip(0, N - 1), t[..., 0].clip(0, N - 1)]) / 3, 0, 1), 1.)
    V = [P.reshape(-1, 3), np.repeat(n[:, None], 3, 1).reshape(-1, 3), u.reshape(-1, 2), np.c_[C.reshape(-1, 3), foot.ravel()], np.repeat(lay, 3)]; print('Castel Beseno: triangles', len(P), 'roofs m2', int(r.sum() / 4))
    # windows of the two palaces that look down on the road: found on the measured wall by walking towards it
    w = []; h_ = lambda x, z: S[int(np.clip((z - GZ) * 2, 0, N - 1)), int(np.clip((x - GX) * 2, 0, N - 1))]
    for a, b, k, ys, ww, wh in ((W([(400, 800)])[0], W([(500, 635)])[0], 6, (245.6, 249.6), 1.1, 1.7), (W([(180, 938)])[0], W([(298, 858)])[0], 7, (244.6, 248.4, 251.6), 1., 1.5), (W([(612, 446)])[0], W([(645, 398)])[0], 2, (247.8, 251.), 1., 1.5), (W([(560, 480)])[0], W([(500, 575)])[0], 4, (243.4,), .5, 1.1)):
        a, b = np.array(a), np.array(b); d = (b - a) / np.hypot(*(b - a)); nn = np.array([d[1], -d[0]]); nn = -nn if nn[0] > 0 else nn # outwards = west
        for y in ys:
            for i in range(k):
                q0 = a + (b - a) * (i + .5) / k + nn * 5; hit = next((s for s in np.arange(0, 14, .25) if h_(*(q0 - nn * s)) > y + wh + .3), None)
                if hit is None: continue
                q1 = q0 - nn * (hit - .55); w.append((q1, nn, d, y, ww, wh))
    for q1, nn, d, y, ww, wh in w:
        for g, cc, la in ((.16, '#d8cfbd', 'stone'), (0., '#1d1a17', 'plaster')):
            p = [(q1 + nn * (.10 if g == 0 else 0) + d * s * (ww / 2 + g), y + v) for s, v in ((-1, -g), (1, -g), (1, wh + g), (-1, wh + g))]; p = np.array([[a[0], v, a[1]] for a, v in p]); p = p[[0, 1, 2, 0, 2, 3]]; V[0] = np.r_[V[0], p]; V[1] = np.r_[V[1], np.tile([nn[0], 0, nn[1]], (6, 1))]; V[2] = np.r_[V[2], p[:, [0, 1]]]; V[3] = np.r_[V[3], np.tile(np.r_[np.sqrt(lin(hx(cc))), 1], (6, 1))]; V[4] = np.r_[V[4], np.full(6, LAY[la])]
    print('windows', len(w)); m = len(V[0]); b = V[0].astype('<f4').tobytes() + np.c_[(V[1] * 127).round(), np.zeros(m)].astype('<i1').tobytes() + V[2].astype('<f4').tobytes() + (V[3] * 255).round().clip(0, 255).astype('<u1').tobytes() + V[4].astype('<u1').tobytes(); open(O + 'landmarks.bin', 'wb').write(b); json.dump([dict(name='Castel Beseno', n=m)], open(O + 'landmarks.json', 'w')); print('KB', len(b) // 1024); return M, G
def hill(M, G):
    import valley as v; f = D + 'mid_before_castle.npz'
    if not os.path.exists(f): shutil.copy(D + 'mid.npz', f)
    q = np.load(f); H, ins = q['h'].astype(np.float64), q['ins'].astype(np.float64); ax, az = v.MX + np.arange(v.MN) * v.MS, v.MZ + np.arange(v.MN) * v.MS; A = grid.arr('dtm', np.uint16, .5); j = np.flatnonzero(np.abs(ax + 950) < 420); i = np.flatnonzero(np.abs(az - 13960) < 420); X, Z = np.meshgrid(ax[j], az[i]); s = np.zeros(X.shape); c = np.zeros(X.shape)
    for a in np.arange(-3.75, 4, 1.5):
        for b in np.arange(-3.75, 4, 1.5): e = np.asarray(A[((Z + b - Z0) * 2).astype(int), ((X + a - X0) * 2).astype(int)]).astype(float); o = e > 5000; s += np.where(o, e, 0); c += o
    has = c > 20; m = np.where(has, s / np.maximum(c, 1) / 100 - 190, 0); d = nd.distance_transform_edt(has); k = np.clip(d / 6, 0, 1) * np.clip((410 - np.maximum(np.abs(X + 950), np.abs(Z - 13960))) / 60, 0, 1); s_ = np.ix_(i, j); H[s_] = m * k + H[s_] * (1 - k); np.savez_compressed(D + 'mid.npz', h=H.astype(np.float32), ins=ins.astype(np.float32))
    Hm = H - np.clip(ins / v.MS, 0, 3) * v.MS * .10 - (ins > 0) * 2.; low = nd.minimum_filter(np.where(G > 0, G, 999), 33) # under the castle the hill mesh keeps out of the way
    for a in range(len(i)):
        for b in range(len(j)):
            r, t = int(round((Z[a, b] - GZ) * 2)), int(round((X[a, b] - GX) * 2))
            if 0 <= r < N and 0 <= t < N and M[r, t]: Hm[i[a], j[b]] = low[r, t] - 1.5
    P = np.load(D + 'track.npz')['p']; XX, ZZ = np.meshgrid(ax, az); D0 = np.kron(cKDTree(P[::10]).query(np.c_[XX[::4, ::4].ravel(), ZZ[::4, ::4].ravel()], workers=6)[0].reshape(XX[::4, ::4].shape), np.ones((4, 4)))[:v.MN, :v.MN]; ring = .30 + .0021 * D0; tol = np.where((ins < 0) & (ins > -40), .25, ring); tol[s_] = np.minimum(tol[s_], np.where(np.hypot(X + 950, Z - 13960) < 220, .7, 9)); J = json.load(open(O + 'far.json')); J['mid']['tiles'] = v.write('mid', v.MX, v.MZ, v.MS, Hm, tol, ins, v.MN); v.normals('mid', H[:-1, :-1].reshape(1536, 2, 1536, 2).mean((1, 3)), 16); json.dump(J, open(O + 'far.json', 'w'))
if __name__ == '__main__':
    from bake_layers import layers; LAY = layers(); M, G = castle(); hill(M, G)
