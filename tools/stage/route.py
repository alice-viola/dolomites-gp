"""The road Rovereto (Corso Bettini) -> Trento (Piazza del Duomo): shortest way over the OpenStreetMap streets through fixed points, then the lap's own line for the last 3 km.
Writes raw/rovereto/route.npz: q (n,2) points 2 m apart, w the street of each point, j the index where the lap's line begins."""
import sys, json, heapq, math, numpy as np; sys.path[:0] = ['tools', 'tools/stage']; import osm
from geo import ll2xz
OK = dict(motorway=9, trunk=1, primary=1, secondary=1.3, tertiary=1.5, unclassified=1.8, residential=1.8, living_street=1.9, pedestrian=2, busway=1, construction=1, trunk_link=1.1, primary_link=1.1, secondary_link=1.3, tertiary_link=1.4)
adj, pos, tag = {}, {}, {}  # the road is closed for the race: only split roads and roundabouts keep their direction
for e, t, g in osm.ways('roads', lambda t: t.get('highway') in OK):
    w = OK[t['highway']]; one = t.get('junction') in ('roundabout', 'circular') or t.get('oneway') == 'yes' and t['highway'].split('_')[0] in ('motorway', 'trunk', 'primary', 'secondary', 'tertiary'); tag[e['id']] = t
    for n, p in zip(e['nodes'], g): pos[n] = p
    for a, b in zip(e['nodes'], e['nodes'][1:]):
        L = float(np.hypot(*(pos[a] - pos[b]))); adj.setdefault(a, []).append((b, L * w, e['id'])); adj.setdefault(b, [])
        if not one: adj[b].append((a, L * w, e['id']))
for a, b in ((1559684264, 9196362), (1520972287, 359925875), (729617249, 268262220)): L = float(np.hypot(*(pos[a] - pos[b]))); adj[a].append((b, L * .9, 0)); adj[b].append((a, L * .9, 0))  # two short bridges of the SS12 are not in the map; straight on into old Calliano instead of round the small roundabout
tag[0] = dict(highway='primary', ref='SS12')
ids = np.array(list(adj)); XY = np.array([pos[i] for i in ids])
def near(p, r=60):
    d = np.hypot(*(XY - p).T); k = np.argsort(d)[:40]; return [(ids[i], d[i]) for i in k if d[i] < r]
# fixed points in race order (local metres); each is reached at the nearest street node
WAY = json.load(open('tools/stage/way.json'))
def dij(src, goal):
    D, P, H = {n: c for n, c in src.items()}, {}, [(c, n) for n, c in src.items()]; heapq.heapify(H); G = dict(goal); best = None; low = 1e18
    while H:
        c, n = heapq.heappop(H)
        if c > D.get(n, 1e18): continue
        if c > low: break
        if n in G and c + 12 * G[n] < low: best = n; low = c + 12 * G[n]
        for b, w, i in adj[n]:
            k = c + w
            if k < D.get(b, 1e18): D[b] = k; P[b] = (n, i); heapq.heappush(H, (k, b))
    if best is None: raise SystemExit('no way')
    path = [(best, None)]
    while path[-1][0] in P: a, i = P[path[-1][0]]; path[-1] = (path[-1][0], i); path.append((a, None))
    return path[::-1]
if __name__ == '__main__':
    cur = near(WAY[0][1:3])[0][0]; full = [(cur, None)]
    for nm, x, z in WAY[1:]:
        p = dij({cur: 0}, dict(near((x, z)))); full += p[1:]; cur = p[-1][0]; print(f'{nm:34s} {len(p):4d} nodes {sum(np.hypot(*(pos[a[0]] - pos[b[0]])) for a, b in zip(p, p[1:])):7.0f} m')
    P = np.array([pos[n] for n, _ in full]); w = [i for _, i in full]; C = np.load('data/centerline.npz'); c = C['p']; J = json.load(open('tools/stage/way.json')); 
    k = np.argmin(np.hypot(*(c - P[-1]).T)); print('joins the lap at', k, 'distance', np.hypot(*(c[k] - P[-1])).round(1))
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; u = np.arange(0, s[-1], 2.0); q = np.c_[np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1])]; seg = np.clip(np.searchsorted(s, u, 'right'), 1, len(P) - 1); ways = np.array([w[i] or 0 for i in seg]); tail = np.r_[c[k:], c[:420]][::2]; j = len(q); q = np.r_[q, tail]
    np.savez('raw/rovereto/route.npz', p=q, w=np.r_[ways, np.zeros(len(tail), int)], j=j, k=k); print('length', round(len(q) * 2 / 1000, 2), 'km, own part', round(j * 2 / 1000, 2))
    last = None
    for i in range(j):
        t = tag[ways[i]]; n = (t.get('ref', '') + ' ' + t.get('name', '') + (' (o)' if t.get('junction') else '')).strip() + ' ' + t['highway']
        if n != last: print(f'  {i * 2:6d} m  {n}  {q[i].round()}'); last = n
