# Geometry toolkit for the spectators: distance fields, surface nets, quadric decimation, rasteriser, ambient occlusion.
import math, heapq, numpy as np
from numba import njit, prange, set_num_threads
from scipy.interpolate import PchipInterpolator
np.seterr(all="ignore"); set_num_threads(4); f32 = np.float32; A = lambda *v: np.array(v, np.float64); J = dict(fastmath=True, cache=True)
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)

# ---------------------------------------------------------------- distance fields (points P: n x 3 -> n distances)
@njit(parallel=True, **J)
def ell(P, c, r):
    o = np.empty(len(P), np.float32)
    for i in prange(len(P)):
        x, y, z = (P[i, 0] - c[0]) / r[0], (P[i, 1] - c[1]) / r[1], (P[i, 2] - c[2]) / r[2]
        k0 = math.sqrt(x * x + y * y + z * z); k1 = math.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2)
        o[i] = k0 * (k0 - 1) / k1 if k1 > 1e-9 else -min(r[0], r[1], r[2])
    return o

@njit(parallel=True, **J)
def cap(P, a, b, r1, r2): # tapered capsule
    o = np.empty(len(P), np.float32); bx, by, bz = b[0] - a[0], b[1] - a[1], b[2] - a[2]; l2 = bx * bx + by * by + bz * bz; rr = r1 - r2; a2 = l2 - rr * rr; il = 1 / l2
    for i in prange(len(P)):
        px, py, pz = P[i, 0] - a[0], P[i, 1] - a[1], P[i, 2] - a[2]; y = px * bx + py * by + pz * bz; z = y - l2
        x2 = (px * l2 - bx * y) ** 2 + (py * l2 - by * y) ** 2 + (pz * l2 - bz * y) ** 2; y2 = y * y * l2; z2 = z * z * l2; k = (1. if rr > 0 else -1.) * rr * rr * x2
        if (1. if z > 0 else -1.) * a2 * z2 > k: o[i] = math.sqrt(x2 + z2) * il - r2
        elif (1. if y > 0 else -1.) * a2 * y2 < k: o[i] = math.sqrt(x2 + y2) * il - r1
        else: o[i] = (math.sqrt(x2 * a2 * il) + y * rr) * il - r1
    return o

@njit(parallel=True, **J)
def _loft(P, a, X, Y, Z, L, T):
    o = np.empty(len(P), np.float32); m = len(T) - 1
    for i in prange(len(P)):
        px, py, pz = P[i, 0] - a[0], P[i, 1] - a[1], P[i, 2] - a[2]; y = px * Y[0] + py * Y[1] + pz * Y[2]; x = px * X[0] + py * X[1] + pz * X[2]; z = px * Z[0] + py * Z[1] + pz * Z[2]
        t = min(max(y / L, 0.), 1.) * m; j = min(int(t), m - 1); f = t - j; g = 1 - f; q = T[j]; w = T[j + 1]
        x -= q[0] * g + w[0] * f; z -= q[1] * g + w[1] * f; ra = (q[2] * g + w[2] * f) if x < 0 else (q[3] * g + w[3] * f); rb = (q[4] * g + w[4] * f) if z < 0 else (q[5] * g + w[5] * f); n = q[6] * g + w[6] * f
        rho = (abs(x / ra) ** n + abs(z / rb) ** n) ** (1 / n); r = math.sqrt(x * x + z * z); d = r * (1 - 1 / rho) if rho > .05 else -min(ra, rb); e = max(-y, y - L)
        o[i] = math.sqrt(d * d + e * e) if d > 0 and e > 0 else max(d, e)
    return o

class Loft:
    """Tube along a..b with superellipse sections. keys: (t, ox, oz, x-, x+, z-, z+, n); z- is towards the face side."""
    def __init__(s, a, b, keys, X=(1, 0, 0), m=128):
        s.a, b = A(*a), A(*b); s.L = np.linalg.norm(b - s.a); s.Y = (b - s.a) / s.L; X = np.asarray(X, float); s.X = unit(X - s.Y * (X @ s.Y)); s.Z = np.cross(s.X, s.Y); s.Z *= -1 if s.Z[2] < -1e-6 else 1; K = np.array(keys, float); s.T = PchipInterpolator(K[:, 0], K[:, 1:])(np.linspace(0, 1, m + 1))
    def __call__(s, P): return _loft(P, s.a, s.X, s.Y, s.Z, s.L, s.T)

