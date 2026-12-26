"""Parked cars, spectators, stands, signs, flags and banners from Rovereto to Trento -> assets/rovereto/street.json. Every place is checked against houses, trees, lamps, slopes and the road itself. On the streets shared with the lap, the lap's own objects are taken over."""
import sys, json, os, numpy as np; np.seterr(all='ignore'); sys.path[:0] = ['tools', 'tools/stage']; import grid, osm; from grid import D, X0, Z0; from scipy.spatial import cKDTree; from scipy import ndimage as nd
O = 'assets/rovereto/'; T = np.load(D + 'track.npz'); p, nr, bl, br, y, cf = [T[k] for k in ('p', 'nr', 'bl', 'br', 'y', 'cf')]; n = len(p); t = np.gradient(p, axis=0); t /= np.hypot(*t.T)[:, None]; M = json.load(open(O + 'track.json')); PR = json.load(open(O + 'props.json')); LI = json.load(open(O + 'line.json')); lap = json.load(open('assets/street.json')); OFF = 12345; SH = 22870; START, FIN = M['start'], M['finish']; rng = np.random.default_rng(5)
kind = np.zeros(n, int); rural = np.zeros((2, n), bool)
for a, b, k in M['structures']: kind[max(0, a - 3):b + 4] = 1 if k == 'bridge' else 2
for sd, a, b in M['rural']: rural[sd, a:b] = True
GS = grid.arr('gs', np.float32, 1., 1); MID = np.load(D + 'mid.npz')['h']; CL = grid.arr('cls', np.uint8); ST = grid.arr('standing', np.uint8, .5); NEAR = {tuple(q) for q in json.load(open(D + 'near.json'))}
def g(x, z):
    x, z = np.atleast_1d(x).astype(float), np.atleast_1d(z).astype(float); u, v = x - X0, z - Z0; j, i = np.clip(np.floor(u).astype(int), 0, grid.NX - 1), np.clip(np.floor(v).astype(int), 0, grid.NZ - 1); a, b = u - j, v - i; q = [np.asarray(GS[i + di, j + dj]) for di, dj in ((0, 0), (0, 1), (1, 0), (1, 1))]; h = (q[0] * (1 - a) + q[1] * a) * (1 - b) + (q[2] * (1 - a) + q[3] * a) * b; bad = np.min(q, 0) == 0
    if bad.any(): h[bad] = nd.map_coordinates(MID, [(z[bad] + 4096) / 8, (x[bad] + 16384) / 8], order=1, mode='nearest')
    return h
def cl(x, z):
    i, j = np.clip(np.floor(np.atleast_1d(z) - Z0).astype(int), 0, grid.NZ - 1), np.clip(np.floor(np.atleast_1d(x) - X0).astype(int), 0, grid.NX - 1); return np.asarray(CL[i, j])
