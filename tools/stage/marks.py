"""Ground under bridges, zebra crossings, lamps, signals, benches along the race -> assets/rovereto/props.json. On the lap's own streets the lap's things are taken as they are."""
import sys, json, numpy as np; sys.path[:0] = ['tools', 'tools/stage']; import grid; from geo import ll2xz; from grid import D; from scipy.spatial import cKDTree
O = 'assets/rovereto/'; T = np.load(D + 'track.npz'); p, nr, wl, wr, bl, br, y, cf, surf = [T[k] for k in ('p', 'nr', 'wl', 'wr', 'bl', 'br', 'y', 'cf', 'surf')]; I0, S0 = int(T['I0']), int(T['S0']); n = len(p); tree = cKDTree(p); M = json.load(open(O + 'track.json')); gs = grid.arr('gs', np.float32, 1., 1); g = lambda x, z: grid.sample(gs, np.atleast_1d(x), np.atleast_1d(z), 1., 1); lap = json.load(open('assets/props.json')); lp = np.load('data/track.npz')['p']
out = dict(bridges=[], zebra=[], lamps=[], signals=[], benches=[], bins=[], cabinets=[])
for a, b, k in M['structures']:
    if k == 'bridge': i = np.arange(a - 2, b + 3); h = np.min([g(p[i, 0] + nr[i, 0] * q, p[i, 1] + nr[i, 1] * q) for q in (-3, 0, 3)], 0); out['bridges'].append(dict(a=a, b=b, g=[round(float(v), 1) for v in np.where(np.isfinite(h), h, y[i] - 6)]))
E = json.load(open('raw/rovereto/land.json'))['elements'] + json.load(open('raw/rovereto/roads.json'))['elements']; E = {e['id']: e for e in E if e['type'] == 'node'}.values(); off = lambda i: 12345 # lap metre + 12345 = race metre on the shared streets
for e in E:
    t = e.get('tags', {}); x, z = ll2xz(e['lat'], e['lon']); x, z = float(x), float(z); d0, i = tree.query([x, z])
    if d0 > 220: continue
    d = float((np.array([x, z]) - p[i]) @ nr[i]); w, b = (wl[i], bl[i]) if d < 0 else (wr[i], br[i])
    if t.get('highway') == 'crossing' and abs(d) < w + 1.5 and d0 < w + 2 and surf[i] == 0: out['zebra'].append(int(i))
    k = {'street_lamp': 'lamps', 'traffic_signals': 'signals'}.get(t.get('highway')) or {'bench': 'benches', 'waste_basket': 'bins'}.get(t.get('amenity')) or {'street_cabinet': 'cabinets'}.get(t.get('man_made'))
    if not k or i >= I0 - 30: continue # the lap's streets have theirs
    m = .75 if k != 'lamps' else .62
    if abs(d) < b + m and d0 < 30: sd = np.sign(d if d else 1); x, z = p[i] + nr[i] * sd * (b + m); yy = float(y[i] + cf[i] * sd * (b + m))
    else: yy = float(g(x, z)[0])
    if yy == yy: out[k].append([round(float(x), 2), round(yy, 2), round(float(z), 2), round(float(np.arctan2(p[i][0] - x, -(p[i][1] - z))), 2), round(float(d0), 1)])
# lamps where the map knows none: every 28 m on one side in the villages, every 52 m left and right in turn on the country road. In reality it is dark there, but at night nobody could see the road at 300 km/h
L = np.array([q[:3] for q in out['lamps']]); near = cKDTree(L[:, [0, 2]]) if len(L) else None; sec = M['sections']; added = 0; last = -99
for i in range(20, I0 - 40):
    name = next((k for a, b, k in sec if a <= i <= b), ''); town = not any(q in name for q in ('SS12', 'Tangenziale', 'Bypass'))
    if i - last < (28 if town else 52) or any(a - 6 <= i <= b + 6 for a, b, k in M['structures'] if k == 'tunnel' or town): continue
    sd = (1 if (i // 400) % 2 else -1) if town else 1 - added % 2 * 2; b = br[i] if sd > 0 else bl[i]; q = p[i] + nr[i] * sd * (b + .62)
    if near is not None and near.query(p[i])[0] < (26 if town else 34): continue
    out['lamps'].append([round(float(q[0]), 2), round(float(y[i] + cf[i] * sd * (b + .62)), 2), round(float(q[1]), 2), round(float(np.arctan2(p[i][0] - q[0], -(p[i][1] - q[1]))), 2), round(float(b + .62), 1)]); last = i; added += 1
# from the lap: everything close to the shared streets
for k in ('lamps', 'signals', 'benches', 'bins', 'cabinets'):
    for q in lap[k]:
        d0, i = tree.query([q[0], q[2]])
        if i >= I0 - 30 and d0 < 220: out[k].append([*q[:4], round(float(d0), 1)])
for i in lap['zebra']:
    d0, j = tree.query(lp[i])
    if d0 < .6 and j >= I0 - 30: out['zebra'].append(int(j))
z = sorted(set(out['zebra'])); keep = []
for q in z:
    if not keep or q - keep[-1] > 7: keep.append(q)
out['zebra'] = keep; json.dump(out, open(O + 'props.json', 'w'), separators=(',', ':')); print({k: len(v) for k, v in out.items()}, 'lamps added', added)