@njit(parallel=True, **J)
def smin(a, b, k):
    o = np.empty(len(a), np.float32)
    for i in prange(len(a)): h = max(k - abs(a[i] - b[i]), 0.) / k; o[i] = min(a[i], b[i]) - h * h * k * .25
    return o
smax = lambda a, b, k: -smin(-a, -b, k)
def union(k, *d):
    r = d[0]
    for q in d[1:]: r = smin(r, q, k)
    return r
def box(P, c, h, r=.0, R=None): q = np.abs((P - np.asarray(c, f32)) @ (np.eye(3, dtype=f32) if R is None else np.asarray(R, f32))) - (np.asarray(h, f32) - r); return (np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r).astype(f32)
def plane(P, c, n): return ((P - np.asarray(c, f32)) @ np.asarray(unit(n), f32)).astype(f32)
def local(P, c, R): return ((P - np.asarray(c, f32)) @ np.asarray(R, f32)).astype(f32)  # columns of R = axes of the part
def rot(x=0, y=0, z=0):
    x, y, z = np.radians([x, y, z]); cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    return np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]) @ np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
mirror = lambda P: np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1).astype(f32)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

@njit(**J)
def _h(x, y, z): n = (x * 73856093) ^ (y * 19349663) ^ (z * 83492791); n = (n ^ (n >> 13)) * 1274126177 & 0x7fffffff; return ((n ^ (n >> 16)) & 0xffff) / 65535.
@njit(parallel=True, **J)
def noise(P, f, seed=0): # value noise, -1..1; f may differ per axis
    o = np.empty(len(P), np.float32)
    for i in prange(len(P)):
        x, y, z = P[i, 0] * f[0] + 100.5, P[i, 1] * f[1] + 100.5, P[i, 2] * f[2] + 100.5; a, b, c = int(math.floor(x)), int(math.floor(y)), int(math.floor(z)); x -= a; y -= b; z -= c; x = x * x * (3 - 2 * x); y = y * y * (3 - 2 * y); z = z * z * (3 - 2 * z); a += seed * 57; s = 0.
        for q in range(8): u, v, w = q & 1, q >> 1 & 1, q >> 2; s += _h(a + u, b + v, c + w) * (x if u else 1 - x) * (y if v else 1 - y) * (z if w else 1 - z)
        o[i] = s * 2 - 1
    return o

# ---------------------------------------------------------------- grids and polygons
class Grid:
    """Distance field sampled in a box; exact near the surface, coarse far from it."""
    def __init__(s, f, lo, hi, h, c=4):
        s.lo, s.h = A(*lo), h; n = (np.ceil((A(*hi) - s.lo) / h / c).astype(int) + 1); N = (n - 1) * c + 1; ax = [s.lo[k] + np.arange(n[k]) * h * c for k in range(3)]; C = f(np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3).astype(f32)).reshape(n).astype(f32)
        s.D, M = _up(C, c, h * c * 2.2); I = np.argwhere(M).astype(f32); s.D[M] = f((I * h + s.lo).astype(f32))
    def __call__(s, P): return sample(s.D, s.lo, s.h, np.asarray(P, f32))
