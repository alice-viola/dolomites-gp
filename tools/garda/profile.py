"""Heights, crossfall, widths, barriers and street names of the race from the regional border to Torbole. Mouths of the tunnels and small bridges are read from the measured heights. -> data/garda/track.npz, assets/garda/track.bin + track.json"""
import json, sys, os, numpy as np; sys.path[:0] = ['tools', 'tools/garda']; import grid, osm; from scipy import ndimage as nd, sparse as sp; from scipy.sparse.linalg import splu; from scipy.spatial import cKDTree
C = np.load('data/garda/centerline.npz'); p, t, nr, kap, psi, fl, fr, FIN = [C[k] for k in ('p', 't', 'nr', 'kap', 'psi', 'fl', 'fr', 'FIN')]; FIN = int(FIN); n = len(p); Y0 = 65.; START = 145
D = grid.arr('dtm', np.uint16, .5); S_ = grid.arr('dsm', np.uint16, .5); H = lambda q, A=D: grid.sample(A, q[:, 0], q[:, 1], .5) / 100; G = lambda a, s: nd.gaussian_filter1d(a, s, mode='nearest'); h = np.median([H(p + nr * o) for o in (-1.6, -.8, 0, .8, 1.6)], 0)
h[:134] = 78.05; e = np.median([H(p + nr * o, S_) for o in (-1.6, -.8, 0, .8, 1.6)], 0); e[:134] = h[:134]; bad = h < 50; h[bad] = np.interp(np.where(bad)[0], np.where(~bad)[0], h[~bad])
# structures of the map, their ends moved to where the measured surface leaves the level of the road; covered roads count as tunnels, "windows": open to the lake
F, WIN, NAME = [[0, 112, 'tunnel'], [112, 136, 'bridge']], [], []
PT = [q for q in json.load(open('data/garda/parts.json')) if q[1] > 137]; solid = lambda i, lv: h[i] > lv + 1.6
for w, (a, b, k, nm) in enumerate(PT):
    if k == 'bridge':
        if h[a - 4:b + 5].min() < np.interp((a + b) / 2, [a - 6, b + 6], [h[a - 6], h[b + 6]]) - .8: F.append([a, b, k]) # else a culvert: solid ground
        continue
    pb = PT[w - 1] if w else [0, 136, 'bridge', '']; nx = PT[w + 1] if w + 1 < len(PT) else [n, n, 'bridge', '']; lo_, hi_ = pb[1], nx[0]; q = h[max(lo_, a - 60):a + 25]; la = np.median(q[q < 82]) if (q < 82).sum() > 9 else 78.2; q = h[b - 25:min(hi_, b + 60)]; lb = np.median(q[q < 82]) if (q < 82).sum() > 9 else 78.2; i, j = a, b
    if not (pb[2] != 'bridge' and a - lo_ < 3): # a mouth in the open
        while solid(i, la) and i > lo_ + 1: i -= 1
        while not solid(i, la): i += 1
    if not (nx[2] != 'bridge' and hi_ - b < 3):
        while solid(j, lb) and j < hi_ - 1: j += 1
        while not solid(j, lb): j -= 1
    F.append([i - 1, j + 1, 'tunnel']); NAME.append([i - 1, j + 1, nm or (pb[3] if k == 'gallery' else '')]); print(nm or k, 'map', a, b, 'measured', i - 1, j + 1, 'road', round(float(la), 1), round(float(lb), 1))
    if k == 'gallery' or not nm: WIN.append([a, b])
dip = (e - h > 1.2) & (np.abs(e - nd.median_filter(h, 61)) < .6) # the road goes on, the ground below it does not
for a, b, k in F: dip[max(0, a - 8):b + 9] = False
l, m = nd.label(nd.binary_closing(dip, np.ones(5)))
for z in range(1, m + 1):
    i = np.where(l == z)[0]
    if len(i) > 3 and i[0] > 140: F.append([int(i[0]) - 3, int(i[-1]) + 3, 'bridge'])
