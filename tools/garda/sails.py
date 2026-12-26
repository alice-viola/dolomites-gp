"""Windsurfers and sailing boats on the lake: tracks across the wind (east-west, the Ora blows from the south), all on open water, near enough to the road to be seen -> assets/garda/sails.json: [x0, z0, x1, z1, kind (0 board, 1 boat), speed m/s, colour, phase]"""
import sys, json, numpy as np; sys.path[:0] = ['tools', 'tools/garda']; import lake; from scipy.spatial import cKDTree; from scipy import ndimage as nd
T = np.load('data/garda/track.npz'); P = T['p']; tree = cKDTree(P); rng = np.random.default_rng(5); ST = 8.; x0, z0, w, h = -22900., 19000., 4600., 6400.; M = lake.mask(x0, z0, int(w / ST), int(h / ST), ST).astype(bool); D = nd.distance_transform_edt(M) * ST; at = lambda x, z: D[np.clip(((z - z0) / ST).astype(int), 0, D.shape[0] - 1), np.clip(((x - x0) / ST).astype(int), 0, D.shape[1] - 1)]
R, used = [], []
def put(n, kind, zone, far, clear, ln, sp):
    k = 0
    for _ in range(40000):
        if k == n: break
        s = rng.integers(*zone); d = rng.uniform(*far); q = P[s] + T['nr'][s] * d; L = rng.uniform(*ln); a = rng.normal(0, .16); u = np.array([np.cos(a), np.sin(a)]) * L / 2; e = np.linspace(-1, 1, 25)[:, None] * u + q
        if at(e[:, 0], e[:, 1]).min() < clear or tree.query(e)[0].min() < clear or any(np.hypot(*(q - o)) < r for o, r in used): continue
        R.append([*(q - u).round(1), *(q + u).round(1), kind, round(float(rng.uniform(*sp)), 1), int(rng.integers(0, 8)), round(float(rng.uniform(0, 1)), 3)]); used.append((q, 26 if kind == 0 else 90)); k += 1
    print('kind', kind, 'metres', zone, 'placed', k)
put(34, 0, (9700, 10900), (60, 700), 35, (90, 260), (8, 13)); put(14, 0, (7950, 9100), (60, 600), 35, (90, 260), (8, 13)); put(10, 0, (5100, 5600), (60, 500), 35, (90, 240), (8, 13)); put(16, 0, (145, 1500), (60, 450), 35, (90, 240), (8, 13))
put(7, 1, (9700, 10900), (250, 1100), 90, (200, 420), (2.2, 3.6)); put(5, 1, (5060, 8900), (200, 900), 90, (200, 420), (2.2, 3.6)); put(6, 1, (145, 4100), (150, 700), 90, (200, 380), (2.2, 3.6))
json.dump([[float(v) if isinstance(v, (float, np.floating)) else int(v) for v in r] for r in R], open('assets/garda/sails.json', 'w'), separators=(',', ':')); print(len(R), 'sails')