@njit(parallel=True, **J)
def _up(C, c, band):
    n0, n1, n2 = C.shape; N = ((n0 - 1) * c + 1, (n1 - 1) * c + 1, (n2 - 1) * c + 1); D = np.empty(N, np.float32); M = np.zeros(N, np.bool_)
    for i in prange(N[0]):
        a = min(i // c, n0 - 2); x = i / c - a
        for j in range(N[1]):
            b = min(j // c, n1 - 2); y = j / c - b
            for k in range(N[2]):
                e = min(k // c, n2 - 2); z = k / c - e; v = 0.; m = 1e9
                for q in range(8): u, w, t = q & 1, q >> 1 & 1, q >> 2; g = C[a + u, b + w, e + t]; m = min(m, abs(g)); v += g * (x if u else 1 - x) * (y if w else 1 - y) * (z if t else 1 - z)
                D[i, j, k] = v; M[i, j, k] = m < band
    return D, M
@njit(parallel=True, **J)
def sample(D, lo, h, P):
    o = np.empty(len(P), np.float32); n0, n1, n2 = D.shape
    for i in prange(len(P)):
        x = min(max((P[i, 0] - lo[0]) / h, 0.), n0 - 1.001); y = min(max((P[i, 1] - lo[1]) / h, 0.), n1 - 1.001); z = min(max((P[i, 2] - lo[2]) / h, 0.), n2 - 1.001); a, b, c = int(x), int(y), int(z); x -= a; y -= b; z -= c
        o[i] = ((D[a, b, c] * (1 - x) + D[a + 1, b, c] * x) * (1 - y) + (D[a, b + 1, c] * (1 - x) + D[a + 1, b + 1, c] * x) * y) * (1 - z) + ((D[a, b, c + 1] * (1 - x) + D[a + 1, b, c + 1] * x) * (1 - y) + (D[a, b + 1, c + 1] * (1 - x) + D[a + 1, b + 1, c + 1] * x) * y) * z
    return o

@njit(**J)
def nets(D, lo, h):
    n0, n1, n2 = D.shape; I = np.full((n0, n1, n2), -1, np.int32); V = []; F = []
    for i in range(n0 - 1):
        for j in range(n1 - 1):
            for k in range(n2 - 1):
                s = 0
                for q in range(8): s += D[i + (q & 1), j + (q >> 1 & 1), k + (q >> 2)] < 0
                if s == 0 or s == 8: continue
                x = y = z = 0.; m = 0
                for q in range(8):
                    a = D[i + (q & 1), j + (q >> 1 & 1), k + (q >> 2)]
                    for e in range(3):
                        if q >> e & 1: continue
                        r = q | 1 << e; b = D[i + (r & 1), j + (r >> 1 & 1), k + (r >> 2)]
                        if (a < 0) == (b < 0): continue
                        t = a / (a - b); m += 1; x += (q & 1) + (t if e == 0 else 0); y += (q >> 1 & 1) + (t if e == 1 else 0); z += (q >> 2) + (t if e == 2 else 0)
                I[i, j, k] = len(V); V.append((lo[0] + (i + x / m) * h, lo[1] + (j + y / m) * h, lo[2] + (k + z / m) * h))
    for i in range(1, n0 - 1):
        for j in range(1, n1 - 1):
            for k in range(1, n2 - 1):
                a = D[i, j, k] < 0
                for e in range(3):
                    if e == 0: b = D[i + 1, j, k] < 0; q = (I[i, j - 1, k - 1], I[i, j, k - 1], I[i, j, k], I[i, j - 1, k])
                    elif e == 1: b = D[i, j + 1, k] < 0; q = (I[i - 1, j, k - 1], I[i - 1, j, k], I[i, j, k], I[i, j, k - 1])
                    else: b = D[i, j, k + 1] < 0; q = (I[i - 1, j - 1, k], I[i, j - 1, k], I[i, j, k], I[i - 1, j, k])
                    if a == b or min(q) < 0: continue
                    if not a: q = (q[3], q[2], q[1], q[0])
                    A_, B_, C_, E_ = V[q[0]], V[q[1]], V[q[2]], V[q[3]]; d1 = (A_[0] - C_[0]) ** 2 + (A_[1] - C_[1]) ** 2 + (A_[2] - C_[2]) ** 2; d2 = (B_[0] - E_[0]) ** 2 + (B_[1] - E_[1]) ** 2 + (B_[2] - E_[2]) ** 2
                    if d1 < d2: F.append((q[0], q[1], q[2])); F.append((q[0], q[2], q[3]))
                    else: F.append((q[0], q[1], q[3])); F.append((q[1], q[2], q[3]))
    return V, F
def grad(f, P, e=.0015):
    K = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], f32); D = [f((P + k * e).astype(f32)) for k in K]; return sum(k[None] * d[:, None] for k, d in zip(K, D)) / (4 * e)
def mesh(f, lo, hi, h, it=2):
    g = Grid(f, lo, hi, h); V, F = nets(g.D, g.lo, h); V = np.array(V, float).reshape(-1, 3); F = np.array(F, np.int32).reshape(-1, 3)
    for _ in range(it):
        d = f(V.astype(f32)); n = grad(f, V); V -= np.clip(d / np.maximum((n * n).sum(1), .2), -h * .6, h * .6)[:, None] * n
    return V, F

# ---------------------------------------------------------------- mesh helpers
@njit(**J)
def _acc(V, F, N):
    for a, b, c in F:
        ux, uy, uz = V[b, 0] - V[a, 0], V[b, 1] - V[a, 1], V[b, 2] - V[a, 2]; vx, vy, vz = V[c, 0] - V[a, 0], V[c, 1] - V[a, 1], V[c, 2] - V[a, 2]; x, y, z = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        for q in (a, b, c): N[q, 0] += x; N[q, 1] += y; N[q, 2] += z
def normals(V, F): N = np.zeros((len(V), 3)); _acc(np.asarray(V, float), F, N); return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
def compact(V, F, *att): u, i = np.unique(F, return_inverse=True); return (V[u], i.reshape(-1, 3).astype(np.int32), *[a[u] for a in att])
def edges(F): e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); return np.unique(e, axis=0, return_counts=True)
def border(F): # directed border edges, in the winding of their triangle
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); k = np.sort(e, 1); _, i, c = np.unique(k, axis=0, return_inverse=True, return_counts=True); return e[c[i.ravel()] == 1]
def components(n, F):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]]]); return connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), directed=False)[1]
def smooth(V, F, w=.5, it=1, keep=None):
    e, _ = edges(F); n = len(V); d = np.zeros(n); np.add.at(d, e.ravel(), 1); V = V.copy()
    for _ in range(it):
        S = np.zeros_like(V)
        for k in range(3): S[:, k] = np.bincount(e[:, 0], V[e[:, 1], k], n) + np.bincount(e[:, 1], V[e[:, 0], k], n)
        N = V + w * (S / np.maximum(d, 1)[:, None] - V)
        if keep is not None: N[keep] = V[keep]
        V = N
    return V

