"""The real road from Rovereto to Patone as one line: the bridge over the Adige at Borgo Sacco (behind the start), Via al Ponte and Via Cornalè, over the motorway, round the roundabout of the Destra Adige road, SP45 past Isera and Reviano to the square of Patone, and Via Diaz behind it for braking -> raw/patone/route.npz: p every 2 m, id of the street for each point; prints where each street begins"""
import sys, json, heapq, numpy as np; sys.path[:0] = ['tools']; from geo import ll2xz
W = {e['id']: e for e in json.load(open('raw/patone/roads.json'))['elements'] if e['type'] == 'way'}; key = lambda q: (round(q['lat'], 7), round(q['lon'], 7)); G = {}; LL = {}
VIA = [(45.884584, 11.017791), (45.884335, 11.016671), (45.884812, 11.014214), (45.880896, 11.008869), (45.88229, 11.009558), (45.882354, 11.009084), (45.888430, 10.999570), (45.901975, 11.000557), (45.902693, 11.000342), (45.903187, 11.000679), (45.904018, 11.00085), (45.904482, 11.001257), (45.907900, 11.003800)]
for i, e in W.items():
    T = e['tags']; kind = T.get('highway')
    if kind not in ('primary', 'secondary', 'tertiary', 'tertiary_link', 'unclassified', 'residential') and i not in (1335773465, 172440753): continue # the square of Patone and Via Diaz
    far = 1. if T.get('ref') in ('SP45', 'SP90', 'SP90dir') or 'SP 45' in T.get('name', '') else 4. # the main road first, not the short cuts beside it
    g = e['geometry']; x, z = ll2xz(np.array([q['lat'] for q in g]), np.array([q['lon'] for q in g])); d = np.hypot(np.diff(x), np.diff(z)); one = (T.get('oneway') == 'yes' or T.get('junction') == 'roundabout') and not (T.get('name') == 'Via al Ponte' and kind == 'unclassified')
    for k in range(len(g)): LL[key(g[k])] = (float(x[k]), float(z[k]))
    for k in range(len(d)): a, b = key(g[k]), key(g[k + 1]); G.setdefault(a, []).append((b, float(d[k]) * far, i)); G.setdefault(b, []).append((a, float(d[k]) * far * (1.0 if not one else 50), i)) # never against a one-way street, only in Via al Ponte: its first 180 m lead to the bridge, and the race is on a closed road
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
V = [near(*a) for a in VIA]; L = []
for a, b in zip(V, V[1:]): q = path(a, b); L = L[:-1] + [(q[0][0], L[-1][1] if L else q[1][1])] + q[1:]
P = np.array([LL[k] for k, _ in L]); I = [i for _, i in L]
s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; q = np.arange(0, s[-1], 2.); p = np.c_[np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])]; ids = np.array(I)[np.minimum(np.searchsorted(s, q), len(I) - 1)]
np.savez('raw/patone/route.npz', p=p, s0=q, id=ids); print('length', s[-1].round(), 'x', p[:, 0].min().round(), p[:, 0].max().round(), 'z', p[:, 1].min().round(), p[:, 1].max().round())
for i in dict.fromkeys(ids.tolist()): t = W[i]['tags']; a = q[ids == i]; len(a) and print(int(a[0]), i, t.get('name'), t.get('ref'), t.get('highway'), t.get('oneway'), t.get('lanes'), t.get('width'), t.get('junction'), t.get('bridge'), t.get('tunnel'), t.get('maxspeed'))
for a, v in zip(VIA, V): print('via', a, int(s[[k for k, _ in L].index(v)]))
