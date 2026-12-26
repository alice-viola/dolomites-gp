"""The leather: the smooth suit surface gets extra length where the joints are open in the rest pose, and the cloth solver lays it in folds over the body."""
import time
from shape import *
def limbs(P):
    """Coordinates used by folds, panels and skin weights: spine (s, back+), upper arm, elbow, forearm, thigh, knee, shank frames and which part a point belongs to."""
    Q = mirror(P); U = onspine(P); f0 = smin(trunk(P), _tz_(Q), .05); fa = smin(arm(Q), _del_(Q), .03); fl = leg(Q); return dict(Q=Q, U=U, ua=loc(Q, 'ua'), el=loc(Q, 'el'), fa=loc(Q, 'fa'), th=loc(Q, 'th'), kn=loc(Q, 'kn'), sh=loc(Q, 'sh'), ft=f0, qa=f0 - fa, ql=f0 - fl, al=fa - fl)
import shape; _tz_, _del_ = shape._tz, shape._del
bump = lambda x, a, b, c, d: ss(a, b, x) * (1 - ss(c, d, x))
def grain(P):
    L = limbs(P.astype(f32)); a = np.interp(L['U'][:, 0], shape.SS, shape._a); g = np.stack([np.zeros(len(P)), np.sin(a), -np.cos(a)], 1); sx = np.stack([np.sign(P[:, 0]) + (P[:, 0] == 0), np.ones(len(P)), np.ones(len(P))], 1)
    for up, lo, half, q in (('ua', 'fa', 'el', L['qa']), ('th', 'sh', 'kn', L['ql'])):
        t = ss(-.03, .03, L[half][:, 1])[:, None]; d = (FR[bn(up)][:3, 1] * (1 - t) + FR[bn(lo)][:3, 1] * t) * sx; w = (ss(-.01, .03, q) * (L['al'] < 0 if up == 'ua' else L['al'] >= 0))[:, None]; g = g * (1 - w) + d * w
    return g / np.maximum(np.linalg.norm(g, axis=1), 1e-6)[:, None]
@njit(**J)
def _crease(X, N, E, L0, B, Lb, Kb, kn, kt, w, P, it, lo_):
    """Leather on a body: keeps its lengths (E), resists bending (B) and is pulled back to the smooth surface along the normal (kn) and a little along the surface (kt)."""
    n = len(X); S = np.zeros((n, 3)); dg = np.zeros(n)
    for q in range(len(E)): dg[E[q, 0]] += 1; dg[E[q, 1]] += 1
    for r in range(it):
        for q in range(len(E)):
            q = q if r & 1 else len(E) - 1 - q; a, b = E[q]; s = w[a] + w[b]
            if s == 0: continue
            x, y, z = P[b, 0] - P[a, 0], P[b, 1] - P[a, 1], P[b, 2] - P[a, 2]; l = math.sqrt(x * x + y * y + z * z) + 1e-12; c = (l - L0[q]) / l / s * .9; u = c * w[a]; v = c * w[b]
            P[a, 0] += u * x; P[a, 1] += u * y; P[a, 2] += u * z; P[b, 0] -= v * x; P[b, 1] -= v * y; P[b, 2] -= v * z
        S[:] = 0. # bending: the displacement follows its neighbours
        for q in range(len(E)):
            a, b = E[q]
            for k in range(3): S[a, k] += P[b, k] - X[b, k]; S[b, k] += P[a, k] - X[a, k]
        for i in range(n):
            if w[i] > 0:
                for k in range(3): P[i, k] += Kb * (S[i, k] / dg[i] - (P[i, k] - X[i, k]))
        for i in range(n):
            if w[i] == 0: continue
            x, y, z = P[i, 0] - X[i, 0], P[i, 1] - X[i, 1], P[i, 2] - X[i, 2]; h = x * N[i, 0] + y * N[i, 1] + z * N[i, 2]; x -= h * N[i, 0]; y -= h * N[i, 1]; z -= h * N[i, 2]; g = h * (1 - kn[i]) if h > 0 else h * (1 - 2 * kn[i]); g = max(g, lo_); t = 1 - kt[i]
            P[i, 0] = X[i, 0] + x * t + g * N[i, 0]; P[i, 1] = X[i, 1] + y * t + g * N[i, 1]; P[i, 2] = X[i, 2] + z * t + g * N[i, 2]
    return P
def crease(V, F, wide, long, hold, pin, bend=.2, it=260, kn=.012, kt=.02, seed=4, low=-.0035, D=None, amp=1.):
    """D: displacement to start from (a coarser pass), otherwise a little noise"""
    rng = np.random.default_rng(seed); N = normals(V, F); E, _ = edges(F); m = (V[E[:, 0]] + V[E[:, 1]]) / 2; e = V[E[:, 1]] - V[E[:, 0]]; l = np.linalg.norm(e, axis=1); G = grain(m); al = (np.abs((e * G).sum(1)) / l) ** 2; at = lambda q: (q[E[:, 0]] + q[E[:, 1]]) / 2; L0 = l * (al * at(long) + (1 - al) * at(wide))
    k = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); o = np.concatenate([F[:, 2], F[:, 0], F[:, 1]]); i = np.lexsort((k[:, 1], k[:, 0])); k, o = k[i], o[i]; s = (k[1:] == k[:-1]).all(1); Q = np.stack([o[:-1][s], o[1:][s]], 1); Lb = np.linalg.norm(V[Q[:, 0]] - V[Q[:, 1]], axis=1)
    p = rng.permutation(len(E)); E, L0 = E[p], L0[p]; p = rng.permutation(len(Q)); Q, Lb = Q[p], Lb[p]; w = np.ones(len(V)); w[pin] = 0; f = V.astype(f32); P = V + N * ((noise(f, (38., 38., 38.), seed) * .0016 + noise(f, (80., 80., 80.), seed + 1) * .0006)[:, None] * amp * (1 - hold[:, None])) + (0 if D is None else D * w[:, None])
    return _crease(V, N, E.astype(np.int64), L0, Q.astype(np.int64), Lb, float(bend), kn + hold * .3, kt + hold * .3, w, P, it, low)
