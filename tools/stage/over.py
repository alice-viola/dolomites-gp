"""Roads that cross above the race: decks from the measured surface, abutments and pillars -> assets/rovereto/over.json. Takes lamps out of the decks. Run after marks and street."""
import sys, json, numpy as np
sys.path[:0] = ['tools', 'tools/stage']
import osm, grid
from scipy.spatial import cKDTree
D = grid.D; T = np.load(D + 'track.npz'); p, nr, y, bl, br = [T[k] for k in ('p', 'nr', 'y', 'bl', 'br')]; K = cKDTree(p); n = len(p)
ds = grid.arr('dsm', np.uint16, .5); gs = grid.arr('gs', np.float32, 1, True); cls = grid.arr('cls', np.uint8, 1)
M = json.load(open('assets/rovereto/track.json')); own = np.zeros(n, bool)
for a, b, k in M['structures']: own[a:b + 1] = True
def surf(q): return np.asarray(ds[((q[:, 1] - grid.Z0) * 2).astype(int), ((q[:, 0] - grid.X0) * 2).astype(int)]) / 100. - 190
def ground(q): return np.asarray(grid.sample(gs, q[:, 0], q[:, 1], 1, True))
W = [e for e in json.load(open('raw/rovereto/roads.json'))['elements'] if e['type'] == 'way' and e.get('tags', {}).get('bridge') == 'yes' and (e['tags'].get('highway') or e['tags'].get('railway'))]; out = []
for e in W:
    t = e['tags']; q = osm.geom(e['geometry']); L = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; u = np.linspace(0, L[-1], max(3, int(round(L[-1] / 3)) + 1)); r = np.c_[np.interp(u, L, q[:, 0]), np.interp(u, L, q[:, 1])]; d, s = K.query(r)
    if d.min() > 2.2 or own[s[d.argmin()]]: continue # it has to cross the race
    c = np.gradient(r, axis=0); c /= np.hypot(*c.T)[:, None]; R = np.c_[-c[:, 1], c[:, 0]]; O = np.arange(-9, 9.1, .5); H = np.array([surf(r + R * o) for o in O]).T; h = np.median(H[:, 15:22], 1); free = h - ground(r) > 2.5
    if free.sum() < 2 or abs(c[d.argmin()] @ (p[(s[d.argmin()] + 3) % n] - p[s[d.argmin()] - 3])) / 6 > .9: continue
    # straight or gently curved height, bad cells (trees, vans) out
    U = u / max(u[-1], 1); w = np.ones(len(u))
    for _ in range(4): f = np.polynomial.Polynomial.fit(U, h, 3 if len(u) > 20 else 1, w=w); w = (abs(h - f(U)) < .35).astype(float) + 1e-3
    hh = f(U); def_ = 5. if t.get('lanes', '2') != '1' else 3.6; foot = t.get('highway') in ('footway', 'cycleway', 'path'); side = []
    for sg in (-1, 1):
        v = []
        for k in np.flatnonzero(free):
            o = O[O * sg >= 0] * sg; m = H[k][O * sg >= 0][np.argsort(o)]; o = np.sort(o); lo = np.flatnonzero(m < hh[k] - 1.2); v.append(o[lo[0]] if len(lo) else 99)
        v = np.median(v); side.append(float(np.clip(v, 1.2 if foot else 3, 6.5)) if v < 9 else def_)
    # on into the banks until the drawn ground is as high as the deck
    P = np.c_[r, hh]
    for end in (0, 1):
        a = P[0] if end == 0 else P[-1]; b = P[1] if end == 0 else P[-2]; g = (a - b); g /= np.hypot(*g[:2]); add = []
        for k in range(1, 6):
            z = a + g * k * 2; z[2] = a[2]
            add.append(z)
            if ground(z[None, :2])[0] > z[2] - .15: break
        P = np.r_[np.array(add[::-1]), P] if end == 0 else np.r_[P, np.array(add)]
    c = np.gradient(P[:, :2], axis=0); c /= np.hypot(*c.T)[:, None]; R = np.c_[-c[:, 1], c[:, 0]]; th = .55 if foot else round(float(np.clip(min(P[:, 2] - y[K.query(P[:, :2])[1]] + 99 * (K.query(P[:, :2])[0] > 8)) - 4.5, .6, 1.15)), 2); under = P[:, 2] - th; g = ground(P[:, :2]); gl, gr = ground(P[:, :2] - R * side[0]), ground(P[:, :2] + R * side[1]); lowest = np.minimum(g, np.minimum(gl, gr)); op = lowest < under - 1.0; ab = []
    k = np.flatnonzero(op)
    # both end walls, and the side walls behind them, stay behind the barriers: further out if needed, on a longer deck if needed
    def gap(i, j=None): # smallest distance to a barrier for the wall across the deck at point i, or for the side walls from i to the end
        e_ = [P[a, :2] + R[a] * o + c[a] * v for a in ([i] if j is None else range(min(i, j), max(i, j) + 1)) for o in (np.arange(-side[0], side[1] + .01, .5) if j is None else (-side[0], side[1])) for v in ((-.6, 0, .6) if j is None else (0,))]; dd, ss = K.query(np.array(e_)); sg = ((np.array(e_) - p[ss]) * nr[ss]).sum(1); return float((abs(sg) - np.where(sg > 0, br[ss], bl[ss]))[dd < 40].min()) if (dd < 40).any() else 99.
    a0, a1 = int(k[0]), int(k[-1]); more = [0, 0]
    for _ in range(30):
        if min(gap(a0), gap(a0, 0)) > .9: break
        if a0 > 0: a0 -= 1
        else: v = P[0] - (P[1] - P[0]) * [1, 1, 0]; P = np.r_[v[None], P]; c = np.r_[c[:1], c]; R = np.r_[R[:1], R]; a1 += 1; more[0] += 1
    for _ in range(30):
        if min(gap(a1), gap(a1, len(P) - 1)) > .9: break
        if a1 < len(P) - 1: a1 += 1
        else: v = P[-1] + (P[-1] - P[-2]) * [1, 1, 0]; P = np.r_[P, v[None]]; c = np.r_[c, c[-1:]]; R = np.r_[R, R[-1:]]; a1 += 1; more[1] += 1
    g = ground(P[:, :2]); gl, gr = ground(P[:, :2] - R * side[0]), ground(P[:, :2] + R * side[1]); lowest = np.minimum(g, np.minimum(gl, gr)); k = np.array([a0, a1])
    for i, j in ((a0, 0), (a1, len(P) - 1)): ab.append([i, round(float(lowest[min(i, j):max(i, j) + 1].min() - 1.5), 2)])
    print('   walls to barrier', [round(min(gap(i), gap(i, j)), 1) for i, j in ((a0, 0), (a1, len(P) - 1))], 'deck longer by', more)
    # pillars about every 24 m, never on the race and never on another road
    piers = []; along = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))]; span = along[k[-1]] - along[k[0]]
    if span > 34:
        N = int(round(span / 24))
        for j in range(1, N):
            w0 = along[k[0]] + span * j / N; best = None
            for dw in (0, 2, -2, 4, -4, 6, -6, 8, -8, 10, -10):
                i = int(np.argmin(abs(along - w0 - dw))); q = P[i, :2]; e_ = np.array([q + R[i] * o for o in np.arange(-side[0] + .8, side[1] - .7, .5)]); dd, ss = K.query(e_); sg = ((e_ - p[ss]) * nr[ss]).sum(1); lim = np.where(sg > 0, np.maximum(br[ss], bl[ss]), np.maximum(br[ss], bl[ss])); C = np.asarray(cls[(e_[:, 1] - grid.Z0).astype(int), (e_[:, 0] - grid.X0).astype(int)])
                if (dd < lim + 2.2).any() or (C == 0).any(): continue
                best = i; break
            if best is not None: piers.append([best, round(float(min(g[best], gl[best], gr[best]) - .6), 2)])
    clear = min(P[i, 2] - th - y[K.query(P[i, :2])[1]] for i in range(len(P)) if K.query(P[i, :2])[0] < 7) if (K.query(P[:, :2])[0] < 7).any() else None
    print('s', int(s[d.argmin()]), t.get('name'), 'length', round(float(along[-1])), 'half width', side, 'free height over the race', None if clear is None else round(float(clear), 2), 'pillars', len(piers), 'fit error', round(float(np.median(abs(h - hh))), 2))
    out.append(dict(name=t.get('name', ''), w=[round(v, 1) for v in side], th=th, p=[[round(float(v), 2) for v in q] for q in P], ab=ab, piers=piers, foot=foot))
# lamps: out when a deck is above them
J = json.load(open('assets/rovereto/props.json')); bad = []
def covered(q, m=1.6):
    for o in out:
        A = np.array(o['p'])[:, :2]
        for a, b in zip(A[:-1], A[1:]):
            v = b - a; L = np.hypot(*v); v /= L; w = q - a; k = w @ v; c = w @ np.array([-v[1], v[0]])
            if -m < k < L + m and -o['w'][0] - m < c < o['w'][1] + m: return True
    return False
keep = []
for l in J['lamps']:
    q = np.array([l[0], l[2]]); k = K.query(q)[1]; v = p[k] - q; arm = q + v / max(np.hypot(*v), 1e-6) * 2; (bad if covered(q) or covered(arm) else keep).append(l)
print('lamps', len(J['lamps']), '->', len(keep), 'out', bad[:12]); J['lamps'] = keep; json.dump(J, open('assets/rovereto/props.json', 'w'), separators=(',', ':')); json.dump(out, open('assets/rovereto/over.json', 'w'), separators=(',', ':'))