# quadric edge collapse with a heap; W = importance per vertex; borders stay in place
@njit(**J)
def _qem(V, F, W, target, maxerr, R, bw, lab, side):
    nV, nF = len(V), len(F); head = np.full(nV, -1, np.int64); nxt = np.full(3 * nF, -1, np.int64); alive = np.ones(nF, np.bool_); va = np.ones(nV, np.bool_); ver = np.zeros(nV, np.int64); Q = np.zeros((nV, 10)); bd = np.zeros(nV, np.bool_); mark = np.zeros(nV, np.int64); stamp = 0; left = nF
    def plane_(q, a, b, c, d, w): q[0] += w * a * a; q[1] += w * a * b; q[2] += w * a * c; q[3] += w * a * d; q[4] += w * b * b; q[5] += w * b * c; q[6] += w * b * d; q[7] += w * c * c; q[8] += w * c * d; q[9] += w * d * d
    for f in range(nF):
        for k in range(3): v = F[f, k]; nxt[3 * f + k] = head[v]; head[v] = 3 * f + k
    def nrm(a, b, c): u = b - a; v = c - a; return np.array([u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]])
    def shared(a, b): # faces that contain both
        n = 0; c = head[a]
        while c >= 0:
            f = c // 3
            if alive[f] and (F[f, 0] == b or F[f, 1] == b or F[f, 2] == b): n += 1
            c = nxt[c]
        return n
    def crease(a, b): # border of the mesh, border between two labels, or the cut of an unrolled tube
        f0 = -1; c = head[a]
        while c >= 0:
            f = c // 3
            if alive[f] and (F[f, 0] == b or F[f, 1] == b or F[f, 2] == b):
                if f0 < 0: f0 = f
                else: return lab[f] != lab[f0] or side[f] * side[f0] < 0
            c = nxt[c]
        return True
    for f in range(nF):
        a, b, c = F[f]; n = nrm(V[a], V[b], V[c]); l = math.sqrt((n * n).sum())
        if l < 1e-14: continue
        n /= l; d = -(n * V[a]).sum()
        for v in (a, b, c):
            w = W[v] * l; plane_(Q[v], n[0], n[1], n[2], d, w); p = V[v]; r = R[v] * w
            Q[v, 0] += r; Q[v, 4] += r; Q[v, 7] += r; Q[v, 3] -= r * p[0]; Q[v, 6] -= r * p[1]; Q[v, 8] -= r * p[2]; Q[v, 9] += r * (p * p).sum()
        for k in range(3):
            x, y = F[f, k], F[f, (k + 1) % 3]
            if crease(x, y):
                e = V[y] - V[x]; le = math.sqrt((e * e).sum()); m = np.array([e[1] * n[2] - e[2] * n[1], e[2] * n[0] - e[0] * n[2], e[0] * n[1] - e[1] * n[0]]); m /= max(math.sqrt((m * m).sum()), 1e-14); d2 = -(m * V[x]).sum(); bd[x] = bd[y] = True
                for v in (x, y): plane_(Q[v], m[0], m[1], m[2], d2, bw * W[v] * le * le)
    def ev(q, p): return q[0] * p[0] * p[0] + 2 * q[1] * p[0] * p[1] + 2 * q[2] * p[0] * p[2] + 2 * q[3] * p[0] + q[4] * p[1] * p[1] + 2 * q[5] * p[1] * p[2] + 2 * q[6] * p[1] + q[7] * p[2] * p[2] + 2 * q[8] * p[2] + q[9]
    def best(a, b):
        q = Q[a] + Q[b]
        if bd[a] != bd[b]: p = V[a].copy() if bd[a] else V[b].copy(); return max(ev(q, p), 0.), p
        A0, A1, A2, A4, A5, A7 = q[0], q[1], q[2], q[4], q[5], q[7]; det = A0 * (A4 * A7 - A5 * A5) - A1 * (A1 * A7 - A5 * A2) + A2 * (A1 * A5 - A4 * A2); t = A0 + A4 + A7; mid = (V[a] + V[b]) * .5; l = V[a] - V[b]; ll = (l * l).sum()
        if abs(det) > 1e-7 * t * t * t:
            x, y, z = -q[3], -q[6], -q[8]; p = np.array([(x * (A4 * A7 - A5 * A5) - A1 * (y * A7 - A5 * z) + A2 * (y * A5 - A4 * z)) / det, (A0 * (y * A7 - A5 * z) - x * (A1 * A7 - A5 * A2) + A2 * (A1 * z - y * A2)) / det, (A0 * (A4 * z - y * A5) - A1 * (A1 * z - y * A2) + x * (A1 * A5 - A4 * A2)) / det]); m = p - mid
            if (m * m).sum() < 2.2 * ll: return max(ev(q, p), 0.), p
        e0, e1, e2 = ev(q, V[a]), ev(q, V[b]), ev(q, mid)
        if e0 <= e1 and e0 <= e2: return max(e0, 0.), V[a].copy()
        if e1 <= e2: return max(e1, 0.), V[b].copy()
        return max(e2, 0.), mid
    heap = [(0., 0, 0, 0)]; heap.pop()
    for f in range(nF):
        for k in range(3):
            a, b = F[f, k], F[f, (k + 1) % 3]
            if a < b or crease(a, b): heapq.heappush(heap, (best(a, b)[0], int(a), int(b), 0))
    while left > target and len(heap):
        c, a, b, s = heapq.heappop(heap)
        if not va[a] or not va[b] or ver[a] + ver[b] != s: continue
        if c > maxerr: break
        ns = shared(a, b)
        if ns == 0 or ns > 2 or (bd[a] and bd[b] and not crease(a, b)): continue
        p = best(a, b)[1]
        stamp += 1; common = 0; k = head[a] # link condition
        while k >= 0:
            f = k // 3
            if alive[f]:
                for q in range(3): mark[F[f, q]] = stamp
            k = nxt[k]
        mark[a] = mark[b] = 0; k = head[b]; stamp += 1
        while k >= 0:
            f = k // 3
            if alive[f]:
                for q in range(3):
                    if mark[F[f, q]] == stamp - 1: common += 1; mark[F[f, q]] = stamp
            k = nxt[k]
        if common != ns: continue
        ok = True
        for v, o in ((a, b), (b, a)):
            k = head[v]
            while k >= 0 and ok:
                f = k // 3
                if alive[f] and F[f, 0] != o and F[f, 1] != o and F[f, 2] != o:
                    x, y = V[F[f, (k + 1) % 3]], V[F[f, (k + 2) % 3]]; n0 = nrm(V[v], x, y); n1 = nrm(p, x, y); l0 = math.sqrt((n0 * n0).sum()); l1 = math.sqrt((n1 * n1).sum()); e = max(((x - p) ** 2).sum(), ((y - p) ** 2).sum(), ((x - y) ** 2).sum())
                    if (n0 * n1).sum() < .25 * l0 * l1 or l1 < .06 * e: ok = False
                k = nxt[k]
        if not ok: continue
        V[a] = p; Q[a] += Q[b]; va[b] = False; ver[a] += 1; bd[a] = bd[a] or bd[b]; W[a] = max(W[a], W[b]); k = head[b]
        while k >= 0:
            f = k // 3; kn = nxt[k]
            if alive[f]:
                if F[f, 0] == a or F[f, 1] == a or F[f, 2] == a: alive[f] = False; left -= 1
                else: F[f, k % 3] = a; nxt[k] = head[a]; head[a] = k
            k = kn
        stamp += 1; mark[a] = stamp; k = head[a]; prev = -1
        while k >= 0:
            f = k // 3; kn = nxt[k]
            if not alive[f]:
                if prev < 0: head[a] = kn
                else: nxt[prev] = kn
            else:
                prev = k
                for q in range(3):
                    v = F[f, q]
                    if mark[v] != stamp: mark[v] = stamp; ver[v] += 0; heapq.heappush(heap, (best(a, v)[0], int(a), int(v), int(ver[a] + ver[v])))
            k = kn
    return F[alive], alive
