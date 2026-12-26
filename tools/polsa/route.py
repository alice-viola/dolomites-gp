"""The real roads from Chizzola to Polsa as one line: Via Zenatti (behind the start), Via Madrera, Strada Castel Saiori, SP22dir past Saccone, SP218 from Prada, Via Monte Vignola, and the service road behind Polsa for braking -> raw/polsa/route.npz: p every 2 m, id of the street for each point; prints where each street begins"""
import sys, json, numpy as np; sys.path[:0] = ['tools']; from geo import ll2xz
W = {e['id']: e for e in json.load(open('raw/polsa/roads.json'))['elements'] if e['type'] == 'way'}
IDS = [27773892, 27773890, 1250922769, 225780555, 1385645437, 1316663196, 1250922768, 27791334, 1250922767, 27803228, 1408211378, 1110756807, 225780528, 225780524, 1383789472, 93086249, 1110756798, 1110756797, 1305077166, 67354078, 1383799386, 1071072991, 27792173]
key = lambda q: (round(q['lat'], 7), round(q['lon'], 7)); G = [W[i]['geometry'] for i in IDS]; L = []
for k, g in enumerate(G): # turn every street so that it begins where the one before ends
    if k == 0: g = g if key(g[-1]) in (key(G[1][0]), key(G[1][-1])) else g[::-1]
    elif key(g[0]) != key(L[-1][-1]): g = g[::-1]
    assert k == 0 or key(g[0]) == key(L[-1][-1]), (IDS[k - 1], IDS[k]); L.append(g)
P, I = [], []
for i, g in zip(IDS, L): x, z = ll2xz(np.array([q['lat'] for q in g]), np.array([q['lon'] for q in g])); q = np.c_[x, z]; q = q if not P else q[1:]; P += list(q); I += [i] * len(q)
P = np.array(P); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; q = np.arange(0, s[-1], 2.); p = np.c_[np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])]; ids = np.array(I)[np.minimum(np.searchsorted(s, q), len(I) - 1)]
np.savez('raw/polsa/route.npz', p=p, s0=q, id=ids); print('length', s[-1].round(), 'x', p[:, 0].min().round(), p[:, 0].max().round(), 'z', p[:, 1].min().round(), p[:, 1].max().round())
for i in IDS: t = W[i]['tags']; a = q[ids == i]; print(int(a[0]) if len(a) else '-', i, t.get('name'), t.get('ref'), t.get('highway'), t.get('lanes'), t.get('width'), t.get('surface'))