def slack(V):
    """Extra length along and across the limbs, how firmly the leather sits, and the part that never moves."""
    L = limbs(V.astype(f32)); s, back = L['U'].T; arm_, leg_ = (L['qa'] > 0) & (L['al'] < 0), (L['ql'] > 0) & (L['al'] >= 0); el, kn_, ua, fa, th, sh = (L[q] for q in ('el', 'kn', 'ua', 'fa', 'th', 'sh')); n = len(V); lg = np.zeros(n); wd = np.zeros(n); E3 = lambda P, c, r, p=2: np.exp(-(np.linalg.norm((P - A(*c)) / A(*r), axis=1)) ** p)
    crook = ss(-.030, .025, el[:, 2]); lg += arm_ * (bump(el[:, 1], -.085, -.045, .045, .085) * (.02 + .15 * crook)); lg += arm_ * bump(fa[:, 1], .12, .15, .30, .31) * .05; lg += arm_ * bump(ua[:, 1], .05, .09, .20, .24) * .035
    hollow = ss(.022, -.030, kn_[:, 2]); lg += leg_ * (bump(kn_[:, 1], -.10, -.055, .055, .10) * (.01 + .16 * hollow)); lg += leg_ * bump(sh[:, 1], .13, .17, .42, .43) * .07; lg += leg_ * bump(th[:, 1], .02, .06, .30, .34) * .03
    tr = ~arm_ & ~leg_; belly = ss(.03, -.06, back); lg += tr * bump(s, .02, .07, .22, .29) * (.035 + .10 * belly); wd += tr * bump(s, .02, .07, .22, .29) * .015; lg += E3(th, (-.02, .05, .085), (.075,) * 3) * .09; pit = E3(ua, (-.055, .05, .02), (.07,) * 3); lg += pit * .08; wd += pit * .04
    hold = np.maximum.reduce([arm_ * E3(el, (0, 0, -.05), (.045, .055, .04), 4), leg_ * E3(kn_, (0, 0, .065), (.055, .070, .045), 4), E3(ua, (.055, .015, -.01), (.05, .07, .06), 4), (back > .04) * bump(s, .27, .31, .60, .62) * ss(.13, .08, np.abs(V[:, 0]))])
    return wd, lg, hold, np.where((s > .56) & tr | arm_ & (fa[:, 1] > .235) | leg_ & (sh[:, 1] > .36))[0]
def spread(V0, D, V, k=4):
    from scipy.spatial import cKDTree; d, i = cKDTree(V0).query(V, k=k, workers=4); w = 1 / (d + 1e-3) ** 2; return (D[i] * w[..., None]).sum(1) / w.sum(1)[:, None]
def lay(h=.0042, H=.0095, it=500, bend=.35, kn=.0018, kt=.004, seed=4, k=1., it2=60, k2=.35, kn2=.004):
    t0 = time.time(); V0, F0 = mesh(suit, LO, HI, H); wd, lg, hold, pin = slack(V0); W0 = crease(V0, F0, 1 + wd * k, 1 + lg * k, hold, pin, bend, it, kn, kt, seed); t1 = time.time(); q = lambda V, W: 'moved %.1f mm (99 %%: %.1f)' % (1000 * np.linalg.norm(W - V, axis=1).mean(), 1000 * np.percentile(np.linalg.norm(W - V, axis=1), 99)); print('big folds: %d points, %.1f s,' % (len(V0), t1 - t0), q(V0, W0))
    V, F = mesh(suit, LO, HI, h); D = spread(V0, W0 - V0, V); wd, lg, hold, pin = slack(V)
    if it2: # the finer creases on top: lengths of the big folds plus some more
        W = V + D; N = normals(W, F); W = crease(W, F, 1 + wd * k2, 1 + lg * k2, hold, pin, .25, it2, kn2, .02, seed + 7, -.002, None, .5)
    else: W = V + D
    print('leather: %d points, %.1f s,' % (len(V), time.time() - t1), q(V, W)); return V, F, W
if __name__ == '__main__':
    import geo, pack; k = dict(a.split('=') for a in sys.argv[1:]); V, F, W = lay(**{a: (int if a in ('it', 'it2', 'seed') else float)(b) for a, b in k.items()}); W = smooth(W, F, .5, 1); m = geo.Mesh(W, F, normals(W, F), ci=0., ao=1.); print(pack.write(os.path.join(HERE, '../../lab/rider/view.bin'), [('a', m)], dict(palette=[[.02, .06, .35, 0]])))