def decimate(V, F, target, W=None, maxerr=1e9, reg=2e-3, bw=3., lab=None, side=None): # W, reg per vertex; lab, side per face; returns the surviving faces' numbers too
    V = np.array(V, float); n = len(V); z = np.zeros(len(F), np.int64); F, al = _qem(V, np.array(F, np.int64), np.ones(n) if W is None else np.array(W, float), int(target), float(maxerr), np.full(n, float(reg)) if np.isscalar(reg) else np.array(reg, float), float(bw), z if lab is None else np.array(lab, np.int64), z if side is None else np.array(side, np.int64)); return V, F.astype(np.int32), np.nonzero(al)[0]

# ---------------------------------------------------------------- z-buffer, ambient occlusion
@njit(**J)
def raster(X, Y, Z, F, zb, ib): # smaller Z is nearer
    H, W = zb.shape
    for f in range(len(F)):
        a, b, c = F[f]; x0, y0, x1, y1, x2, y2 = X[a], Y[a], X[b], Y[b], X[c], Y[c]; d = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(d) < 1e-12: continue
        for j in range(max(0, int(math.ceil(min(y0, y1, y2) - .5))), min(H - 1, int(math.floor(max(y0, y1, y2) - .5))) + 1):
            for i in range(max(0, int(math.ceil(min(x0, x1, x2) - .5))), min(W - 1, int(math.floor(max(x0, x1, x2) - .5))) + 1):
                px, py = i + .5, j + .5; u = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / d; v = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / d
                if u < -1e-6 or v < -1e-6 or u + v > 1 + 1e-6: continue
                z = Z[a] + (Z[b] - Z[a]) * u + (Z[c] - Z[a]) * v
                if z < zb[j, i]: zb[j, i] = z; ib[j, i] = f
