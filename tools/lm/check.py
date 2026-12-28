"""Checks of the baked endurance car: python3 tools/lm/check.py [pictures folder]   (after bake.py, which leaves the final meshes in its cache)
1 ground clearance, 2 wheels free at full steering and spring travel, 3 holes: rays that go through the car, 4 double surfaces closer than 0.5 mm."""
import os, sys, math, pickle, tempfile, time
import numpy as np
from numba import njit, prange
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../car')]
import shape as SH, dims as D, rims as RM, body as BD
from body import TAB, windows
M = pickle.load(open(os.path.join(os.environ.get('LM_CACHE', os.path.join(tempfile.gettempdir(), 'lm-bake')), 'last.pkl'), 'rb')); OUT = sys.argv[1] if len(sys.argv) > 1 else None; T0 = time.time(); ok = True
NAMES = list(M); static = {k: (m['bone'][:, 0] == 0) & ((m['bone'][:, 2] == 0) if m['bone'].shape[1] > 2 else True) for k, m in M.items()}          # without the arms, whose outer ends move with the wheels
# ---- 1
y = {k: float(m['v'][static[k], 1].min()) for k, m in M.items() if static[k].any()}; print('lowest point of the body', {k: round(a, 3) for k, a in y.items()}, 'dims.CLEAR', D.CLEAR)
# ---- 2: every static point against the turning wheel (solid of revolution from the baked tyre and rim)
AX = [(-D.TF / 2, D.RF, D.ZF), (D.TF / 2, D.RF, D.ZF), (-D.TR / 2, D.RR, D.ZR), (D.TR / 2, D.RR, D.ZR)]
def dense(m, sel, lo, hi, step=.012):
    """Points on the triangles that touch the box."""
    V, F = m['v'], m['f'][sel[m['f']].all(1)]; T = V[F]; T = T[((T.max(1) > lo) & (T.min(1) < hi)).all(1)]; out = []
    if not len(T): return np.zeros((0, 3))
    n = np.clip(np.ceil(np.linalg.norm(np.stack([T[:, 1] - T[:, 0], T[:, 2] - T[:, 0], T[:, 2] - T[:, 1]], 1), axis=2).max(1) / step), 1, 60).astype(int)
    for k in np.unique(n): i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing='ij'); w = i + j <= k; a, b = i[w] / k, j[w] / k; t = T[n == k]; out.append((t[:, None, 0] * (1 - a - b)[None, :, None] + t[:, None, 1] * a[None, :, None] + t[:, None, 2] * b[None, :, None]).reshape(-1, 3))
    return np.concatenate(out)
for w in (1, 3):
    c = np.array(AX[w]); prof = {}
    for k in ('tyre', 'trim'):
        s = np.isin(M[k]['bone'][:, 0], [RM.WH + w, RM.SP + w]); p = M[k]['v'][s] - c; r = np.hypot(p[:, 1], p[:, 2]); q = np.round(p[:, 0] / .004).astype(int)
        for a in np.unique(q): prof[a] = max(prof.get(a, 0), r[q == a].max())
    qs = np.array(sorted(prof)); rs = np.array([prof[a] for a in qs]); lo, hi = c - .50, c + .50; worst = (9, None)
    P = {k: dense(m, static[k], lo, hi) for k, m in M.items() if k != 'clear'}
    for steer in (np.linspace(-.33, .33, 9) if w == 1 else [0.]):          # the limits of the travel are the ones that js/car/lm.js draws
        cs, sn = math.cos(steer), math.sin(steer)
        for tr in (-.05, -.02, 0., .014 if w == 1 else .032):
            for k, p in P.items():
                if not len(p): continue
                q = p - c - (0, tr, 0); x = q[:, 0] * cs + q[:, 2] * sn; z = -q[:, 0] * sn + q[:, 2] * cs; r = np.hypot(q[:, 1], z); R = np.interp(x / .004, qs, rs, left=0, right=0); d = np.where(R > 0, r - R, 9); i = d.argmin()
                if d[i] < worst[0]: worst = (float(d[i]), (k, p[i].round(3).tolist(), 'steer', round(float(steer), 2), 'travel', tr))
    print('front' if w == 1 else 'rear', 'wheel: smallest gap to the body %.1f mm' % (worst[0] * 1000), worst[1]); ok &= worst[0] > .0005
