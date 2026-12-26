"""Heights, crossfall, widths, barriers and street names of the race Rovereto -> Trento. The last part is the lap's own road, copied. -> data/rovereto/track.npz, assets/rovereto/track.bin + track.json"""
import json, sys, os, numpy as np; sys.path[:0] = ['tools', 'tools/stage']; import grid, osm; from scipy import ndimage as nd, sparse as sp; from scipy.sparse.linalg import splu; from scipy.spatial import cKDTree
C = np.load('data/rovereto/centerline.npz'); p, t, nr, kap, psi, fl, fr, I0, S0 = [C[k] for k in ('p', 't', 'nr', 'kap', 'psi', 'fl', 'fr', 'I0', 'S0')]; I0, S0 = int(I0), int(S0); n = len(p); Y0 = 190.; L = np.load('data/track.npz'); LJ = json.load(open('assets/track.json')); NL = LJ['n']; lap = (S0 + np.arange(n - I0)) % NL
D = grid.arr('dtm', np.uint16, .5); H = lambda q: grid.sample(D, q[:, 0], q[:, 1], .5) / 100; G = lambda a, s: nd.gaussian_filter1d(a, s, mode='nearest'); h = np.median([H(p + nr * o) for o in (-1.6, -.8, 0, .8, 1.6)], 0)
T = cKDTree(p); at = lambda x, z: int(T.query([x, z])[1])
# where the ground model is not the road: (points before and after in local metres, kind)
FIX = [((-4983, 15587), (-4948, 15585), 'bridge'), ((-2208, 13901), (-2190, 13854), 'bridge'), ((-1284, 11949), (-1269, 11922), 'bridge'), ((-1088, 11641), (-1079, 11625), 'bridge'), ((-1006, 11125), (-1000, 11006), 'tunnel'), ((-639, 8320), (-665, 8219), 'bridge'), ((-126, 6329), (-125, 6311), 'bridge'), ((-621, 1442), (-643, 1415), 'bridge')]
F = []
for a, b, k in FIX:
    i, j = at(*a), at(*b); d = np.abs(np.diff(h)); w = slice(i - 25, j + 25); q = np.where(d[w] > .22)[0]; F.append([(i - 25 + int(q[0]) - 3) if len(q) else i, (i - 25 + int(q[-1]) + 4) if len(q) else j, k])
print('structures', F, [round(float(h[a:b].min() - h[a - 5]), 1) for a, b, k in F]); hs = h.copy()
for a, b, k in F: hs[a:b + 1] = np.interp(np.arange(a, b + 1), [a - 1, b + 1], [np.median(h[a - 6:a - 1]), np.median(h[b + 2:b + 7])])
hs[:I0] = nd.median_filter(hs, 21, mode='nearest')[:I0]; y = G(hs, 6.) - Y0; y[I0:] = L['y'][lap]
I = sp.identity(n, format='csr'); D1 = sp.diags([-1., 1.], [0, 1], shape=(n - 1, n)); D2 = sp.diags([1., -2., 1.], [0, 1, 2], shape=(n - 2, n)); W = np.ones(n); W[I0 - 3:] = 4000
for a, b, k in F: W[a - 4:b + 5] = 6
CR, SG, UP, DN = 1 / 420, 1 / 330, .085, -.085; r1, r2 = 30., 3000.; y0 = y.copy(); K = splu((sp.diags(W) + r1 * D1.T @ D1 + r2 * D2.T @ D2).tocsc()); z1, z2 = D1 @ y, D2 @ y; u1, u2 = 0 * z1, 0 * z2; own1 = np.arange(n - 1) < I0; own2 = np.arange(n - 2) < I0 - 2
for it in range(2500):
    y = K.solve(W * y0 + r1 * D1.T @ (z1 - u1) + r2 * D2.T @ (z2 - u2)); d1, d2 = D1 @ y, D2 @ y; z1 = np.where(own1, np.clip(d1 + u1, DN, UP), d1 + u1); z2 = np.where(own2, np.clip(d2 + u2, -CR, SG), d2 + u2); u1 += d1 - z1; u2 += d2 - z2