_B = {}
def bd(x, z): # metres to the next building, up to 14
    x, z = np.atleast_1d(x), np.atleast_1d(z); i, j = np.floor((z - Z0) * 2).astype(int), np.floor((x - X0) * 2).astype(int); out = np.full(len(x), 14.); K = (i // 1024) * 100 + j // 1024
    for k in np.unique(K):
        a, b = k // 100, k % 100; m = K == k
        if k not in _B:
            r0, r1, c0, c1 = max(0, a * 1024 - 28), min(ST.shape[0], a * 1024 + 1052), max(0, b * 1024 - 28), min(ST.shape[1], b * 1024 + 1052); w = np.asarray(ST[r0:r1, c0:c1]) > 0; e = np.minimum(nd.distance_transform_edt(~w) * .5, 14) if w.any() else np.full(w.shape, 14.); _B[k] = (r0, c0, (e * 16).astype(np.uint8))
        r0, c0, e = _B[k]; out[m] = e[i[m] - r0, j[m] - c0] / 16.
    return out
tr = np.fromfile(O + 'trees.bin', np.dtype([('p', '<f4', 3), ('b', 'u1', 4)])); tk = cKDTree(tr['p'][:, [0, 2]]); lk = cKDTree(np.array([[q[0], q[2]] for k in ('lamps', 'signals', 'benches', 'bins', 'cabinets') for q in PR[k]])); track = cKDTree(p)
import pickle; rk = cKDTree(np.concatenate([np.concatenate([q[:-1] + (q[1:] - q[:-1]) * u for u in (0, .1, .2, .3, .4, .5, .6, .7, .8, .9)]) for _, _, _, q in pickle.load(open(D + 'rows.pkl', 'rb')) if len(q) > 1])) # vines and hedges
def tdist(x, z): # distance to the barrier, > 0 = outside
    d0, i = track.query(np.c_[x, z]); d = ((np.c_[x, z] - p[i]) * nr[i]).sum(1); return np.where(d0 > 40, d0 - 10, np.abs(d) - np.where(d < 0, bl[i], br[i])), i
def free(x, z, yaw, hl, hw, paved=True, slope=.5, tree=1.1):
    s, c = np.sin(yaw), np.cos(yaw); X = np.array([x + s * a + c * b for a in (-hl, 0, hl) for b in (-hw, 0, hw)]); Z = np.array([z - c * a + s * b for a in (-hl, 0, hl) for b in (-hw, 0, hw)])
    if tdist(X, Z)[0].min() < .32 or tk.query([x, z])[0] < tree or lk.query([x, z])[0] < .9 or rk.query([x, z])[0] < 1.6: return False
    if paved and not np.isin(cl(X, Z), [0, 1, 2, 5, 6]).all(): return False
    h = g(X, Z); return bd(X, Z).min() > .35 and h.max() - h.min() < slope
cars, cell = [], {}
def put(x, z, yaw, hl=2.25, hw=.92, gap=4.9, **k):
    a, b = int(x // 6), int(z // 6)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for u, v in cell.get((a + i, b + j), ()):
                if (u - x) ** 2 + (v - z) ** 2 < gap * gap: return False
    if not free(x, z, yaw, hl + .1, hw + .08, **k): return False
    s, c = np.sin(yaw), np.cos(yaw); f, b_, l, r = g([x + s * 1.3, x - s * 1.3, x - c * .8, x + c * .8], [z - c * 1.3, z + c * 1.3, z - s * .8, z + s * .8]); ty = int(rng.choice(5, p=[.40, .27, .16, .14, .03])); cell.setdefault((a, b), []).append((x, z)); cars.append([round(float(x), 2), round(float((f + b_) / 2), 2), round(float(z), 2), round(float(yaw % (2 * np.pi)), 3), round(float(np.arctan2(f - b_, 2.6)), 3), round(float(np.arctan2(l - r, 1.6)), 3), ty, int(rng.integers(0, 4096))]); return True
# 1. at the edge of the road, in the villages
for sd in (-1, 1):
    i = 60
    while i < SH - 8:
        b = bl[i] if sd < 0 else br[i]; q = p[i] + nr[i] * sd * (b + 1.62); yaw = np.arctan2(t[i][0], -t[i][1]) + (np.pi if (sd < 0) != (rng.random() < .12) else 0)
        if kind[i] == 0 and not rural[int(sd > 0), i] and abs(g(*q)[0] - (y[i] + cf[i] * sd * b)) < 1.2 and rng.random() < .62 and put(q[0], q[1], yaw + rng.normal(0, .015)): i += int(rng.uniform(5.2, 7.6))
        else: i += 2
n1 = len(cars); LAND = json.load(open('raw/rovereto/land.json'))['elements']; WAYS = [e for e in json.load(open('raw/rovereto/roads.json'))['elements'] if e['type'] == 'way' and 'geometry' in e and 'highway' in e.get('tags', {}) and not e['tags'].get('tunnel') and not e['tags'].get('bridge')]
# 2. car parks: marked places, then both sides of the lanes between the places
for e in LAND:
    if e.get('tags', {}).get('amenity') == 'parking_space' and e['type'] == 'way' and len(e.get('geometry', [])) in (5, 6):
        q = osm.geom(e['geometry'])[:4]; c = q.mean(0)
        if track.query(c)[0] > 140: continue
        a, b = q[1] - q[0], q[2] - q[1]; d = a if np.hypot(*a) > np.hypot(*b) else b
        if 3.8 < np.hypot(*d) < 7.5 and rng.random() < .7: put(c[0], c[1], np.arctan2(d[0], -d[1]) + np.pi * (rng.random() < .4), gap=2.25, slope=.7, tree=.8)
n2 = len(cars)
for e in WAYS:
    if e['tags'].get('service') != 'parking_aisle': continue
    q = osm.geom(e['geometry'])
    if track.query(q)[0].min() > 130: continue
    fill = rng.uniform(.35, .85)
    for a, b in zip(q[:-1], q[1:]):
        l = np.hypot(*(b - a)); d = (b - a) / max(l, 1e-6)
        for u in np.arange(1.6, l - 1.2, 2.55):
            for s in (-1, 1):
                if rng.random() < fill: c = a + d * u + np.array([-d[1], d[0]]) * s * 5.4; w = np.array([-d[1], d[0]]) * s * (1 if rng.random() < .6 else -1); put(c[0], c[1], np.arctan2(w[0], -w[1]) + rng.normal(0, .02), gap=2.3, slope=.7, tree=.8)
n3 = len(cars)
# 3. side streets and yards
W = dict(primary=8.5, secondary=8, tertiary=7, unclassified=6, residential=6, living_street=5.5, service=4.2)
for e in WAYS:
    k = e['tags']['highway']
    if k not in W or e['tags'].get('service') in ('parking_aisle', 'driveway'): continue
    q = osm.geom(e['geometry'])
    if track.query(q)[0].min() > 85: continue
    for a, b in zip(q[:-1], q[1:]):
        l = np.hypot(*(b - a))
        if l < 9: continue
        d = (b - a) / l; yaw = np.arctan2(d[0], -d[1])
        for sd in (-1, 1):
            u = 5 + rng.uniform(0, 3)
            while u < l - 5:
                c = a + d * u + np.array([-d[1], d[0]]) * sd * (W[k] / 2 - .35); far = track.query(c)
                if far[0] < 78 and far[1] < SH - 20 and rng.random() < .42 and bd(c[0], c[1])[0] < 13.5 and put(c[0], c[1], yaw + (np.pi if sd < 0 else 0)): u += rng.uniform(5.3, 7.5)
                else: u += 3.4
cars = [c for c in cars if track.query([c[0], c[2]])[1] < SH - 20]; print('cars at the edge', n1, 'marked places', n2 - n1, 'car parks', n3 - n2, 'side streets', len(cars) - n3)
# free depth behind the barrier
fd = np.zeros((2, n))
for j, sd in enumerate((-1, 1)):
    b = bl if sd < 0 else br; e = np.arange(.5, 14, .5); X = p[:, 0][:, None] + nr[:, 0][:, None] * sd * (b[:, None] + e); Z = p[:, 1][:, None] + nr[:, 1][:, None] * sd * (b[:, None] + e); sh = X.shape; h = g(X.ravel(), Z.ravel()).reshape(sh); y0 = (y + cf * sd * b)[:, None]; ok = (bd(X.ravel(), Z.ravel()).reshape(sh) > .4) & (np.abs(h - y0) < .3 + .24 * e) & (rk.query(np.c_[X.ravel(), Z.ravel()])[0].reshape(sh) > .9); dd = tdist(X.ravel(), Z.ravel())[0].reshape(sh); ok &= dd > .3; fd[j] = np.where(ok.all(1), 14, np.argmin(ok, 1) * .5) * (kind == 0)
np.save(D + 'freedepth.npy', fd); ck = cKDTree(np.array([[c[0], c[2]] for c in cars])); tr_r = tr['b'][:, 1] / 20.
# stands: whole footprint free. [s, side, extra distance, turn, length]
def stand(i, j, L, push):
    sd = 1 if j else -1; b = (br if j else bl)[i]; c = p[i] + nr[i] * sd * (b + 1.15 + push); yaw = np.arctan2(t[i][0], -t[i][1]) + (0 if j else np.pi); cy, sy = np.cos(yaw), np.sin(yaw); u, v = np.meshgrid(np.arange(-L / 2, L / 2 + .1, 1.5), np.arange(0, 6.4, .8)); X, Z = c[0] + sy * u + cy * v, c[1] - cy * u + sy * v; h = g(X.ravel(), Z.ravel()).reshape(X.shape) - (y[i] + cf[i] * sd * b)
    if tdist(X.ravel(), Z.ravel())[0].min() < .5 or bd(X.ravel(), Z.ravel()).min() < .5 or (h > .8 + v * .51).any() or h.min() < -2.0: return None
    q = np.c_[X.ravel(), Z.ravel()]; near = tk.query_ball_point(c, 24); crowd = sum(np.hypot(*(q - tr['p'][k][[0, 2]]).T).min() < 1.0 for k in near)
    return None if crowd or lk.query(q)[0].min() < .7 or rk.query(q)[0].min() < 1.2 else (c, yaw)
stands = []; want = [(START + 45, 12), (START - 60, 12), (START + 210, 60), (3820, 90), (4700, 300), (6900, 400), (7650, 200), (8400, 300), (10050, 300), (10700, 300), (13350, 300), (15300, 400), (17600, 500), (20100, 500), (21350, 300)]; st_xy = []
for s0, span in want:
    best = None
    for ds in sorted(range(-span, span + 1, 6), key=abs):
        i = s0 + ds
        if i < 20 or i > SH - 60 or any(abs(i - s[0]) < 60 for s in stands): continue
        for j in (0, 1):
            for L in (24, 18):
                for push in (0, .5):
                    r = stand(i, j, L, push)
                    if r and not best: best = (i, j, push, 0, L, r)
        if best: break
    if best: stands.append(list(best[:5])); st_xy.append((best[5][0], best[5][1], best[4])); print('stand at', best[0], 'side', best[1], 'length', best[4])
    else: print('no room for a stand near', s0)
def in_stand(q, m=1.0):
    for c, yaw, L in st_xy:
        d = np.asarray(q) - c; u, v = d @ [np.sin(yaw), -np.cos(yaw)], d @ [np.cos(yaw), np.sin(yaw)]
        if abs(u) < L / 2 + m and -m < v < 6.4 + m: return True
    return False
cars = [c for c in cars if not in_stand((c[0], c[2]), 2.6)]; stands += [[s + OFF, j, a, b, L] for s, j, a, b, L in lap['stands'] if s + OFF >= SH and s + OFF < n - 20]
# spectators: dense at the start, in the villages and outside of the corners, small groups in the open country
w = np.full(n, .0); w[20:START + 330] = 1.; w[START + 330:900] = .45
for a, b, v in ((900, 3100, .10), (3560, 4520, .30), (4640, 4800, .5), (6560, 6900, .55), (7400, 8330, .42), (9850, 10560, .32), (13240, 13420, .4), (15250, 15480, .35), (19900, 20350, .3), (21000, 21900, .25), (21900, SH, .14)): w[a:b] = np.maximum(w[a:b], v)
for a, m, b, sg, kmh in LI['corners']:
    if kmh < 75: w[max(0, m - 25):m + 45] = np.maximum(w[max(0, m - 25):m + 45], .55)
i = 5000
while i < SH - 400: k = int(rng.uniform(7, 22)); w[i:i + k] = np.maximum(w[i:i + k], .62); i += int(rng.uniform(210, 520))
ppl = []
for i in np.flatnonzero(w):
    if kind[i] or i >= SH: continue
    for j, sd in enumerate((-1, 1)):
        b = (bl if sd < 0 else br)[i]
        for row in range(3 if w[i] > .4 else 2):
            e = .55 + row * .72 + rng.uniform(-.12, .12)
            if fd[j][i] < e + .35 or rng.random() > w[i] * (.62, .42, .28)[row]: continue
            u = rng.uniform(-.4, .4); q = p[i] + t[i] * u + nr[i] * sd * (b + e)
            if ck.query(q)[0] < 2.1 or tk.query(q)[0] < .6 or lk.query(q)[0] < .45 or in_stand(q, .5): continue
            ppl.append([round(float(q[0]), 2), round(float(g(*q)[0]), 2), round(float(q[1]), 2), round(float((np.arctan2(-nr[i][0] * sd, nr[i][1] * sd) + rng.normal(0, .35)) % (2 * np.pi)), 2), int(rng.integers(0, 65536)), int(i)])
# speed signs, flags, banners. In open country banners only outside of the corners: they would hide the fields
lim = np.zeros(n, int) # the real limits, from the street map
for e in WAYS:
    v = e['tags'].get('maxspeed', '')
    if v.isdigit(): q = osm.geom(e['geometry']); q = np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.hypot(*(b - a)))))[:, None] for a, b in zip(q[:-1], q[1:])]); d_, k_ = track.query(q); lim[k_[d_ < 4]] = int(v)