# ---- 3 and 4 (two faces of the same material and swatch look the same: they may share a plane)
def solid(P):
    """The closed body without the air in the wheel openings beside the tyres and in front of the lamp buckets."""
    Q = np.abs(P) * (1, 1, 0) + P * (0, 0, 1); d = SH.BODY.pts(np.ascontiguousarray(P), TAB)
    for f, r in ((BD.O_FW, Q[:, 0] - .53), (BD.O_RW, Q[:, 0] - .54), (BD.O_LAMP, -1.765 - Q[:, 2]), (BD.O_MOUTH, -2.02 - Q[:, 2]), (BD.O_DUCT, -2.02 - Q[:, 2]), (BD.O_EXH, np.minimum(np.minimum(P[:, 0] - .80, Q[:, 2] - .900), .34 - Q[:, 1]))): d = np.maximum(d, np.minimum(f(Q), r))
    Q = np.ascontiguousarray(Q); return np.maximum(d, -np.minimum(BD.HOUSE_F.pts(Q, TAB), BD.HOUSE_R.pts(Q, TAB)))
    return d
@njit(cache=True)
def raster(P, F, cull, W, H, z1, i1, z2, i2):
    for t in range(len(F)):
        a, b, c = P[F[t, 0]], P[F[t, 1]], P[F[t, 2]]
        if a[2] < .05 or b[2] < .05 or c[2] < .05: continue
        A = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if A == 0 or (cull[t] and A > 0): continue                       # y runs down on the screen: front faces are clockwise there
        for yy in range(max(0, int(min(a[1], b[1], c[1]))), min(H - 1, int(max(a[1], b[1], c[1]))) + 1):
            for xx in range(max(0, int(min(a[0], b[0], c[0]))), min(W - 1, int(max(a[0], b[0], c[0]))) + 1):
                x, y = xx + .5, yy + .5; u = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / A; v = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / A
                if u < 0 or v < 0 or u + v > 1: continue
                z = 1 / ((1 - u - v) / a[2] + u / b[2] + v / c[2])
                if z < z1[yy, xx]: z2[yy, xx] = z1[yy, xx]; i2[yy, xx] = i1[yy, xx]; z1[yy, xx] = z; i1[yy, xx] = t
                elif z < z2[yy, xx]: z2[yy, xx] = z; i2[yy, xx] = t
V, F, G, B = [], [], [], 0
for g, k in enumerate(NAMES):
    if k == 'clear': continue
    V.append(M[k]['v']); F.append(M[k]['f'] + B); G.append(np.full(len(M[k]['f']), g)); B += len(M[k]['v'])
