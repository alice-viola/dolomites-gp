"""Heights, crossfall, widths, barriers and street names of the climb from Villa Lagarina to the Lago di Cei. -> data/cei/track.npz, assets/cei/track.bin + track.json"""
import json, sys, os, numpy as np; sys.path[:0] = ['tools', 'tools/cei']; import grid, osm; from scipy import ndimage as nd, sparse as sp; from scipy.sparse.linalg import splu; from scipy.spatial import cKDTree
C = np.load('data/cei/centerline.npz'); p, t, nr, kap, psi, fl, fr = [C[k] for k in ('p', 't', 'nr', 'kap', 'psi', 'fl', 'fr')]; START, FIN = int(C['START']), int(C['FIN']); n = len(p); Y0 = grid.Y0; KT = cKDTree(p); near = lambda x, z: int(KT.query([x, z])[1])
D = grid.arr('dtm', np.uint32, .5); S_ = grid.arr('dsm', np.uint32, .5); H = lambda q, A=D: grid.sample(A, q[:, 0], q[:, 1], .5) / 100; G = lambda a, s: nd.gaussian_filter1d(a, s, mode='nearest'); h = np.median([H(p + nr * o) for o in (-1.6, -.8, 0, .8, 1.6)], 0)
# two short bridges over streams. The ground model shows what lies below them, the surface model the deck
B = np.median([H(p + nr * o, S_) for o in (-1.6, -.8, 0, .8, 1.6)], 0); R = np.load('raw/cei/route.npz'); F = []; hs = h.copy()
at = lambda m: int(KT.query(R['p'][m // 2])[1])
for a, b in ((1086, 1098), (2054, 2086), (2314, 2340)):
    k = np.arange(at(a) - 12, at(b) + 13); k = k[(B - h)[k] > 1.2]; a, b = int(k[0]), int(k[-1]); hs[a:b + 1] = B[a:b + 1]; F.append([max(0, a - 2), b + 2, 'bridge']); print('bridge', F[-1][:2], 'deck', hs[a:b + 1].min().round(1), hs[a:b + 1].max().round(1), 'deep', (B - h)[a:b + 1].max().round(1))
# a short tunnel through a spur of rock: the ground model shows the rock above the road
for a, b in ((5580, 5612),):
    k = np.arange(at(a) - 12, at(b) + 13); l = np.interp(k, k[[0, -1]], h[k[[0, -1]]]); m = k[h[k] - l > .9]; a, b = int(m[0]) - 1, int(m[-1]) + 1; hs[a - 2:b + 3] = np.interp(np.arange(a - 2, b + 3), [a - 3, b + 3], h[[a - 3, b + 3]]); F.append([a, b, 'tunnel']); print('tunnel', a, b, 'road', h[a - 3].round(1), h[b + 3].round(1), 'rock above it up to', (h[a:b] - hs[a:b]).max().round(1))
hs = nd.median_filter(hs, 21, mode='nearest'); y = G(hs, 6.) - Y0
I = sp.identity(n, format='csr'); D1 = sp.diags([-1., 1.], [0, 1], shape=(n - 1, n)); D2 = sp.diags([1., -2., 1.], [0, 1, 2], shape=(n - 2, n)); W = np.ones(n)
for a, b, k in F: W[max(0, a - 4):b + 5] = 6
CR, SG, UP, DN = 1 / 260, 1 / 200, .165, -.12; r1, r2 = 30., 3000.; y0 = y.copy(); K = splu((sp.diags(W) + r1 * D1.T @ D1 + r2 * D2.T @ D2).tocsc()); z1, z2 = D1 @ y, D2 @ y; u1, u2 = 0 * z1, 0 * z2; own1 = own2 = True
for it in range(2500):
    y = K.solve(W * y0 + r1 * D1.T @ (z1 - u1) + r2 * D2.T @ (z2 - u2)); d1, d2 = D1 @ y, D2 @ y; z1 = np.where(own1, np.clip(d1 + u1, DN, UP), d1 + u1); z2 = np.where(own2, np.clip(d2 + u2, -CR, SG), d2 + u2); u1 += d1 - z1; u2 += d2 - z2
y = G(y, 3.); e = np.abs(y - y0); print('moved from the ground by at most', e.max().round(2), 'm at', int(e.argmax()), '| over 0.5 m:', int((e > .5).sum()), 'm')
o = np.arange(-4, 5) * .5; hc = np.array([H(p + nr * q) for q in o]); cf = np.median([(hc[j] - hc[i]) / (o[j] - o[i]) for i in range(9) for j in range(i + 2, 9)], 0) # the road is 5.5 m wide: 2.8 m from its middle is already the bank. Middle one of all slopes between two points on the asphalt
cf[~np.isfinite(cf) | (np.abs(cf) > 1)] = 0
for a, b, k in F: cf[max(0, a - 6):b + 7] = 0
cf = np.clip(G(nd.median_filter(np.clip(cf, -.12, .12), 41, mode='nearest'), 14), -.05, .05)
# half widths by street, about 1 m to 1.5 m more than the real roads have (5.5 m to 7 m)
so = R['s0'][cKDTree(R['p']).query(p)[1]]; ST = [(0, 'Via Giardini', 3.7), (400, 'Via Europa Unita', 4.3), (1084, 'Via Molini', 4.1), (1380, 'Strada Provinciale 20', 4.1), (2578, 'Via Bellavista', 4.1), (3386, 'Strada Provinciale 20', 4.1)]
k = np.searchsorted([q[0] for q in ST], so, 'right') - 1; nm = [ST[i][1] for i in k]; tw = np.array([ST[i][2] for i in k])
for i, L in enumerate(KT.query_ball_point(p, 13.)): # two legs of a hairpin beside each other: a narrower road leaves room for both barriers
    L = [j for j in L if abs(j - i) > 45]
    if L: tw[i] = min(tw[i], max(3.25, np.hypot(*(p[L] - p[i]).T).min() / 2 - 2.1))
fl, fr = fl.copy(), fr.copy()
for a, b, q in F:
    if q == 'tunnel': fl[a + 1:b] = fr[a + 1:b] = 14 # what the heights show there is the rock above
tw = G(nd.median_filter(tw, 31, mode='nearest'), 8); MINW, GAP = 3.25, .3; mf = lambda a, w: nd.minimum_filter1d(a, w, mode='nearest')
ll, lr = np.maximum(mf(fl, 9) - GAP, MINW), np.maximum(mf(fr, 9) - GAP, MINW); wl, wr = np.minimum(tw, ll), np.minimum(tw, lr); a, b = np.minimum(np.minimum(wl + np.maximum(tw - wr, 0), tw + 1.), ll), np.minimum(np.minimum(wr + np.maximum(tw - wl, 0), tw + 1.), lr); fit = lambda w, l: np.minimum(G(mf(w, 11), 5), l); wl, wr = fit(a, ll), fit(b, lr)
q = G(kap, 6); slow = np.clip((np.abs(q) - 1 / 70) / (1 / 22 - 1 / 70), 0, 1); mx = lambda a: G(nd.maximum_filter1d(a, 45, mode='nearest'), 8); ol, or_ = mx(np.where(q > 0, slow, 0)), mx(np.where(q < 0, slow, 0)); wide = np.ones(n)
for a, b, k in F: wide[max(0, a - 6):b + 7] = .1
wide = G(mf(wide, 9), 4)
def bar(w, free, out): room = np.maximum(np.minimum(mf(free, 9), 14) - GAP - w, 0); return np.maximum(G(mf(np.minimum((1. + 4.5 * out) * wide + .12, room), 9), 4), .1)
bl, br = wl + bar(wl, fl, ol), wr + bar(wr, fr, or_);
r_ = 1 / np.maximum(nd.maximum_filter1d(np.abs(G(kap, 2)), 7), 1e-4); lim = np.maximum(.62 * r_, 4.2); il, ir = G(kap, 4) < 0, G(kap, 4) > 0; bl, br = np.where(il, np.minimum(bl, lim), bl), np.where(ir, np.minimum(br, lim), br); bl, br = G(mf(bl, 5), 2), G(mf(br, 5), 2); wl, wr = np.minimum(wl, bl - .1), np.minimum(wr, br - .1) # inside of a hairpin the barrier stays far from the middle of the turn
surf = np.zeros(n, np.uint8)
# street names, structures and paving of the lap's part with new metres
g = [0] + [i for i in range(1, n) if nm[i] != nm[i - 1]] + [n]; sec = [[a, b - 1, nm[a]] for a, b in zip(g, g[1:])]
while True: # pieces shorter than 60 m belong to the longer neighbour
    s = [i for i, q in enumerate(sec) if q[1] - q[0] < 60 and len(sec) > 1]
    if not s: break
    i = min(s, key=lambda i: sec[i][1] - sec[i][0]); j = i - 1 if i and (i == len(sec) - 1 or sec[i - 1][1] - sec[i - 1][0] >= sec[i + 1][1] - sec[i + 1][0]) else i + 1; sec[j] = [min(sec[i][0], sec[j][0]), max(sec[i][1], sec[j][1]), sec[j][2]]; sec.pop(i)
    sec = [q for k, q in enumerate(sec) if not k or q[2] != sec[k - 1][2]] if False else sec
m = []
for q in sec: m[-1].__setitem__(1, q[1]) if m and m[-1][2] == q[2] else m.append(q)
sec = m
st = [[a, b, k] for a, b, k in F]
# two pieces of road that pass each other in a hairpin must leave room for both barriers
def gaps(bl, br, near_=3.2):
    KB = cKDTree(np.r_[p - nr * bl[:, None], p + nr * br[:, None]]); out = []
    for sd, w in ((0, bl), (1, br)):
        q = p + nr * (w * (2 * sd - 1))[:, None]
        for i, L in enumerate(KB.query_ball_point(q, near_)):
            L = [k for k in L if abs(k % n - i) > 45]
            if L: out.append((i, sd, float(np.hypot(*(KB.data[L] - q[i]).T).min())))
    return out
for it in range(6):
    A = gaps(bl, br); nb = [bl.copy(), br.copy()]
    for i, sd, g in A: nb[sd][i] -= (3.2 - g) * .5
    bl, br = [np.maximum(np.minimum(a, G(mf(b, 9), 3)), w + .25) for a, b, w in zip((bl, br), nb, (wl, wr))]
A = gaps(bl, br); print('two pieces of road beside each other, barriers closer than 3 m:', len(A), 'least', min(g for *_, g in A) if A else '-', 'height between them', sorted({(i // 20 * 20) for i, *_ in A}))
sl = np.gradient(y); vc = np.gradient(sl); print('height', (y.min() + Y0).round(1), (y.max() + Y0).round(1), 'slope', sl.max().round(3), sl.min().round(3), 'own crest/sag radius', (-1 / vc[5:-10].min()).round(), (1 / vc[5:-10].max()).round(), '| width min/median', (wl + wr).min().round(2), np.median(wl + wr).round(2)); print('finish at', FIN, 'n', n, 'race', FIN - START)
np.savez('data/cei/track.npz', p=p, t=t, nr=nr, kap=kap, y=y, cf=cf, wl=wl, wr=wr, bl=bl, br=br, surf=surf, fl=fl, fr=fr, FIN=FIN, LEN=float(n - 1))
os.makedirs('assets/cei', exist_ok=True); lo = p - p.astype(np.float32); np.c_[p[:, 0], y, p[:, 1], psi, kap, cf, wl, wr, bl, br, lo].astype('<f4').tofile('assets/cei/track.bin')
json.dump(dict(n=n, length=n - 1, open=True, start=START, finish=FIN, fields=['x', 'y', 'z', 'yaw', 'curv', 'cross', 'wl', 'wr', 'bl', 'br', 'xl', 'zl'], y0=Y0, origin_utm32=[664500, 5102500], sections=sec, structures=st, sett=[], windows=[]), open('assets/cei/track.json', 'w'), ensure_ascii=False)
for q in sec: print(q, end=' ')
print('\n', st)