k_ = np.flatnonzero(lim); lim = lim[k_[np.clip(np.searchsorted(k_, np.arange(n), 'right') - 1, 0, None)]]; lim = np.where(np.isin(lim, [30, 50, 70, 90]), lim, 50); turn = np.flatnonzero(np.diff(lim)) + 2; print('limits', [(int(i), int(lim[i])) for i in turn if i < SH][:60])
signs = []; i = 430
while i < SH - 200:
    for k in range(0, 60, 3):
        q = i + k
        if kind[q] == 0 and fd[1][q] > .9: signs.append([q, 1, int(lim[q])]); break
    w_ = turn[turn > i + 90]; i = min(i + int(rng.uniform(620, 900)), int(w_[0]) if len(w_) else n)
flags = [[i, j] for i in list(range(24, START + 330, 14)) + list(range(7560, 7900, 18)) + list(range(10010, 10260, 18)) for j in (0, 1) if fd[j][i] > 1.1 and kind[i] == 0 and not in_stand(p[i] + nr[i] * (1 if j else -1) * ((br if j else bl)[i] + .7), .6)]
ads = []
for a, m, b, sg, kmh in LI['corners']:
    j = 0 if sg > 0 else 1; s0, s1 = m - 6, min(m + 44, b + 22)
    if m < SH and kmh * 3.6 < 235 and not kind[max(0, s0):s1].any(): ads.append([int(s0), int(s1), j])