SWATCH = np.concatenate([M[k]['uv'] if k == 'trim' else np.tile([-9., g], (len(M[k]['v']), 1)) if k == 'tyre' else np.random.default_rng(g).random((len(M[k]['v']), 2)) for g, k in enumerate(NAMES) if k != 'clear']); V, F, G = np.concatenate(V), np.concatenate(F), np.concatenate(G); cull = np.isin(G, [NAMES.index(k) for k in NAMES if k in ('trim', 'tyre')]); key = np.unique(np.round(V / 2e-5).astype(np.int64), axis=0, return_inverse=True)[1].ravel()[F]; N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-15)[:, None]
W, H = 960, 600; views = [(az, el, d, y) for az, el, d, y in ((0, 2, 4, .3), (0, 25, 4, .4), (30, 1, 4, .3), (60, 1, 4, .3), (90, 1, 4.6, .3), (90, 20, 4.6, .4), (120, 1, 4, .3), (150, 1, 4, .3), (150, 25, 4, .5), (180, 0, 3.6, .3), (180, 12, 3.6, .4), (205, 0, 3.6, .3), (270, 1, 4.6, .3), (20, 55, 4.4, .4), (160, 55, 4.4, .4), (195, 5, 2.4, .35))]; holes, dbl = [], {}
for az, el, dist, yy in views:                                                  # az 0 = from the front, 90 = from the right
    a, e = math.radians(az), math.radians(el); T = np.array([0, yy, 0.]); C = T + dist * np.array([math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)]); f = (T - C) / dist; r = np.cross(f, (0, 1, 0)); r /= np.linalg.norm(r); u = np.cross(r, f); t = math.tan(math.radians(22)); q = V - C; zc = q @ f; P = np.stack([W / 2 + H / 2 * (q @ r) / np.maximum(zc, 1e-6) / t, H / 2 - H / 2 * (q @ u) / np.maximum(zc, 1e-6) / t, zc], 1)
    z1, z2, i1, i2 = np.full((H, W), 1e9), np.full((H, W), 1e9), np.full((H, W), -1), np.full((H, W), -1); raster(P, F, cull, W, H, z1, i1, z2, i2)
    # 4: two nearly parallel faces that do not touch, less than .5 mm apart (a depth buffer of 24 bits tells .03 mm apart at 10 m; screw heads stand .7 mm above the paint)
    w = (i2 >= 0) & (z2 < 1e8) & (i1 >= 0); yi, xi = np.nonzero(w); A, Bb = i1[w], i2[w]; ray = f[None] + (xi + .5 - W / 2)[:, None] * t / (H / 2) * r + (H / 2 - yi - .5)[:, None] * t / (H / 2) * u; cos = np.abs((N[A] * ray).sum(1)) / np.linalg.norm(ray, axis=1); gap = (z2[w] - z1[w]) * cos; s = (gap < 5e-4) & (np.abs((N[A] * N[Bb]).sum(1)) > .96) & (cos > .05); A, Bb = A[s], Bb[s]; touch = (key[A][:, :, None] == key[Bb][:, None, :]).any((1, 2)) | (np.abs(SWATCH[F[A, 0]] - SWATCH[F[Bb, 0]]).max(1) < 1e-6); A, Bb, yi, xi = A[~touch], Bb[~touch], yi[s][~touch], xi[s][~touch]; pos = C + ray[s][~touch] * z1[yi, xi][:, None]
    for g1, g2, p in zip(G[A], G[Bb], pos): dbl.setdefault((NAMES[min(g1, g2)], NAMES[max(g1, g2)], tuple((np.array([abs(p[0]), p[1], p[2]]) / .10).round().astype(int))), []).append(p)
    # 3: nothing drawn, but the ray runs through more than 4 cm of the car
    m = i1 < 0; m[1::2] = False; m[:, 1::2] = False; yi, xi = np.nonzero(m); ray = f[None] + (xi + .5 - W / 2)[:, None] * t / (H / 2) * r + (H / 2 - yi - .5)[:, None] * t / (H / 2) * u; ray /= np.linalg.norm(ray, axis=1)[:, None]; s = np.full(len(ray), max(dist - 2.9, .1)); live = np.ones(len(ray), bool); hit = np.zeros(len(ray), bool)
    for _ in range(60):
        i = np.nonzero(live)[0]
        if not len(i): break
        d = solid(C + ray[i] * s[i, None]); h = d < 5e-4; hit[i[h]] = True; s[i] += np.maximum(d, 4e-4) * .9; live[i[h]] = False; live[i[s[i] > dist + 3]] = False
    i = np.nonzero(hit)[0]
    if len(i):
        E = C + ray[i] * s[i, None]; thick = np.stack([solid(E + ray[i] * k) < 0 for k in (.01, .02, .03, .04)], 1).all(1); glassy = (windows(E) > -.02) | (E[:, 1] < BD._low(np.abs(E) * (1, 1, 0) + E * (0, 0, 1)) + .02); k = thick & ~glassy; i, E = i[k], E[k]
        for p in E: holes.append((az, el, *p))
        if OUT and len(i): from PIL import Image; I = np.zeros((H, W, 3), np.uint8); I[i1 >= 0] = 70 + 60 * (G[i1[i1 >= 0]][:, None] % 3); I[yi[i], xi[i]] = (255, 0, 80); I[yi[i], np.minimum(xi[i] + 1, W - 1)] = (255, 0, 80); Image.fromarray(I).save(f'{OUT}/hole_{az}_{el}.png')
h = np.array(holes); print('holes:', len(h), 'sampled pixels in', len(views), 'views'); ok &= len(h) < 40
if len(h):
    k, c = np.unique(np.c_[h[:, 0], h[:, 1], (np.abs(h[:, 2:3]) / .1).round(), (h[:, 3:] / .1).round()], axis=0, return_counts=True)
    for a, n in sorted(zip(k.tolist(), c), key=lambda q: -q[1])[:14]: print('   view az %d el %d  near |x| %.1f y %.1f z %.1f : %d' % (a[0], a[1], a[2] / 10, a[3] / 10, a[4] / 10, n))
tot = sum(len(p) for p in dbl.values()); print('double surfaces:', tot, 'pixels'); ok &= tot < 200
for (a, b, k), p in sorted(dbl.items(), key=lambda q: -len(q[1]))[:14]: print('   %s / %s near |x| %.3f y %.3f z %.3f : %d' % (a, b, np.abs(np.array(p)[:, 0]).mean(), np.mean(p, 0)[1], np.mean(p, 0)[2], len(p)))
print('all good' if ok else 'LOOK AT THIS', '%.0f s' % (time.time() - T0))