F.sort(); J_ = [F[0]]
for q in F[1:]: # touching tunnels are one
    if q[2] == J_[-1][2] == 'tunnel' and q[0] - J_[-1][1] < 6: J_[-1][1] = max(q[1], J_[-1][1])
    else: J_.append(q)
F = J_; print('structures', F, 'windows', WIN); hs = h.copy()
for a, b, k in F:
    if a > 0: hs[a:b + 1] = np.interp(np.arange(a, b + 1), [a - 1, b + 1], [np.median(h[a - 6:a - 1]), np.median(h[b + 2:b + 7])])
hs = nd.median_filter(hs, 21, mode='nearest'); y = G(hs, 6.) - Y0
I = sp.identity(n, format='csr'); D1 = sp.diags([-1., 1.], [0, 1], shape=(n - 1, n)); D2 = sp.diags([1., -2., 1.], [0, 1, 2], shape=(n - 2, n)); W = np.ones(n)
for a, b, k in F: W[max(0, a - 4):b + 5] = 6
CR, SG, UP, DN = 1 / 420, 1 / 330, .085, -.085; r1, r2 = 30., 3000.; y0 = y.copy(); K = splu((sp.diags(W) + r1 * D1.T @ D1 + r2 * D2.T @ D2).tocsc()); z1, z2 = D1 @ y, D2 @ y; u1, u2 = 0 * z1, 0 * z2; own1 = own2 = True
for it in range(2500):
    y = K.solve(W * y0 + r1 * D1.T @ (z1 - u1) + r2 * D2.T @ (z2 - u2)); d1, d2 = D1 @ y, D2 @ y; z1 = np.where(own1, np.clip(d1 + u1, DN, UP), d1 + u1); z2 = np.where(own2, np.clip(d2 + u2, -CR, SG), d2 + u2); u1 += d1 - z1; u2 += d2 - z2
y = G(y, 3.); e = np.abs(y - y0); print('moved from the ground by at most', e.max().round(2), 'm at', int(e.argmax()), '| over 0.5 m:', int((e > .5).sum()), 'm')
cf = (H(p + nr * 2.8) - H(p - nr * 2.8)) / 5.6; cf[:140] = 0; cf[~np.isfinite(cf) | (np.abs(cf) > 1)] = 0
for a, b, k in F: cf[max(0, a - 6):b + 7] = 0
cf = np.clip(G(nd.median_filter(np.clip(cf, -.12, .12), 41, mode='nearest'), 14), -.05, .05)
# half widths by street. The real Gardesana is 7 m wide; the race gets 9 m, and the tunnels 8.8 m
R = np.load('raw/garda/route.npz'); so = R['s0'][cKDTree(R['p']).query(p)[1]]; ST = [(0, 'Gardesana Occidentale', 4.5), (6044, 'Via Giacomo Cis', 4.6), (6493, 'Via Monte Oro', 4.6), (6890, 'Via al Bastione', 4.2), (7047, 'Viale Dante', 4.6), (7468, 'Largo Bensheim', 4.6), (7506, 'Viale Carducci', 4.8), (7793, 'Viale Rovereto', 5.), (9498, 'Via Gardesana', 4.8), (10130, 'Via Matteotti', 4.6), (10925, "Lungolago Conca d'Oro", 4.7)]
k = np.searchsorted([q[0] for q in ST], so, 'right') - 1; k[FIN + 5:] = len(ST) - 1; nm = [ST[i][1] for i in k]; tw = np.array([ST[i][2] for i in k]); fl, fr = fl.copy(), fr.copy()
for a, b, q in F:
    if q == 'tunnel': tw[max(0, a - 8):b + 9] = 4.4; fl[a + 1:b] = 14; fr[a + 1:b] = 14 # houses above a tunnel
for a, b, q in NAME:
    if q and b - a > 70: nm[a:b + 1] = [q] * (b + 1 - a)
