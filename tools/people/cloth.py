# Draping: position based dynamics of a triangle mesh over the body's distance field.
from core import *

def sheet(f, cuts, lo, hi, h): # open surface f = 0 without the parts where a cut function is positive; clean borders
    V, F = mesh(f, lo, hi, h, 2); C = lambda P: np.max([c(P.astype(f32)) for c in cuts], 0); F = F[C(V[F].mean(1)) < 0]; V, F = compact(V, F); L = components(len(V), F); V, F = compact(V, F[L[F[:, 0]] == np.bincount(L).argmax()])
    for _ in range(3): # drop dangling triangles, they make ragged borders
        e, c = edges(F); n = np.bincount(F.ravel(), minlength=len(V)); F = F[(n[F] > 1).all(1)]; V, F = compact(V, F)
    b = np.unique(border(F))
    for _ in range(4): P = V[b]; n = grad(C, P); V[b] = P - (C(P) / np.maximum((n * n).sum(1), .2))[:, None] * n; P = V[b]; n = grad(f, P); V[b] = P - (f(P.astype(f32)) / np.maximum((n * n).sum(1), .2))[:, None] * n
    e = border(F); nb = [[] for _ in range(len(V))]; [(nb[i].append(j), nb[j].append(i)) for i, j in e]; idx = np.array([i for i in b if len(nb[i]) == 2]); N = np.array([nb[i] for i in idx])
    for _ in range(6): V[idx] = V[idx] * .5 + (V[N[:, 0]] + V[N[:, 1]]) * .25
    return V, F

class Skin:
    """Signed distance to a draped open sheet, valid close to it (used as an obstacle for the next layer)."""
    def __init__(s, V, F): from scipy.spatial import cKDTree; s.V, s.N = V, normals(V, F); s.t = cKDTree(V)
    def __call__(s, P, far=.035):
        d, i = s.t.query(P, k=3, distance_upper_bound=far, workers=4); o = np.full(len(P), .05, f32); m = np.isfinite(d[:, 0])
        if m.any(): j = np.where(np.isfinite(d[m]), i[m], i[m][:, :1]); w = 1 / (np.where(np.isfinite(d[m]), d[m], 1e3) + 1e-4) ** 2; q = P[m][:, None] - s.V[j]; h = (q * s.N[j]).sum(2); t = np.sqrt(np.maximum((q ** 2).sum(2) - h * h, 0))[:, 0]; h = (h * w).sum(1) / w.sum(1); o[m] = np.where(t > .012, np.maximum(h, .02), h)
        return o

