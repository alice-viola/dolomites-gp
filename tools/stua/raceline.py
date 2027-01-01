"""Racing line, speed profile and kerbs of the one-way race, as build_line.py does for the lap -> assets/stua/line.{bin,json}"""
import numpy as np, json, scipy.sparse as sp, scipy.sparse.linalg as sl; from scipy import ndimage as nd
D, O = 'data/stua/', 'assets/stua/'; T = np.load(D + 'track.npz'); p, nr, y, cf, wl, wr, bl, br, kap, surf = [T[k] for k in ('p', 'nr', 'y', 'cf', 'wl', 'wr', 'bl', 'br', 'kap', 'surf')]; n = len(p); M = json.load(open(O + 'track.json'))
# minimum curvature inside the track limits; both ends are free. The line stays .4 m further from the edge than on the other climbs: this road is narrower and faster (191 km/h on average, 156 to Monte Bondone), and drivers with keys touched the barriers too often
D2 = sp.diags([1, -2, 1], [0, 1, 2], shape=(n - 2, n), format='csr'); D1 = sp.diags([-1, 1], [0, 1], shape=(n - 1, n), format='csr'); I = sp.identity(n, format='csr')
room = lambda b, w: np.where(b - w > .7, 1.15, 1.35);  lo = np.minimum(-(wl - room(bl, wl)), -.2); hi = np.maximum(wr - room(br, wr), .2)
tight = nd.gaussian_filter1d(nd.maximum_filter1d(np.clip((np.abs(kap) - 1 / 14) / (1 / 9 - 1 / 14), 0, 1), 15) * .65, 4); lo = np.where(kap < 0, np.minimum(lo + tight, -.2), lo); hi = np.where(kap > 0, np.maximum(hi - tight, .2), hi) # the car cuts a hairpin by up to 0.9 m
# in a hairpin the points of the inner side lie closer together: the bend is measured on the line itself, five times over, not on the middle of the road
x = np.zeros(n); z = np.zeros(n)
for again in range(6):
    L = p + nr * nd.gaussian_filter1d(x, 2, mode='nearest')[:, None]; g = np.gradient(L, axis=0)[1:-1]; l = np.maximum(np.hypot(*g.T), .3); w = 1 / l ** 2; Nx, Nz = -g[:, 1] / l * w, g[:, 0] / l * w
    A = sp.diags(Nx) @ D2 @ sp.diags(nr[:, 0]) + sp.diags(Nz) @ D2 @ sp.diags(nr[:, 1]); c = Nx * (D2 @ p[:, 0]) + Nz * (D2 @ p[:, 1]); B = D2 @ sp.diags(np.ones(n)); Q = A.T @ A + 1e-5 * D1.T @ D1 + 3e-3 * B.T @ B * .1 + 1e-9 * I; q = A.T @ c; rho = 2e-4; K = sl.splu((Q + rho * I).tocsc()); u = np.zeros(n)
    for it in range(1500 if again < 5 else 4500):
        x_ = K.solve(rho * (z - u) - q); z = np.clip(x_ + u, lo, hi); u += x_ - z
        if it in (500, 1000): rho *= .25; u *= 4; K = sl.splu((Q + rho * I).tocsc())
    x = .4 * x + .6 * z if 0 < again < 5 else z