tw = G(nd.median_filter(tw, 31, mode='nearest'), 8); MINW, GAP = 3.25, .3; mf = lambda a, w: nd.minimum_filter1d(a, w, mode='nearest')
ll, lr = np.maximum(mf(fl, 9) - GAP, MINW), np.maximum(mf(fr, 9) - GAP, MINW); wl, wr = np.minimum(tw, ll), np.minimum(tw, lr); a, b = np.minimum(np.minimum(wl + np.maximum(tw - wr, 0), tw + 1.), ll), np.minimum(np.minimum(wr + np.maximum(tw - wl, 0), tw + 1.), lr); fit = lambda w, l: np.minimum(G(mf(w, 11), 5), l); wl, wr = fit(a, ll), fit(b, lr)
q = G(kap, 6); slow = np.clip((np.abs(q) - 1 / 70) / (1 / 22 - 1 / 70), 0, 1); mx = lambda a: G(nd.maximum_filter1d(a, 45, mode='nearest'), 8); ol, or_ = mx(np.where(q > 0, slow, 0)), mx(np.where(q < 0, slow, 0)); wide = np.ones(n)
for a, b, k in F: wide[max(0, a - 6):b + 7] = .1
wide = G(mf(wide, 9), 4)
def bar(w, free, out): room = np.maximum(np.minimum(mf(free, 9), 14) - GAP - w, 0); return np.maximum(G(mf(np.minimum((1. + 4.5 * out) * wide + .12, room), 9), 4), .1)
bl, br = wl + bar(wl, fl, ol), wr + bar(wr, fr, or_); surf = np.zeros(n, np.uint8)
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
# where a tunnel runs so close to the lake that the ground beside it is lower than the road, it is open on that side: pillars and the view
g_ = np.max([H(p + nr * (br + o)[:, None]) for o in (1.5, 3., 5.)], 0) - Y0 - y; op = np.zeros(n, bool)
for a, b, k in F:
    if k == 'tunnel' and a > 140: op[a + 6:b - 5] = g_[a + 6:b - 5] < .6
for a, b in WIN: op[a + 5:b - 4] = True
op = nd.binary_opening(nd.binary_closing(op, np.ones(9)), np.ones(9)); l, m = nd.label(op); WIN = [[int(q[0].start), int(q[0].stop) - 1] for q in nd.find_objects(l)]; print('open to the lake', WIN, sum(b - a for a, b in WIN), 'm')
sl = np.gradient(y); vc = np.gradient(sl); print('height', (y.min() + Y0).round(1), (y.max() + Y0).round(1), 'slope', sl.max().round(3), sl.min().round(3), 'own crest/sag radius', (-1 / vc[5:-10].min()).round(), (1 / vc[5:-10].max()).round(), '| width min/median', (wl + wr).min().round(2), np.median(wl + wr).round(2)); print('finish at', FIN, 'n', n, 'race', FIN - START)
np.savez('data/garda/track.npz', p=p, t=t, nr=nr, kap=kap, y=y, cf=cf, wl=wl, wr=wr, bl=bl, br=br, surf=surf, fl=fl, fr=fr, FIN=FIN, LEN=float(n - 1))
os.makedirs('assets/garda', exist_ok=True); lo = p - p.astype(np.float32); np.c_[p[:, 0], y, p[:, 1], psi, kap, cf, wl, wr, bl, br, lo].astype('<f4').tofile('assets/garda/track.bin')
json.dump(dict(n=n, length=n - 1, open=True, start=START, finish=FIN, windows=WIN, fields=['x', 'y', 'z', 'yaw', 'curv', 'cross', 'wl', 'wr', 'bl', 'br', 'xl', 'zl'], y0=Y0, origin_utm32=[664500, 5102500], sections=sec, structures=st, sett=[]), open('assets/garda/track.json', 'w'), ensure_ascii=False)
for q in sec: print(q, end=' ')
print('\n', st)