def sphere(n): i = np.arange(n) + .5; y = 1 - 2 * i / n; r = np.sqrt(1 - y * y); a = i * math.pi * (3 - math.sqrt(5)); return np.stack([np.cos(a) * r, y, np.sin(a) * r], 1)
@njit(parallel=True, **J)
def _vis(P, N, d, X, Y, o, s, zb, bias, acc, wt):
    H, W = zb.shape
    for i in prange(len(P)):
        c = N[i, 0] * d[0] + N[i, 1] * d[1] + N[i, 2] * d[2]
        if c <= .02: continue
        wt[i] += c; q0, q1, q2 = P[i, 0] + N[i, 0] * bias, P[i, 1] + N[i, 1] * bias, P[i, 2] + N[i, 2] * bias; x = int((q0 * X[0] + q1 * X[1] + q2 * X[2] - o[0]) * s); y = int((q0 * Y[0] + q1 * Y[1] + q2 * Y[2] - o[1]) * s)
        if x < 0 or y < 0 or x >= W or y >= H or -(q0 * d[0] + q1 * d[1] + q2 * d[2]) < zb[y, x] + bias: acc[i] += c
def occlusion(V, F, P, N, dirs=144, px=.0035, bias=.004):
    """Share of the open hemisphere (cosine weighted) seen from points P with normals N, blocked by mesh V, F."""
    acc = np.zeros(len(P)); wt = np.zeros(len(P)); V = np.asarray(V, float); P = np.asarray(P, float); N = np.asarray(N, float)
    for d in sphere(dirs):
        X = unit(np.cross([0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0], d)); Y = np.cross(d, X); x, y = V @ X, V @ Y; o = np.array([x.min() - .01, y.min() - .01]); s = 1 / px; zb = np.full((int((y.max() - o[1]) * s) + 3, int((x.max() - o[0]) * s) + 3), 1e9); raster((x - o[0]) * s, (y - o[1]) * s, -(V @ d), F, zb, np.zeros(zb.shape, np.int32)); _vis(P, N, d, X, Y, o, s, zb, bias, acc, wt)
    return acc / np.maximum(wt, 1e-6)