@njit(**J)
def _sim(X, E, L0, K, B, Lb, Kb, w, D, lo, h, gap, steps, sub, dt, grav, mu, Dm, hold, kh, T0, floor):
    n = len(X); V = np.zeros((n, 3)); P = X.copy(); n0, n1, n2 = D.shape; ds = dt / sub
    for st in range(steps):
        damp = Dm if st < steps * .8 else Dm * 2.5
        for ss_ in range(sub):
            for i in range(n):
                if w[i] == 0: continue
                for k in range(3): V[i, k] *= 1 - damp * ds
                V[i, 1] -= grav * ds
                for k in range(3): X[i, k] = P[i, k]; P[i, k] += V[i, k] * ds
                if P[i, 1] < floor: P[i, 1] = floor
            r = (st * sub + ss_) & 1
            for q in range(len(E)):
                q_ = q if r else len(E) - 1 - q; a, b = E[q_]; wa, wb = w[a], w[b]; s = wa + wb
                if s == 0: continue
                x, y, z = P[b, 0] - P[a, 0], P[b, 1] - P[a, 1], P[b, 2] - P[a, 2]; l = math.sqrt(x * x + y * y + z * z) + 1e-12; c = (l - L0[q_]) / l / s * (K[q_] if l > L0[q_] else K[q_] * .55)
                P[a, 0] += wa * c * x; P[a, 1] += wa * c * y; P[a, 2] += wa * c * z; P[b, 0] -= wb * c * x; P[b, 1] -= wb * c * y; P[b, 2] -= wb * c * z
            for q in range(len(B)):
                a, b = B[q]; wa, wb = w[a], w[b]; s = wa + wb
                if s == 0: continue
                x, y, z = P[b, 0] - P[a, 0], P[b, 1] - P[a, 1], P[b, 2] - P[a, 2]; l = math.sqrt(x * x + y * y + z * z) + 1e-12; c = (l - Lb[q]) / l / s * Kb
                P[a, 0] += wa * c * x; P[a, 1] += wa * c * y; P[a, 2] += wa * c * z; P[b, 0] -= wb * c * x; P[b, 1] -= wb * c * y; P[b, 2] -= wb * c * z
            for i in range(n):
                if w[i] == 0: continue
                if hold[i] > 0:
                    for k in range(3): P[i, k] += (T0[i, k] - P[i, k]) * min(1., hold[i] * kh)
                x = min(max((P[i, 0] - lo[0]) / h, 1.), n0 - 3.); y = min(max((P[i, 1] - lo[1]) / h, 1.), n1 - 3.); z = min(max((P[i, 2] - lo[2]) / h, 1.), n2 - 3.); a, b, c = int(x), int(y), int(z); x -= a; y -= b; z -= c
                g = ((D[a, b, c] * (1 - x) + D[a + 1, b, c] * x) * (1 - y) + (D[a, b + 1, c] * (1 - x) + D[a + 1, b + 1, c] * x) * y) * (1 - z) + ((D[a, b, c + 1] * (1 - x) + D[a + 1, b, c + 1] * x) * (1 - y) + (D[a, b + 1, c + 1] * (1 - x) + D[a + 1, b + 1, c + 1] * x) * y) * z - gap[i]
                if g < 0:
                    a += x > .5; b += y > .5; c += z > .5; nx = D[a + 1, b, c] - D[a - 1, b, c]; ny = D[a, b + 1, c] - D[a, b - 1, c]; nz = D[a, b, c + 1] - D[a, b, c - 1]; l = math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9; nx /= l; ny /= l; nz /= l; g = max(g, -.02)
                    P[i, 0] -= g * nx; P[i, 1] -= g * ny; P[i, 2] -= g * nz; tx, ty, tz = P[i, 0] - X[i, 0], P[i, 1] - X[i, 1], P[i, 2] - X[i, 2]; d = tx * nx + ty * ny + tz * nz; P[i, 0] -= mu * (tx - d * nx); P[i, 1] -= mu * (ty - d * ny); P[i, 2] -= mu * (tz - d * nz)
            for i in range(n):
                if w[i] == 0: continue
                m = 0.
                for k in range(3): V[i, k] = (P[i, k] - X[i, k]) / ds; m += V[i, k] ** 2
                if m > 9.: m = 3. / math.sqrt(m); V[i, 0] *= m; V[i, 1] *= m; V[i, 2] *= m
    return P

def drape(V, F, body, grain, wide=1.0, long=1.0, pin=None, hold=None, kh=.02, gap=.004, bend=.04, steps=110, sub=14, dt=1 / 60, mu=.35, damp=1.2, seed=1, floor=-9.):
    """grain(P) = unit vectors along the thread; wide, long = rest size relative to the start shape across and along it (numbers or arrays per vertex)."""
    rng = np.random.default_rng(seed); E, _ = edges(F); m = (V[E[:, 0]] + V[E[:, 1]]) / 2; e = V[E[:, 1]] - V[E[:, 0]]; l = np.linalg.norm(e, axis=1); G = grain(m); al = (np.abs((e * G).sum(1)) / l) ** 2; at = lambda q: q if np.isscalar(q) else (np.asarray(q)[E[:, 0]] + np.asarray(q)[E[:, 1]]) / 2; L0 = l * (al * at(long) + (1 - al) * at(wide))
    fe = {} ; k = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); o = np.concatenate([F[:, 2], F[:, 0], F[:, 1]]); i = np.lexsort((k[:, 1], k[:, 0])); k, o = k[i], o[i]; s = (k[1:] == k[:-1]).all(1); B = np.stack([o[:-1][s], o[1:][s]], 1); Lb = np.linalg.norm(V[B[:, 0]] - V[B[:, 1]], axis=1)
    p = rng.permutation(len(E)); E, L0 = E[p], L0[p]; p = rng.permutation(len(B)); B, Lb = B[p], Lb[p]; w = np.ones(len(V)); w[pin if pin is not None else []] = 0; g = np.full(len(V), gap) if np.isscalar(gap) else np.asarray(gap, float); X = V + rng.normal(0, .0006, V.shape)
    return _sim(X.copy(), E.astype(np.int64), L0, np.full(len(E), .9), B.astype(np.int64), Lb * 1.0, float(bend), w, body.D, body.lo, body.h, g, steps, sub, dt, 9.8, mu, damp, np.zeros(len(V)) if hold is None else np.asarray(hold, float), kh, V.copy(), float(floor))