y = G(y, 3.); f = np.clip((np.arange(n) - (I0 - 8)) / 16, 0, 1); y = y * (1 - f) + np.r_[y[:I0], L['y'][lap]] * f; e = np.abs(y - y0)[:I0]; print('moved from the ground by at most', e.max().round(2), 'm at', int(e.argmax()), '| over 0.5 m:', int((e > .5).sum()), 'm')
cf = (H(p + nr * 2.8) - H(p - nr * 2.8)) / 5.6
for a, b, k in F: cf[a - 6:b + 7] = 0
cf = np.clip(G(nd.median_filter(np.clip(cf, -.12, .12), 41, mode='nearest'), 14), -.05, .05); cf = cf * (1 - f) + np.r_[cf[:I0], L['cf'][lap]] * f
# half widths by street (the real road is 9 to 10 m wide on the SS12 and on the Tangenziale)
R = np.load('raw/rovereto/route.npz'); els = {e['id']: e.get('tags', {}) for e in json.load(open('raw/rovereto/roads.json'))['elements']}; k = cKDTree(R['p']).query(p)[1]; tg = [els.get(int(w), {}) for w in R['w'][np.minimum(k, len(R['w']) - 1)]]
def name(q):
    a = q.get('name', ''); r = q.get('ref', '')
    if q.get('highway', '').startswith('trunk') and not a: return ''
    return 'SS12 del Brennero' if a.startswith('Strada Statale 12') or (not a and r == 'SS12') else a
nm = [name(q) for q in tg]; W0 = {'Corso Angelo Bettini': 5., 'Viale Trento': 5., 'Via Europa': 4.7, 'Via Santa Maria': 3.6, 'Via 3 Novembre': 3.6, 'Via Trento': 3.6, 'Via Roma': 3.8, 'Via Guglielmo Marconi': 4.2, 'Via Arminio Valentini': 3.6, 'Via San Lorenzo': 4.1, 'Via Hubert Jedin': 4.6, 'Via Roberto da Sanseverino': 5.2}
tw = np.array([W0.get(a, 5.6 if q.get('highway', '').startswith('trunk') and 'link' not in q['highway'] else 4.5 if 'link' in q.get('highway', '') else 5.1) - (.5 if q.get('junction') else 0) for a, q in zip(nm, tg)]); tw = G(nd.median_filter(tw, 31, mode='nearest'), 8); MINW, GAP = 3.25, .3; mf = lambda a, w: nd.minimum_filter1d(a, w, mode='nearest')
ll, lr = np.maximum(mf(fl, 9) - GAP, MINW), np.maximum(mf(fr, 9) - GAP, MINW); wl, wr = np.minimum(tw, ll), np.minimum(tw, lr); a, b = np.minimum(np.minimum(wl + np.maximum(tw - wr, 0), tw + 1.), ll), np.minimum(np.minimum(wr + np.maximum(tw - wl, 0), tw + 1.), lr); fit = lambda w, l: np.minimum(G(mf(w, 11), 5), l); wl, wr = fit(a, ll), fit(b, lr)
q = G(kap, 6); slow = np.clip((np.abs(q) - 1 / 70) / (1 / 22 - 1 / 70), 0, 1); mx = lambda a: G(nd.maximum_filter1d(a, 45, mode='nearest'), 8); ol, or_ = mx(np.where(q > 0, slow, 0)), mx(np.where(q < 0, slow, 0)); wide = np.ones(n)
for a, b, k in F: wide[max(0, a - 6):b + 7] = .1
wide = G(mf(wide, 9), 4)
def bar(w, free, out): room = np.maximum(np.minimum(mf(free, 9), 14) - GAP - w, 0); return np.maximum(G(mf(np.minimum((1. + 4.5 * out) * wide + .12, room), 9), 4), .1)
bl, br = wl + bar(wl, fl, ol), wr + bar(wr, fr, or_); surf = np.zeros(n, np.uint8); f2 = np.clip((np.arange(n) - (I0 - 40)) / 40, 0, 1); mix = lambda a, k: a * (1 - f2) + np.r_[np.full(I0, L[k][S0]), L[k][lap]] * f2; wl, wr, bl, br = mix(wl, 'wl'), mix(wr, 'wr'), mix(bl, 'bl'), mix(br, 'br'); surf[I0:] = L['surf'][lap]
# street names, structures and paving of the lap's part with new metres
sec = []; nm = [a or None for a in nm]; last = None
for i in range(I0): last = nm[i] = nm[i] or ('Bypass di Ravina' if False else last)
nm = nm[:I0]; g = [0] + [i for i in range(1, I0) if nm[i] != nm[i - 1]] + [I0]; sec = [[a, b - 1, nm[a]] for a, b in zip(g, g[1:])]
while True: # pieces shorter than 60 m belong to the longer neighbour
    s = [i for i, q in enumerate(sec) if q[1] - q[0] < 60 and len(sec) > 1]
    if not s: break
    i = min(s, key=lambda i: sec[i][1] - sec[i][0]); j = i - 1 if i and (i == len(sec) - 1 or sec[i - 1][1] - sec[i - 1][0] >= sec[i + 1][1] - sec[i + 1][0]) else i + 1; sec[j] = [min(sec[i][0], sec[j][0]), max(sec[i][1], sec[j][1]), sec[j][2]]; sec.pop(i)
    sec = [q for k, q in enumerate(sec) if not k or q[2] != sec[k - 1][2]] if False else sec