G = lambda a, s: nd.gaussian_filter1d(a, s, mode='nearest'); d = G(np.clip(x, lo, hi), 2.5); L = p + nr * d[:, None]; T1 = np.gradient(L, axis=0); ds = np.linalg.norm(T1, axis=1); T1 /= ds[:, None]; T2 = np.gradient(T1, axis=0) / ds[:, None]; k = G(T1[:, 0] * T2[:, 1] - T1[:, 1] * T2[:, 0], 2)
print('line length', ds.sum().round(1), 'min radius', (1 / np.abs(k).max()).round(1), 'centre line min radius', (1 / np.abs(kap).max()).round(1))
m, g, rho_a, ClA, CdA, Pw = 640, 9.81, 1.2, 3.7, 1.25, 655e3; mu = np.where(surf == 1, 1.30, 1.60); yy = y + cf * d; s1 = np.gradient(yy) / ds; kv = G(np.gradient(s1) / ds, 4); F = lambda v, i: np.maximum(m * (g + v * v * kv[i]) + .5 * rho_a * ClA * v * v, m * 2.0); v = np.full(n, 95.)
for _ in range(60): N = F(v, np.arange(n)); v = .5 * v + .5 * np.minimum(95., np.sqrt(np.maximum(9, (mu * N / m) * .97 / np.maximum(np.abs(k), 1e-5))))
v[M['finish'] + 300:] = np.minimum(v[M['finish'] + 300:], 12); v[-12:] = 3 # the race is over: brake to a stand
def grip(v, i): N = F(v, i); a = v * v * abs(k[i]); H = mu[i] * N / m; return np.sqrt(max(.04, 1 - (a / H) ** 2)) * H
for i in range(n - 2, -1, -1): j = i + 1; a = grip(v[j], j) * .90 + .5 * rho_a * CdA * v[j] ** 2 / m + g * s1[j]; v[i] = min(v[i], np.sqrt(v[j] ** 2 + 2 * max(a, 1) * ds[i]))
v[:M['start'] - 6] = np.minimum(v[:M['start'] - 6], 14) # nobody comes from behind the grid: the clock starts from a stand
for i in range(n - 1): a = min(grip(v[i], i) * .62, Pw / max(v[i], 8) / m) - .5 * rho_a * CdA * v[i] ** 2 / m - g * s1[i]; v[i + 1] = min(v[i + 1], np.sqrt(max(v[i] ** 2 + 2 * a * ds[i], 9)))
ax = np.gradient(v ** 2) / (2 * ds); R = slice(M['start'], M['finish']); t = (ds / v)[R].sum(); print('ideal time', int(t // 60), 'min', round(t % 60, 1), 's | km/h min/mean/max', (v[R].min() * 3.6).round(), (ds[R].sum() / t * 3.6).round(), (v.max() * 3.6).round())
rub = np.clip(np.maximum(-G(ax, 6) / 30, np.abs(k) * v * v / 38), 0, 1); rub = np.clip(.28 + .72 * G(rub, 10), 0, 1); np.c_[d, v, ax, rub].astype('<f4').tofile(O + 'line.bin')
R = []; ks = G(np.abs(k), 8); st = np.zeros(n, bool)
for a, b, _ in M['structures']: st[a - 3:b + 4] = True
for side, (w, b, e) in enumerate(((wl, bl, wl + d), (wr, br, wr - d))):
    on = (e < 1.75) & (ks > 1 / 170) & (b - w > .62) & (surf == 0) & ~st; on = nd.binary_opening(nd.binary_closing(on, np.ones(15)), np.ones(9)); on = nd.binary_dilation(on, np.ones(9)) & (b - w > .5) & ~st; lab, c = nd.label(on)
    for q in range(1, c + 1): i = np.where(lab == q)[0]; (len(i) >= 9) and R.append([int(i[0]), int(i[-1]), side])
corners = []; lab, c = nd.label(ks > 1 / 110)
for q in range(1, c + 1): i = np.where(lab == q)[0]; j = i[np.argmax(ks[i])]; corners.append([int(i[0]), int(j), int(i[-1]), int(np.sign(k[j])), round(float(v[i].min() * 3.6))])
json.dump(dict(ideal=round(float(t), 2), kerbs=R, corners=corners), open(O + 'line.json', 'w')); print('kerbs', len(R), sum(b - a for a, b, _ in R), 'm | corners', len(corners), '| slowest', sorted((c[4], c[1]) for c in corners)[:8], '| metres above 270 km/h', int((v * 3.6 > 270).sum()), 'above 200', int((v * 3.6 > 200).sum()))
