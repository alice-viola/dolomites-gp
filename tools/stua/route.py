"""The real road from Avio to Pra da Stua as one line: SP208 from Via Monte Baldo (behind the start) through Via Valle dei Molini to the reservoir, and the road behind it for braking -> raw/stua/route.npz: p every 2 m, id of the street for each point; prints where each street begins"""
import sys, json, heapq, numpy as np; sys.path[:0] = ['tools']; from geo import ll2xz
W = {e['id']: e for e in json.load(open('raw/stua/roads.json'))['elements'] if e['type'] == 'way'}; key = lambda q: (round(q['lat'], 7), round(q['lon'], 7)); G = {}; LL = {}
for i, e in W.items():
    if e['tags'].get('ref') != 'SP208' and i not in (): continue
    g = e['geometry']; x, z = ll2xz(np.array([q['lat'] for q in g]), np.array([q['lon'] for q in g])); d = np.hypot(np.diff(x), np.diff(z)); one = e['tags'].get('oneway') == 'yes'
    for k in range(len(g)): LL[key(g[k])] = (float(x[k]), float(z[k]))
    for k in range(len(d)): a, b = key(g[k]), key(g[k + 1]); G.setdefault(a, []).append((b, float(d[k]), i)); G.setdefault(b, []).append((a, float(d[k]) * (1.0 if not one else 50), i)) # never against a one-way street
near = lambda la, lo: min(LL, key=lambda k: (k[0] - la) ** 2 + ((k[1] - lo) * .694) ** 2)
def path(s, t):
    D = {s: 0.}; pr = {}; H = [(0., s)]
    while H:
        d, u = heapq.heappop(H)
        if u == t: break
        if d > D[u]: continue
        for v, l, i in G.get(u, []):
            if d + l < D.get(v, 1e18): D[v] = d + l; pr[v] = (u, i); heapq.heappush(H, (d + l, v))
    L = [(t, None)]
    while L[-1][0] != s: u, i = pr[L[-1][0]]; L[-1] = (L[-1][0], i); L.append((u, i))
    return L[::-1]
A, B = [tuple(map(float, a.split(','))) for a in (sys.argv[1:3] if len(sys.argv) > 2 else ('45.7325453,10.9393326', '45.7814765,10.9133412'))]; L = path(near(*A), near(*B)); P = np.array([LL[k] for k, _ in L]); I = [i for _, i in L]
s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; q = np.arange(0, min(s[-1], 12700), 2.); p = np.c_[np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])]; ids = np.array(I)[np.minimum(np.searchsorted(s, q), len(I) - 1)]
np.savez('raw/stua/route.npz', p=p, s0=q, id=ids); print('length', s[-1].round(), 'x', p[:, 0].min().round(), p[:, 0].max().round(), 'z', p[:, 1].min().round(), p[:, 1].max().round())
for i in dict.fromkeys(ids.tolist()): t = W[i]['tags']; a = q[ids == i]; len(a) and print(int(a[0]), i, t.get('name'), t.get('highway'), t.get('oneway'), t.get('lanes'), t.get('width'), t.get('junction'), t.get('bridge'), t.get('tunnel'), t.get('maxspeed'))
