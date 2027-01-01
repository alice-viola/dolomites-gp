"""The real road from Villa Lagarina to the Lago di Cei as one line: Via Giardini between the two football grounds (the start), then SP20 by Molini, Pedersano and Castellano to the shore of the lake, and on towards Bellaria for braking -> raw/cei/route.npz: p every 2 m, id of the street for each point; prints where each street begins"""
import sys, json, heapq, numpy as np; sys.path[:0] = ['tools']; from geo import ll2xz
W = {e['id']: e for e in json.load(open('raw/cei/roads.json'))['elements'] if e['type'] == 'way'}; key = lambda q: (round(q['lat'], 7), round(q['lon'], 7)); G = {}; LL = {}
VIA = [(45.92225, 11.03388), (45.91972, 11.03161), (45.91938, 11.03094), (45.91581, 11.02433), (45.91438, 11.02144), (45.91566, 11.01648), (45.92292, 11.02039), (45.92341, 11.00779), (45.93161, 11.00717), (45.95600, 11.03050)]
for i, e in W.items():
    T = e['tags']; kind = T.get('highway')
    if kind not in ('primary', 'secondary', 'tertiary', 'tertiary_link', 'unclassified', 'residential'): continue
    far = 1. if T.get('ref') == 'SP20' or i == 32858015 else 4. # Via Giardini joins the main road on the far side of the stream; the main road first, not the short cuts beside it
    g = e['geometry']; x, z = ll2xz(np.array([q['lat'] for q in g]), np.array([q['lon'] for q in g])); d = np.hypot(np.diff(x), np.diff(z)); one = (T.get('oneway') == 'yes' or T.get('junction') == 'roundabout')
    for k in range(len(g)): LL[key(g[k])] = (float(x[k]), float(z[k]))
    for k in range(len(d)): a, b = key(g[k]), key(g[k + 1]); G.setdefault(a, []).append((b, float(d[k]) * far, i)); G.setdefault(b, []).append((a, float(d[k]) * far * (1.0 if not one else 50), i)) # never against a one-way street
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
np.savez('raw/cei/route.npz', p=p, s0=q, id=ids); print('length', s[-1].round(), 'x', p[:, 0].min().round(), p[:, 0].max().round(), 'z', p[:, 1].min().round(), p[:, 1].max().round())
for i in dict.fromkeys(ids.tolist()): t = W[i]['tags']; a = q[ids == i]; len(a) and print(int(a[0]), i, t.get('name'), t.get('ref'), t.get('highway'), t.get('oneway'), t.get('lanes'), t.get('width'), t.get('junction'), t.get('bridge'), t.get('tunnel'), t.get('maxspeed'))
for a, v in zip(VIA, V): print('via', a, int(s[[k for k, _ in L].index(v)]))