for a in range(260, SH - 300, 330):
    j = (a // 330) % 2
    if not kind[a:a + 36].any() and not rural[j, a:a + 36].any() and all(abs(a - q[0]) > 90 for q in ads): ads.append([a, a + 36, j])
# from the lap
mine = lambda x, z: (lambda q: q[1] >= SH and q[0] < 170)(track.query([x, z])); cars += [c for c in lap['cars'] if mine(c[0], c[2])]; ppl += [[*q[:5], q[5] + OFF] for q in lap['people'] if SH <= q[5] + OFF < n - 40]; ppl += [[*q[:5], q[5] + 25863] for q in lap['people'] if q[5] + 25863 < n - 6]; signs += [[s + OFF, j, v] for s, j, v in lap['signs'] if SH <= s + OFF < n - 20]; flags += [[s + OFF, j] for s, j in lap['flags'] if SH <= s + OFF < n - 10] + [[s + 25863, j] for s, j in lap['flags'] if s + 25863 < n - 10]; ads += [[a + OFF, b + OFF, j] for a, b, j in lap['ads'] if SH <= a + OFF and b + OFF < n - 8] + [[a + 25863, b + 25863, j] for a, b, j in lap['ads'] if b + 25863 < n - 8]
out = dict(cars=cars, people=ppl, stands=stands, signs=signs, flags=flags, ads=ads); json.dump(out, open(O + 'street.json', 'w'), separators=(',', ':')); print({k: len(v) for k, v in out.items()}, 'KB', os.path.getsize(O + 'street.json') // 1024)