m = []
for q in sec: m[-1].__setitem__(1, q[1]) if m and m[-1][2] == q[2] else m.append(q)
sec = m
for a, b, c in LJ['sections'] + [[a + NL, b + NL, c] for a, b, c in LJ['sections']]:
    a, b = a - S0 + I0, b - S0 + I0
    if b > I0 and a < n: a, b = max(a, I0), min(b, n - 1); sec[-1].__setitem__(1, b) if sec[-1][2] == c else sec.append([a, b, c])
st = [[a, b, k] for a, b, k in F] + [[max(a - S0 + I0, I0), min(b - S0 + I0, n - 1), k] for a, b, k in LJ['structures'] + [[a + NL, b + NL, k] for a, b, k in LJ['structures']] if b - S0 + I0 > I0 and a - S0 + I0 < n]
sl = np.gradient(y); vc = np.gradient(sl); print('height', (y.min() + Y0).round(1), (y.max() + Y0).round(1), 'slope', sl.max().round(3), sl.min().round(3), 'own crest/sag radius', (-1 / vc[5:I0 - 10].min()).round(), (1 / vc[5:I0 - 10].max()).round(), '| width min/median', (wl + wr).min().round(2), np.median(wl + wr).round(2)); jo = slice(I0 - 6, I0 + 7); print('join: y', y[jo].round(3), 'kap', kap[jo].round(4), 'yaw step', np.abs(np.diff(psi[jo])).max().round(4)); FIN = NL + LJ.get('start', 70) - S0 + I0; print('finish at', FIN, 'n', n)
np.savez('data/rovereto/track.npz', p=p, t=t, nr=nr, kap=kap, y=y, cf=cf, wl=wl, wr=wr, bl=bl, br=br, surf=surf, fl=fl, fr=fr, I0=I0, S0=S0, LEN=float(n - 1))
os.makedirs('assets/rovereto', exist_ok=True); lo = p - p.astype(np.float32); np.c_[p[:, 0], y, p[:, 1], psi, kap, cf, wl, wr, bl, br, lo].astype('<f4').tofile('assets/rovereto/track.bin'); j = np.where(surf == 1)[0]
json.dump(dict(n=n, length=n - 1, open=True, start=150, finish=FIN, join=[I0, S0], fields=LJ['fields'] + ['xl', 'zl'], y0=Y0, origin_utm32=[664500, 5102500], sections=sec, structures=st, sett=[[int(g[0]), int(g[-1])] for g in np.split(j, np.where(np.diff(j) > 1)[0] + 1)]), open('assets/rovereto/track.json', 'w'), ensure_ascii=False)
for q in sec: print(q, end=' ')
print('\n', st)