@njit(parallel=True, **J)
def _carve(D, lo, h, d, X, Y, o, s, zb, lim):
    n0, n1, n2 = D.shape; H, W = zb.shape
    for i in prange(n0):
        for j in range(n1):
            for k in range(n2):
                if D[i, j, k] >= lim: continue
                p0, p1, p2 = lo[0] + i * h, lo[1] + j * h, lo[2] + k * h; x = int((p0 * X[0] + p1 * X[1] + p2 * X[2] - o[0]) * s); y = int((p0 * Y[0] + p1 * Y[1] + p2 * Y[2] - o[1]) * s); g = lim
                if x >= 0 and y >= 0 and x < W and y < H: g = min(lim, zb[y, x] + p0 * d[0] + p1 * d[1] + p2 * d[2])
                if g > D[i, j, k]: D[i, j, k] = g
def shell(V, F, h=.008, dirs=170, grow=.002, blur=.6): # one closed skin around everything that can be seen from outside
    from scipy.ndimage import gaussian_filter; V = np.asarray(V, float); lo = V.min(0) - 4 * h; n = (np.ceil((V.max(0) + 4 * h - lo) / h)).astype(int) + 1; D = np.full(tuple(n), -3 * h, np.float32)
    for d in sphere(dirs):
        if d[1] < -.75: continue
        X = unit(np.cross([0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0], d)); Y = np.cross(d, X); x, y = V @ X, V @ Y; o = np.array([x.min() - .01, y.min() - .01]); s = 2.5 / h; zb = np.full((int((y.max() - o[1]) * s) + 3, int((x.max() - o[0]) * s) + 3), 1e9); raster((x - o[0]) * s, (y - o[1]) * s, -(V @ d), F, zb, np.zeros(zb.shape, np.int32)); _carve(D, lo, h, d, X, Y, o, s, zb, 3 * h)
    D = gaussian_filter(D, blur) - f32(grow); Q, G = nets(D, lo, h); Q = np.array(Q, float).reshape(-1, 3); G = np.array(G, np.int32).reshape(-1, 3); L = components(len(Q), G); c = np.bincount(L); return compact(Q, G[(c[L] > 40)[G[:, 0]]])
def slab(fn, nu, nv, t=.003, loop=False): # thick sheet over a parameter grid; fn(u, v) -> points
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij'); P = fn(u.ravel(), v.ravel()); I = np.arange(nu * nv).reshape(nu, nv); q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); F = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); N = normals(P, F)
    if loop: m = N[I[0]] + N[I[-1]]; m /= np.linalg.norm(m, axis=1)[:, None]; N[I[0]] = m; N[I[-1]] = m
    V = np.concatenate([P + N * t / 2, P - N * t / 2]); n = nu * nv; F = np.concatenate([F, F[:, ::-1] + n]); r = [np.concatenate([I[0, :], I[1:, -1], I[-1, -2::-1], I[-2:0:-1, 0]])] if not loop else []
    for e in r: a, b = e, np.roll(e, -1); F = np.concatenate([F, np.stack([a, b, b + n], 1), np.stack([a, b + n, a + n], 1)])
    if loop:
        for a, b in ((I[:-1, -1], I[1:, -1]), (I[1:, 0], I[:-1, 0])): F = np.concatenate([F, np.stack([a, b, b + n], 1), np.stack([a, b + n, a + n], 1)])
        m = np.arange(len(V)); k = np.concatenate([I[-1], I[-1] + n]); m[k] = np.concatenate([I[0], I[0] + n]); F = m[F]
    return (*compact(V, F.astype(np.int32)),)
