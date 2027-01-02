"""Checks of a baked rally car: python3 tools/rally/check.py [pasubio | zugna | marmolada]   (after bake.py, which leaves the final meshes in its cache)
1 ground clearance, 2 wheels free at full steering and spring travel."""
import os, sys, math, pickle, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OWN = dict(pasubio='rally1', zugna='rally1', marmolada='marmolada'); ONE = next((a for a in sys.argv[1:] if a in OWN), ''); sys.path[:0] = [os.path.join(HERE, '..', OWN[ONE]) if ONE else HERE]; import dims as D
M = pickle.load(open(os.path.join(os.environ.get('RALLY_CACHE', os.path.join(tempfile.gettempdir(), 'rally-bake')), ONE, 'last.pkl'), 'rb')); ok = True; WH, SP = 5, 9; still = {k: m['bone'][:, 0] == 0 for k, m in M.items()}
y = min(float(m['v'][still[k], 1].min()) for k, m in M.items() if still[k].any()); print('lowest point of the body %.3f m' % y); ok &= y > .045      # the rubber lip in front hangs lowest
def dense(m, sel, lo, hi, step=.012):
    """Points on the triangles that touch the box."""
    V, F = m['v'], m['f'][sel[m['f']].all(1)]; T = V[F]; T = T[((T.max(1) > lo) & (T.min(1) < hi)).all(1)]; out = [np.zeros((0, 3))]
    if len(T):
        n = np.clip(np.ceil(np.linalg.norm(np.stack([T[:, 1] - T[:, 0], T[:, 2] - T[:, 0], T[:, 2] - T[:, 1]], 1), axis=2).max(1) / step), 1, 60).astype(int)
        for k in np.unique(n): i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing='ij'); w = i + j <= k; a, b = i[w] / k, j[w] / k; t = T[n == k]; out.append((t[:, None, 0] * (1 - a - b)[None, :, None] + t[:, None, 1] * a[None, :, None] + t[:, None, 2] * b[None, :, None]).reshape(-1, 3))
    return np.concatenate(out)
for w, c, steers in ((1, (D.TF / 2, D.RF, D.ZF), np.linspace(-.30, .30, 9)), (3, (D.TR / 2, D.RR, D.ZR), [0.])):          # the limits of the travel are the ones that js/car/rally.js draws
    c = np.array(c); prof = {}
    for k in ('tyre', 'trim'):
        s = np.isin(M[k]['bone'][:, 0], [WH + w, SP + w]); p = M[k]['v'][s] - c; r = np.hypot(p[:, 1], p[:, 2]); q = np.round(p[:, 0] / .004).astype(int)
        for a in np.unique(q): prof[a] = max(prof.get(a, 0), r[q == a].max())
    qs = np.array(sorted(prof)); rs = np.array([prof[a] for a in qs]); P = {k: dense(m, still[k], c - .5, c + .5) for k, m in M.items() if k != 'clear'}; worst = (9, None)
    for steer in steers:
        cs, sn = math.cos(steer), math.sin(steer)
        for tr in (-.045, -.02, 0., .026):
            for k, p in P.items():
                if len(p): q = p - c - (0, tr, 0); x = q[:, 0] * cs + q[:, 2] * sn; z = -q[:, 0] * sn + q[:, 2] * cs; R = np.interp(x / .004, qs, rs, left=0, right=0); d = np.where(R > 0, np.hypot(q[:, 1], z) - R, 9); i = d.argmin(); worst = min(worst, (float(d[i]), (k, p[i].round(3).tolist(), 'steer', round(float(steer), 2), 'travel', tr)), key=lambda e: e[0])
    print('front' if w == 1 else 'rear', 'wheel: smallest gap to the body %.1f mm' % (worst[0] * 1000), worst[1]); ok &= worst[0] > .0005
print('PASS' if ok else 'FAIL'); sys.exit(not ok)
