"""Geometry kernel of the car baker: station curves, SDF meshing (surface nets + projection), quadric simplification,
exact cutting along implicit curves, lofts, plates, sweeps and ambient occlusion. Only numpy, scipy and numba."""
import math, heapq
import numpy as np
np.seterr(all="ignore")
from numba import njit, prange
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.ndimage import gaussian_filter1d

# ------------------------------------------------------------------ station curves
Z0, DZ, NZ = -2.75, .005, 1010

def curve(*pts, s=.03):
    """(z, value) control points -> table over the car length, C2 smooth (PCHIP, then Gaussian of sigma s metres)."""
    p = np.array(pts, float); z = Z0 + DZ * np.arange(NZ)
    y = PchipInterpolator(p[:, 0], p[:, 1])(np.clip(z, p[0, 0], p[-1, 0]))
    return gaussian_filter1d(y, s / DZ, mode='nearest') if s > 0 else y

@njit(inline='always')
def tix(z):
    t = (z - Z0) / DZ; i = int(math.floor(t))
    if i < 1: return 1, 0.
    if i > NZ - 3: return NZ - 3, 1.
    return i, t - i

@njit(inline='always')
def tv(T, p, i, f):
    """Cubic B-spline lookup of table row p."""
    g = 1. - f; f2 = f * f; f3 = f2 * f
    return (g * g * g * T[p, i - 1] + (3 * f3 - 6 * f2 + 4) * T[p, i] + (-3 * f3 + 3 * f2 + 3 * f + 1) * T[p, i + 1] + f3 * T[p, i + 2]) / 6.

# ------------------------------------------------------------------ SDF operators (cubic smooth min/max are C2)
@njit(inline='always')
def smax(a, b, k):
    h = k - abs(a - b)
    if h <= 0: return a if a > b else b
    h /= k; return (a if a > b else b) + h * h * h * k / 6.
@njit(inline='always')
def smin(a, b, k):
    h = k - abs(a - b)
    if h <= 0: return a if a < b else b
    h /= k; return (a if a < b else b) - h * h * h * k / 6.
@njit(inline='always')
def sabs(x, e): return math.sqrt(x * x + e * e) - e
@njit(inline='always')
def sst(a, b, x):
    t = (x - a) / (b - a)
    t = 0. if t < 0 else (1. if t > 1 else t)
    return t * t * t * (t * (6 * t - 15) + 10)
@njit(inline='always')
def mix(a, b, t): return a + (b - a) * t
@njit(inline='always')
def clamp(x, a, b): return a if x < a else (b if x > b else x)
@njit(inline='always')
def capsule(x, y, z, ax, ay, az, bx, by, bz, ra, rb):
    px, py, pz = x - ax, y - ay, z - az; dx, dy, dz = bx - ax, by - ay, bz - az
    t = clamp((px * dx + py * dy + pz * dz) / (dx * dx + dy * dy + dz * dz), 0., 1.)
    return math.sqrt((px - t * dx) ** 2 + (py - t * dy) ** 2 + (pz - t * dz) ** 2) - (ra + (rb - ra) * t)
@njit(inline='always')
def ellipsoid(x, y, z, a, b, c):
    k0 = math.sqrt((x / a) ** 2 + (y / b) ** 2 + (z / c) ** 2); k1 = math.sqrt((x / (a * a)) ** 2 + (y / (b * b)) ** 2 + (z / (c * c)) ** 2)
    return k0 * (k0 - 1.) / k1 if k1 > 1e-9 else -min(a, b, c)
@njit(inline='always')
def rbox(x, y, z, a, b, c, r):
    qx, qy, qz = abs(x) - a + r, abs(y) - b + r, abs(z) - c + r
    ox, oy, oz = max(qx, 0.), max(qy, 0.), max(qz, 0.)
    return math.sqrt(ox * ox + oy * oy + oz * oz) + min(max(qx, max(qy, qz)), 0.) - r

def vec(f):
    """Compile an SDF f(x,y,z,T) into fast point and block evaluators."""
    @njit(parallel=True, fastmath=False)
    def pts(P, T):
        o = np.empty(P.shape[0])
        for i in prange(P.shape[0]): o[i] = f(P[i, 0], P[i, 1], P[i, 2], T)
        return o
    @njit(parallel=True)
    def blocks(lo, h, B, blk, T):
        m = blk.shape[0]; S = np.empty((m, B + 1, B + 1, B + 1), np.float32)
        for b in prange(m):
            for i in range(B + 1):
                x = lo[0] + (blk[b, 0] * B + i) * h
                for j in range(B + 1):
                    y = lo[1] + (blk[b, 1] * B + j) * h
                    for k in range(B + 1): S[b, i, j, k] = f(x, y, lo[2] + (blk[b, 2] * B + k) * h, T)
        return S
    pts.blocks = blocks
    class V: pass
    v = V(); v.pts = pts; v.blocks = blocks; return v

def grad(F, T, P, e=3e-4):
    n = len(P); Q = np.repeat(P[None], 6, 0)
    for a in range(3): Q[2 * a, :, a] += e; Q[2 * a + 1, :, a] -= e
    d = F.pts(Q.reshape(-1, 3), T).reshape(6, n)
    return np.stack([d[0] - d[1], d[2] - d[3], d[4] - d[5]], 1) / (2 * e)

def project(F, T, P, h, it=4):
    P = P.copy(); Q = P.copy()
    for _ in range(it):
        d = F.pts(P, T); g = grad(F, T, P); s = d / np.maximum((g * g).sum(1), .05)
        P = P - g * np.clip(s, -h, h)[:, None]
        o = P - Q; l = np.linalg.norm(o, axis=1); c = np.minimum(1, 1.2 * h / np.maximum(l, 1e-12)); P = Q + o * c[:, None]
    return P

@njit(parallel=True, cache=True)
def _count(S):
    m = S.shape[0]; B = S.shape[1] - 1; nv = np.zeros(m, np.int64); nq = np.zeros(m, np.int64)
    for b in prange(m):
        s = S[b]; c = 0; q = 0
        for i in range(B):
            for j in range(B):
                for k in range(B):
                    a = s[i, j, k] < 0; n = 0
                    for t in range(8):
                        if s[i + (t & 1), j + ((t >> 1) & 1), k + (t >> 2)] < 0: n += 1
                    if 0 < n < 8: c += 1
                    if (s[i + 1, j, k] < 0) != a: q += 1
                    if (s[i, j + 1, k] < 0) != a: q += 1
                    if (s[i, j, k + 1] < 0) != a: q += 1
        nv[b] = c; nq[b] = q
    return nv, nq

@njit(parallel=True, cache=True)
def _fill(S, blk, dims, lo, h, ov, oq):
    m = S.shape[0]; B = S.shape[1] - 1; NY, NX_ = dims[1], dims[2]
    V = np.empty((ov[-1], 3)); I = np.empty(ov[-1], np.int64); Q = np.empty((oq[-1], 4), np.int64)
    for b in prange(m):
        s = S[b]; c = ov[b]; q = oq[b]
        for i in range(B):
            gi = blk[b, 0] * B + i
            for j in range(B):
                gj = blk[b, 1] * B + j
                for k in range(B):
                    gk = blk[b, 2] * B + k; a = s[i, j, k] < 0; n = 0
                    for t in range(8):
                        if s[i + (t & 1), j + ((t >> 1) & 1), k + (t >> 2)] < 0: n += 1
                    cid = (gi * NY + gj) * NX_ + gk
                    if 0 < n < 8:
                        px = 0.; py = 0.; pz = 0.; w = 0
                        for u in range(2):
                            for v in range(2):
                                p0 = s[i, j + u, k + v]; p1 = s[i + 1, j + u, k + v]
                                if (p0 < 0) != (p1 < 0): px += p0 / (p0 - p1); py += u; pz += v; w += 1
                                p0 = s[i + u, j, k + v]; p1 = s[i + u, j + 1, k + v]
                                if (p0 < 0) != (p1 < 0): py += p0 / (p0 - p1); px += u; pz += v; w += 1
                                p0 = s[i + u, j + v, k]; p1 = s[i + u, j + v, k + 1]
                                if (p0 < 0) != (p1 < 0): pz += p0 / (p0 - p1); px += u; py += v; w += 1
                        V[c, 0] = lo[0] + (gi + px / w) * h; V[c, 1] = lo[1] + (gj + py / w) * h; V[c, 2] = lo[2] + (gk + pz / w) * h; I[c] = cid; c += 1
                    X = NY * NX_; Y = NX_
                    for e in range(3):
                        o = (s[i + 1, j, k] if e == 0 else (s[i, j + 1, k] if e == 1 else s[i, j, k + 1])) < 0
                        if o == a: continue
                        if e == 0: q0, q1, q2, q3 = cid - Y - 1, cid - 1, cid, cid - Y
                        elif e == 1: q0, q1, q2, q3 = cid - 1 - X, cid - X, cid, cid - 1
                        else: q0, q1, q2, q3 = cid - X - Y, cid - Y, cid, cid - X
                        if a: Q[q, 0] = q0; Q[q, 1] = q1; Q[q, 2] = q2; Q[q, 3] = q3
                        else: Q[q, 0] = q3; Q[q, 1] = q2; Q[q, 2] = q1; Q[q, 3] = q0
                        q += 1
    return V, I, Q

def mesh_sdf(F, T, lo, hi, h, lip=1.8, B=16, it=4):
    """Iso-surface of F in the box, one vertex per crossed cell, vertices moved onto the exact surface."""
    lo = np.array(lo, float); hi = np.array(hi, float); H = B * h; nb = np.maximum(np.ceil((hi - lo) / H).astype(int), 1)
    g = np.stack(np.meshgrid(*[np.arange(n) for n in nb], indexing='ij'), -1).reshape(-1, 3)
    d = F.pts(lo + (g + .5) * H, T); act = g[np.abs(d) < H * math.sqrt(3) / 2 * lip].astype(np.int64)
    dims = (nb * B).astype(np.int64); Vs, Is, Qs = [], [], []
    for a in range(0, len(act), 8000):
        S = F.blocks(lo, h, B, act[a:a + 8000], T); nv, nq = _count(S); ov = np.r_[0, np.cumsum(nv)]; oq = np.r_[0, np.cumsum(nq)]
        V, I, Q = _fill(S, act[a:a + 8000], dims, lo, h, ov, oq); Vs.append(V); Is.append(I); Qs.append(Q)
    V = np.concatenate(Vs); I = np.concatenate(Is); Q = np.concatenate(Qs)
    o = np.argsort(I); V = V[o]; I = I[o]; J = np.searchsorted(I, Q); ok = (J < len(I)).all(1); J = J[ok]; Q = Q[ok]; ok = (I[J] == Q).all(1); J = J[ok]
    V = project(F, T, V, h, it)
    a = np.linalg.norm(V[J[:, 0]] - V[J[:, 2]], axis=1) <= np.linalg.norm(V[J[:, 1]] - V[J[:, 3]], axis=1)
    A = np.r_[J[a][:, [0, 1, 2]], J[a][:, [0, 2, 3]], J[~a][:, [1, 2, 3]], J[~a][:, [1, 3, 0]]]
    return compact(V, A)

def compact(V, F, *attrs):
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    u, inv = np.unique(F, return_inverse=True); r = [V[u], inv.reshape(-1, 3)] + [a[u] for a in attrs]
    return tuple(r)

# ------------------------------------------------------------------ quadric edge-collapse simplification
@njit(cache=True)
def _solve(q, p0, p1, out):
    a, b, c, d, e, f, g, h, i, j = q
    # symmetric 3x3 [[a,b,c],[b,e,f],[c,f,h]] x = -[d,g,i]
    m00 = e * h - f * f; m01 = c * f - b * h; m02 = b * f - c * e; det = a * m00 + b * m01 + c * m02
    tr = a + e + h
    if abs(det) > 1e-5 * tr * tr * tr:
        x = -(m00 * d + m01 * g + m02 * i) / det
        y = -(m01 * d + (a * h - c * c) * g + (b * c - a * f) * i) / det
        z = -(m02 * d + (b * c - a * f) * g + (a * e - b * b) * i) / det
        l = (p1[0] - p0[0]) ** 2 + (p1[1] - p0[1]) ** 2 + (p1[2] - p0[2]) ** 2
        mx, my, mz = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (p0[2] + p1[2]) / 2
        if (x - mx) ** 2 + (y - my) ** 2 + (z - mz) ** 2 < l:
            out[0] = x; out[1] = y; out[2] = z; return _qerr(q, x, y, z)
    best = 1e30
    for t in (0.5, 0., 1.):
        x = p0[0] + (p1[0] - p0[0]) * t; y = p0[1] + (p1[1] - p0[1]) * t; z = p0[2] + (p1[2] - p0[2]) * t; r = _qerr(q, x, y, z)
        if r < best * .999: best = r; out[0] = x; out[1] = y; out[2] = z
    return best
@njit(cache=True, inline='always')
def _qerr(q, x, y, z):
    return max(q[0] * x * x + 2 * q[1] * x * y + 2 * q[2] * x * z + 2 * q[3] * x + q[4] * y * y + 2 * q[5] * y * z + 2 * q[6] * y + q[7] * z * z + 2 * q[8] * z + q[9], 0.)
@njit(cache=True, inline='always')
def _addplane(q, a, b, c, d, w):
    q[0] += w * a * a; q[1] += w * a * b; q[2] += w * a * c; q[3] += w * a * d; q[4] += w * b * b; q[5] += w * b * c; q[6] += w * b * d; q[7] += w * c * c; q[8] += w * c * d; q[9] += w * d * d

@njit(cache=True)
def _qem(V, F, N, rid, imp, target, maxerr, maxlen, border_w, sym, reg):
    """Edge collapse with quadrics. Borders and edges between faces of different region id are feature curves: they are
    kept within the error, vertices only slide along them, their junctions never move."""
    nv = V.shape[0]; nf = F.shape[0]; Q = np.zeros((nv, 10)); A = np.zeros(nv)
    head = np.full(nv, -1, np.int64); tail = np.full(nv, -1, np.int64); nxt = np.full(3 * nf, -1, np.int64)
    alive = np.ones(nf, np.bool_); va = np.ones(nv, np.bool_); ver = np.zeros(nv, np.int64); fv = np.zeros(nv, np.int64)
    for f in range(nf):
        i, j, k = F[f]
        ux, uy, uz = V[j, 0] - V[i, 0], V[j, 1] - V[i, 1], V[j, 2] - V[i, 2]; wx, wy, wz = V[k, 0] - V[i, 0], V[k, 1] - V[i, 1], V[k, 2] - V[i, 2]
        nx, ny, nz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx; l = math.sqrt(nx * nx + ny * ny + nz * nz)
        if l > 1e-18:
            nx /= l; ny /= l; nz /= l; d = -(nx * V[i, 0] + ny * V[i, 1] + nz * V[i, 2]); w = l / 6
            for c in range(3): _addplane(Q[F[f, c]], nx, ny, nz, d, w * imp[f]); A[F[f, c]] += w
        for c in range(3):
            v = F[f, c]; e = 3 * f + c
            if head[v] < 0: head[v] = e
            else: nxt[tail[v]] = e
            tail[v] = e
    def feature(u, v):
        """1 = border, 2 = region boundary, 0 = plain edge"""
        cnt = 0; r = -1; dif = False; e = head[u]
        while e >= 0:
            g = e // 3
            if alive[g] and (F[g, 0] == v or F[g, 1] == v or F[g, 2] == v):
                cnt += 1
                if r < 0: r = rid[g]
                elif rid[g] != r: dif = True
            e = nxt[e]
        return 1 if cnt == 1 else (2 if dif else 0)
    mark = np.zeros(nv, np.int64); stamp = 0
    for f in range(nf):
        for c in range(3):
            u, v = F[f, c], F[f, (c + 1) % 3]; ft = feature(u, v)
            if ft:
                if ft == 1: fv[u] += 2; fv[v] += 2
                else: fv[u] += 1; fv[v] += 1          # seen from both faces
                i, j, k = F[f]; ex, ey, ez = V[v, 0] - V[u, 0], V[v, 1] - V[u, 1], V[v, 2] - V[u, 2]; L2 = ex * ex + ey * ey + ez * ez
                ux, uy, uz = V[j, 0] - V[i, 0], V[j, 1] - V[i, 1], V[j, 2] - V[i, 2]; wx, wy, wz = V[k, 0] - V[i, 0], V[k, 1] - V[i, 1], V[k, 2] - V[i, 2]
                nx, ny, nz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
                px, py, pz = ey * nz - ez * ny, ez * nx - ex * nz, ex * ny - ey * nx; l = math.sqrt(px * px + py * py + pz * pz)
                if l > 1e-18:
                    px /= l; py /= l; pz /= l; d = -(px * V[u, 0] + py * V[u, 1] + pz * V[u, 2])
                    _addplane(Q[u], px, py, pz, d, L2 * border_w); _addplane(Q[v], px, py, pz, d, L2 * border_w)
    heap = [(0., 0, 0, 0, 0)]; heap.pop(); out = np.zeros(3); q = np.zeros(10)          # fv: 0 inside, 4 on a curve, else a junction
    def cost(u, v):
        for t in range(10): q[t] = Q[u, t] + Q[v, t]
        e = _solve(q, V[u], V[v], out); l2 = (V[u, 0] - V[v, 0]) ** 2 + (V[u, 1] - V[v, 1]) ** 2 + (V[u, 2] - V[v, 2]) ** 2
        nd = 1. - (N[u, 0] * N[v, 0] + N[u, 1] * N[v, 1] + N[u, 2] * N[v, 2])
        return e / max(A[u] + A[v], 1e-18) + reg * l2 * (1. + 60. * nd)
    for f in range(nf):
        for c in range(3):
            u, v = F[f, c], F[f, (c + 1) % 3]
            if u < v or (fv[u] and fv[v]): heap.append((cost(u, v), u, v, 0, 0))
    heapq.heapify(heap); left = nf; me2 = maxerr * maxerr
    while heap and left > target:
        cst, u, v, a, b = heapq.heappop(heap)
        if not (va[u] and va[v]) or ver[u] != a or ver[v] != b: continue
        for t in range(10): q[t] = Q[u, t] + Q[v, t]
        ar = max(A[u] + A[v], 1e-18); err = _solve(q, V[u], V[v], out) / ar
        if err > me2: continue
        x, y, z = out[0], out[1], out[2]; both_ = fv[u] > 0 and fv[v] > 0; fix = -1
        if both_:
            if feature(u, v) == 0: continue
            ju, jv = fv[u] != 4, fv[v] != 4
            if ju and jv: continue
            if ju: fix = u
            elif jv: fix = v
        elif fv[u]: fix = u
        elif fv[v]: fix = v
        if fix >= 0:
            x, y, z = V[fix, 0], V[fix, 1], V[fix, 2]
            if _qerr(q, x, y, z) / ar > me2: continue
        elif both_ and sym and abs(V[u, 0]) < 1e-6 and abs(V[v, 0]) < 1e-6: x = 0.
        # link condition
        stamp += 1; e = head[u]
        while e >= 0:
            g = e // 3
            if alive[g]:
                for c in range(3): mark[F[g, c]] = stamp
            e = nxt[e]
        common = 0; shared = 0; stamp += 1; e = head[v]; bad = False
        while e >= 0:
            g = e // 3
            if alive[g]:
                has = F[g, 0] == u or F[g, 1] == u or F[g, 2] == u
                if has: shared += 1
                for c in range(3):
                    w = F[g, c]
                    if w != u and w != v and mark[w] == stamp - 1:
                        common += 1; mark[w] = stamp
                        if both_ and fv[w] and feature(u, w) and feature(v, w): bad = True
            e = nxt[e]
        if bad or common != shared or shared == 0: continue
        # flips, slivers, long edges
        for s in range(2):
            m = u if s == 0 else v; o = v if s == 0 else u; e = head[m]
            while e >= 0 and not bad:
                g = e // 3; c = e % 3
                if alive[g] and F[g, 0] != o and F[g, 1] != o and F[g, 2] != o:
                    p = F[g, (c + 1) % 3]; r = F[g, (c + 2) % 3]
                    ax, ay, az = V[p, 0] - x, V[p, 1] - y, V[p, 2] - z; bx, by, bz = V[r, 0] - x, V[r, 1] - y, V[r, 2] - z
                    nx, ny, nz = ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx; l = math.sqrt(nx * nx + ny * ny + nz * nz)
                    cx, cy, cz = V[p, 0] - V[m, 0], V[p, 1] - V[m, 1], V[p, 2] - V[m, 2]; dx, dy, dz = V[r, 0] - V[m, 0], V[r, 1] - V[m, 1], V[r, 2] - V[m, 2]
                    ox, oy, oz = cy * dz - cz * dy, cz * dx - cx * dz, cx * dy - cy * dx; ol = math.sqrt(ox * ox + oy * oy + oz * oz)
                    la = ax * ax + ay * ay + az * az; lb = bx * bx + by * by + bz * bz; lc = (V[p, 0] - V[r, 0]) ** 2 + (V[p, 1] - V[r, 1]) ** 2 + (V[p, 2] - V[r, 2]) ** 2; lm = max(la, lb, lc)
                    if nx * ox + ny * oy + nz * oz < .5 * l * ol and ol > 1e-3 * lm: bad = True
                    elif l < .06 * lm and l < .9 * ol: bad = True
                    elif max(la, lb) > maxlen * maxlen: bad = True
                    elif nx * (N[p, 0] + N[r, 0]) + ny * (N[p, 1] + N[r, 1]) + nz * (N[p, 2] + N[r, 2]) < 0: bad = True
                e = nxt[e]
            if bad: break
        if bad: continue
        # collapse v into u
        wn = A[u] / ar if fix < 0 else (1. if fix == u else 0.)
        nx = N[u, 0] * wn + N[v, 0] * (1 - wn); ny = N[u, 1] * wn + N[v, 1] * (1 - wn); nz = N[u, 2] * wn + N[v, 2] * (1 - wn); l = math.sqrt(nx * nx + ny * ny + nz * nz)
        if l > 1e-9: N[u, 0] = nx / l; N[u, 1] = ny / l; N[u, 2] = nz / l
        V[u, 0] = x; V[u, 1] = y; V[u, 2] = z; fv[u] = max(fv[u], fv[v]) if not (both_ and fix >= 0) else fv[fix]
        for t in range(10): Q[u, t] += Q[v, t]
        A[u] += A[v]; e = head[v]
        while e >= 0:
            g = e // 3
            if alive[g]:
                if F[g, 0] == u or F[g, 1] == u or F[g, 2] == u: alive[g] = False; left -= 1
                else: F[g, e % 3] = u
            e = nxt[e]
        nxt[tail[u]] = head[v]; tail[u] = tail[v]; va[v] = False; ver[u] += 1
        # drop dead corners and refresh the edges around u
        e = head[u]; prev = -1
        while e >= 0:
            if not alive[e // 3]:
                if prev < 0: head[u] = nxt[e]
                else: nxt[prev] = nxt[e]
            else: prev = e
            e = nxt[e]
        tail[u] = prev; stamp += 1; e = head[u]
        while e >= 0:
            g = e // 3
            for c in range(3):
                w = F[g, c]
                if w != u and mark[w] != stamp: mark[w] = stamp; heapq.heappush(heap, (cost(u, w), u, w, ver[u], ver[w]))
            e = nxt[e]
    return V, F[alive], N, rid[alive]

def simplify(V, F, N, target=0, maxerr=1.5e-4, maxlen=.06, border_w=100., sym=True, reg=2e-6, rid=None, imp=None):
    """Returns vertices, faces (and normals, region ids when rid is given). imp: per face weight of the squared error (4 = half the tolerance)."""
    R = np.zeros(len(F), np.int64) if rid is None else np.asarray(rid, np.int64).copy(); I = np.ones(len(F)) if imp is None else np.asarray(imp, float)
    V, F, N, R = _qem(V.copy(), F.astype(np.int64).copy(), N.copy(), R, I, int(target), maxerr, maxlen, border_w, sym, reg); u, inv = np.unique(F, return_inverse=True); F = inv.reshape(-1, 3)
    return (V[u], F) if rid is None else (V[u], F, N[u], R)

def decimate(m, err=1e-4, maxlen=.12, reg=2e-6, border_w=100.):
    """Simplify a mesh whose attributes are recomputable or constant; seams (duplicated vertices) are kept as borders."""
    K = np.concatenate([np.round(m.v / 2e-6), np.round(m.n * 300)], 1).astype(np.int64); _, i, inv = np.unique(K, axis=0, return_index=True, return_inverse=True); f = inv.ravel()[m.f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    V, F, N, _ = simplify(m.v[i], f, m.n[i], 0, err, maxlen, border_w, False, reg, np.zeros(len(f), np.int64), None); return settle(Mesh(V, F, N), err)

# ------------------------------------------------------------------ mesh container
class Mesh:
    """Triangle soup with per-vertex attributes. at = dict name -> (n,k) array."""
    def __init__(s, v, f, n=None, **at):
        s.v = np.asarray(v, float); s.f = np.asarray(f, np.int64).reshape(-1, 3); s.n = vnormals(s.v, s.f) if n is None else np.asarray(n, float); s.at = {}; s.fa = {}
        for k, a in at.items(): s.set(k, a)
    def set(s, k, a):
        a = np.asarray(a, float)
        if a.ndim == 0: a = np.full((len(s.v), 1), float(a))
        elif a.ndim == 1: a = np.tile(a, (len(s.v), 1)) if len(a) != len(s.v) or len(a) <= 4 else a[:, None]
        s.at[k] = a; return s
    def copy(s): m = Mesh(s.v.copy(), s.f.copy(), s.n.copy()); m.at = {k: a.copy() for k, a in s.at.items()}; m.fa = {k: a.copy() for k, a in s.fa.items()}; return m
    def pick(s, faces): m = s.copy(); m.f = s.f[faces]; m.fa = {k: a[faces] for k, a in s.fa.items()}; return m.trim()
    def trim(s):
        u, inv = np.unique(s.f, return_inverse=True); s.v = s.v[u]; s.n = s.n[u]; s.at = {k: a[u] for k, a in s.at.items()}; s.f = inv.reshape(-1, 3); return s
    def xf(s, M):
        """4x4 transform (handles mirroring)."""
        M = np.asarray(M, float); m = s.copy(); m.v = s.v @ M[:3, :3].T + M[:3, 3]; m.n = s.n @ np.linalg.inv(M[:3, :3]); m.n /= np.maximum(np.linalg.norm(m.n, axis=1), 1e-12)[:, None]
        if np.linalg.det(M[:3, :3]) < 0: m.f = m.f[:, ::-1]
        return m
    def mirror(s): return s.xf(np.diag([-1, 1, 1, 1.]))
    def flip(s): m = s.copy(); m.f = m.f[:, ::-1]; m.n = -m.n; return m
    @property
    def tris(s): return len(s.f)

def join(ms):
    ms = [m for m in ms if m is not None and len(m.f)]
    if not ms: return None
    keys = list(dict.fromkeys(k for m in ms for k in m.at)); o = 0; fs = []
    for m in ms: fs.append(m.f + o); o += len(m.v)
    r = Mesh(np.concatenate([m.v for m in ms]), np.concatenate(fs), np.concatenate([m.n for m in ms]))
    for k in keys:
        w = max(m.at[k].shape[1] for m in ms if k in m.at); r.at[k] = np.concatenate([m.at[k] if k in m.at else np.zeros((len(m.v), w)) for m in ms])
    for k in dict.fromkeys(k for m in ms for k in m.fa): r.fa[k] = np.concatenate([m.fa.get(k, np.zeros(len(m.f), np.int64)) for m in ms])
    return r

def T4(t=(0, 0, 0), rx=0, ry=0, rz=0, s=1.):
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    R = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]) @ np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    M = np.eye(4); M[:3, :3] = R * np.asarray(s, float); M[:3, 3] = t; return M

def frame(o, x=None, y=None, z=None):
    """4x4 whose columns are an orthonormal basis built from the given axes (first given is exact)."""
    u = lambda a: np.asarray(a, float) / np.linalg.norm(a)
    if z is not None:
        z = u(z); x = u(np.cross(y, z)) if y is not None else u(np.asarray(x, float) - np.dot(x, z) * z); y = np.cross(z, x)
    else: x = u(x); z = u(np.cross(x, y)); y = np.cross(z, x)
    M = np.eye(4); M[:3, 0] = x; M[:3, 1] = y; M[:3, 2] = z; M[:3, 3] = o; return M

def vnormals(v, f):
    n = np.zeros_like(v); a = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], a)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-20)[:, None]

def settle(m, err):
    """Where a vertex normal leans away from a big face beside it (small fillets next to flat panels) follow the area-weighted
    face normals instead, so highlights stay flat. err: tolerance the mesh was simplified with."""
    a, b, c = (m.v[m.f[:, i]] for i in range(3)); fn = np.cross(b - a, c - a); ar = np.linalg.norm(fn, axis=1); u = fn / np.maximum(ar, 1e-18)[:, None]; i = m.f.ravel()
    q = np.arccos(np.clip((m.n[m.f] * u[:, None]).sum(2), -1, 1)) * np.sqrt(ar)[:, None]; t = np.zeros(len(m.v)); np.maximum.at(t, i, q.ravel()); t = np.clip((t / err - 5) / 7, 0, 1)[:, None]
    W = np.zeros_like(m.v); np.add.at(W, i, np.repeat(fn, 3, 0)); W /= np.maximum(np.linalg.norm(W, axis=1), 1e-18)[:, None]; n = m.n * (1 - t) + W * t; l = np.linalg.norm(n, axis=1); k = l > 1e-6; m.n[k] = n[k] / l[k, None]; return m

def sdf_mesh(F, T, lo, hi, h, err=1.5e-4, maxlen=.06, target=0, sym=False, lip=1.8, reg=2e-6, crease=35., it=4):
    """Full route: surface nets, projection, simplification, re-projection, field normals (split where a fillet collapsed)."""
    V, A = mesh_sdf(F, T, lo, hi, h, lip=lip, it=it)
    if sym: V, A = clip_x0(F, T, V, A)
    G = grad(F, T, V, 5e-4); G /= np.maximum(np.linalg.norm(G, axis=1), 1e-9)[:, None]
    V, A = simplify(V, A, G, target, err, maxlen, sym=sym, reg=reg)
    P = project(F, T, V, h * .5, 3); on = np.abs(V[:, 0]) < 1e-7
    if sym: P[on, 0] = 0
    # drop re-projections that would turn a face over
    a0 = np.cross(V[A[:, 1]] - V[A[:, 0]], V[A[:, 2]] - V[A[:, 0]]); a1 = np.cross(P[A[:, 1]] - P[A[:, 0]], P[A[:, 2]] - P[A[:, 0]]); bad = (a0 * a1).sum(1) < .5 * np.linalg.norm(a0, axis=1) * np.linalg.norm(a1, axis=1)
    P[np.unique(A[bad])] = V[np.unique(A[bad])]
    return settle(field_normals(F, T, P, A, sym, crease), err)

def field_normals(F, T, V, A, sym=False, crease=35., e=6e-4):
    n = grad(F, T, V, e)
    if sym: n[np.abs(V[:, 0]) < 1e-7, 0] = 0
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    fn = np.cross(V[A[:, 1]] - V[A[:, 0]], V[A[:, 2]] - V[A[:, 0]]); ar = np.linalg.norm(fn, axis=1); fn /= np.maximum(ar, 1e-20)[:, None]
    c = (n[A] * fn[:, None]).sum(2); E = np.linalg.norm(V[A] - V[np.roll(A, -1, 1)], axis=2).max(1); sharp = (c < math.cos(math.radians(crease))) & (ar / np.maximum(E, 1e-12) > 5e-4)[:, None]
    if not sharp.any(): return Mesh(V, A, n)
    # corners whose field normal disagrees with the face: use the field a little inside the face instead
    fi, ci = np.nonzero(sharp); cen = V[A].mean(1); P = V[A[fi, ci]] * .6 + cen[fi] * .4; m = grad(F, T, P, e); m /= np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]
    bad = (m * fn[fi]).sum(1) < .6; m[bad] = fn[fi][bad]
    # merge new corner normals per vertex when similar
    key = A[fi, ci]; o = np.argsort(key, kind='stable'); newV, newN = [], []; A = A.copy(); base = len(V); i = 0
    while i < len(o):
        j = i
        while j < len(o) and key[o[j]] == key[o[i]]: j += 1
        groups = []
        for t in o[i:j]:
            w = ar[fi[t]]
            for g in groups:
                if g[0] @ m[t] > .9 * np.linalg.norm(g[0]): g[0] = g[0] + m[t] * w; g[1].append(t); break
            else: groups.append([m[t] * w, [t]])
        for g in groups:
            idx = base + len(newV); newV.append(V[key[o[i]]]); newN.append(g[0] / max(np.linalg.norm(g[0]), 1e-12))
            for t in g[1]: A[fi[t], ci[t]] = idx
        i = j
    return Mesh(np.r_[V, np.array(newV)], A, np.r_[n, np.array(newN)]).trim()

def clip_x0(F, T, V, A):
    """Cut a mesh of the x>0 side exactly at x=0."""
    s = V[:, 0]; V = V.copy(); near = np.abs(s) < 2e-4; V[near, 0] = 0; s = V[:, 0]
    E = np.sort(np.r_[A[:, [0, 1]], A[:, [1, 2]], A[:, [2, 0]]], 1); cr = s[E[:, 0]] * s[E[:, 1]] < 0; U, inv = np.unique(E[cr], axis=0, return_inverse=True)
    t = s[U[:, 0]] / (s[U[:, 0]] - s[U[:, 1]]); P = V[U[:, 0]] + (V[U[:, 1]] - V[U[:, 0]]) * t[:, None]; P[:, 0] = 0
    for _ in range(3):
        d = F.pts(P, T); g = grad(F, T, P); g[:, 0] = 0; P -= g * np.clip(d / np.maximum((g * g).sum(1), .05), -.002, .002)[:, None]
    lut = {(int(a), int(b)): len(V) + i for i, (a, b) in enumerate(U)}; sg = np.sign(s); out = [A[(sg[A] >= 0).all(1) & (sg[A] > 0).any(1)]]; mixd = A[(sg[A] > 0).any(1) & (sg[A] < 0).any(1)]; add = []
    e = lambda a, b: lut[(a, b) if a < b else (b, a)]
    for a, b, c in mixd.tolist():
        for _ in range(3):
            if sg[a] > 0 and sg[b] <= 0 or (sg[a] > 0 and sg[c] > 0 and sg[b] <= 0): break
            a, b, c = b, c, a
        poly = []
        for p, q in ((a, b), (b, c), (c, a)):
            if sg[p] >= 0: poly.append(p)
            if sg[p] * sg[q] < 0: poly.append(e(p, q))
        for i in range(1, len(poly) - 1): add.append((poly[0], poly[i], poly[i + 1]))
    return compact(np.r_[V, P], np.r_[out[0], np.array(add, np.int64).reshape(-1, 3)])

# ------------------------------------------------------------------ cutting along implicit curves
def refine(m, need, maxlen):
    """Split edges longer than maxlen in faces selected by need(centroids, radius) until none is left."""
    for _ in range(12):
        c = m.v[m.f].mean(1); E = m.v[m.f] - m.v[np.roll(m.f, -1, 1)]; L = np.linalg.norm(E, axis=2); r = np.linalg.norm(m.v[m.f] - c[:, None], axis=2).max(1); sel = need(c, r) & (L.max(1) > maxlen)
        if not sel.any(): break
        k = L[sel].argmax(1); f = m.f[sel]; r_ = np.arange(len(f)); e = np.sort(np.stack([f[r_, k], f[r_, (k + 1) % 3]], 1), 1); m = split_edges(m, np.unique(e, axis=0))
    return m

def split_edges(m, U, t=None):
    """Insert a vertex on each listed edge (sorted pairs) and retriangulate the faces around it."""
    if len(U) == 0: return m
    n = len(m.v); t = np.full(len(U), .5) if t is None else t; L = lambda a: a[U[:, 0]] + (a[U[:, 1]] - a[U[:, 0]]) * t[:, None]
    r = Mesh(np.r_[m.v, L(m.v)], m.f, np.r_[m.n, L(m.n)]); r.n /= np.maximum(np.linalg.norm(r.n, axis=1), 1e-12)[:, None]; r.at = {k: np.r_[a, L(a)] for k, a in m.at.items()}
    key = U[:, 0] * (n + 1) + U[:, 1]; o = np.argsort(key); ks = key[o]
    def find(a, b):
        q = np.minimum(a, b) * (n + 1) + np.maximum(a, b); i = np.searchsorted(ks, q); i = np.minimum(i, len(ks) - 1); return np.where(ks[i] == q, n + o[i], -1)
    M = np.stack([find(m.f[:, i], m.f[:, (i + 1) % 3]) for i in range(3)], 1); c = (M >= 0).sum(1); ids = np.arange(len(m.f)); out = [m.f[c == 0]]; par = [ids[c == 0]]
    def put(sel, *t):
        for x in t: out.append(np.stack(x, 1)); par.append(ids[sel])
    for i in range(3):
        s = (c == 1) & (M[:, i] >= 0); a, b, d, e = m.f[s, i], m.f[s, (i + 1) % 3], m.f[s, (i + 2) % 3], M[s, i]; put(s, (a, e, d), (e, b, d))
        s = (c == 2) & (M[:, i] < 0); a, b, d, e1, e2 = m.f[s, i], m.f[s, (i + 1) % 3], m.f[s, (i + 2) % 3], M[s, (i + 1) % 3], M[s, (i + 2) % 3]; put(s, (e1, d, e2))
        h = np.linalg.norm(r.v[a] - r.v[e1], axis=1) < np.linalg.norm(r.v[b] - r.v[e2], axis=1); S = ids[s]
        out.extend([np.stack([a, b, e1], 1)[h], np.stack([a, e1, e2], 1)[h], np.stack([a, b, e2], 1)[~h], np.stack([b, e1, e2], 1)[~h]]); par.extend([S[h], S[h], S[~h], S[~h]])
    s = c == 3; a, b, d, x, y, z = m.f[s, 0], m.f[s, 1], m.f[s, 2], M[s, 0], M[s, 1], M[s, 2]; put(s, (a, x, z), (x, b, y), (z, y, d), (x, y, z))
    r.f = np.concatenate(out); p = np.concatenate(par); r.fa = {k: q[p] for k, q in m.fa.items()}; return r

def cut(m, fn, snap=4e-4):
    """Cut the mesh along fn(P)=0 (fn in metres, vectorised). Returns the mesh and a per-face boolean 'fn > 0'."""
    d = fn(m.v); z = np.abs(d) < snap; sg = np.sign(d); sg[z] = 0
    E = np.sort(np.r_[m.f[:, [0, 1]], m.f[:, [1, 2]], m.f[:, [2, 0]]], 1); E = E[sg[E[:, 0]] * sg[E[:, 1]] < 0]
    if len(E):
        U = np.unique(E, axis=0); a = m.v[U[:, 0]]; b = m.v[U[:, 1]]; da = d[U[:, 0]]; t0 = np.zeros(len(U)); t1 = np.ones(len(U))
        for _ in range(18):
            t = (t0 + t1) / 2; dm = fn(a + (b - a) * t[:, None]); s = dm * da > 0; t0 = np.where(s, t, t0); t1 = np.where(s, t1, t)
        k = len(m.v); m = split_edges(m, U, (t0 + t1) / 2); sg = np.r_[sg, np.zeros(len(m.v) - k)]
    return m, sg[m.f].sum(1) > 0

def split_by(m, face_key):
    """Duplicate vertices so that faces with different keys share none; returns mesh and the key per vertex."""
    k = np.unique(face_key, return_inverse=True)[1].ravel(); n = len(m.v); c = m.f + (k[:, None] * n); u, inv = np.unique(c, return_inverse=True); i = u % n
    r = Mesh(m.v[i], inv.reshape(-1, 3), m.n[i]); r.at = {q: a[i] for q, a in m.at.items()}; r.fa = {q: a.copy() for q, a in m.fa.items()}; vk = np.empty(len(u), np.int64); vk[r.f] = np.asarray(face_key)[:, None]; return r, vk

def boxuv(m):
    """Planar UVs in metres along the dominant axis of each face."""
    fn = np.abs(np.cross(m.v[m.f[:, 1]] - m.v[m.f[:, 0]], m.v[m.f[:, 2]] - m.v[m.f[:, 0]])); m, k = split_by(m, fn.argmax(1)); m.at['uv'] = np.stack([np.where(k == 0, m.v[:, 2], m.v[:, 0]), np.where(k == 1, m.v[:, 2], m.v[:, 1])], 1); return m

def weld(m, tol=1e-6):
    """Merge vertices with identical attributes."""
    K = np.concatenate([np.round(m.v / 2e-6), np.round(m.n * 4000)] + [np.round(a * 1e5) for a in m.at.values()], 1).astype(np.int64)
    _, i, inv = np.unique(K, axis=0, return_index=True, return_inverse=True); r = Mesh(m.v[i], inv.ravel()[m.f], m.n[i]); r.at = {k: a[i] for k, a in m.at.items()}
    f = r.f; k = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]); r.f = f[k]; r.fa = {n: a[k] for n, a in m.fa.items()}; return r.trim()

# ------------------------------------------------------------------ explicit builders
def grid(P, cu=False, cv=False, uv=None, flip=False, cap=(None, None)):
    """Quad grid (nu,nv,3) -> mesh with smooth normals from the parametrisation. cu/cv = closed in u/v. UVs default to arc length."""
    P = np.asarray(P, float); nu, nv = P.shape[:2]
    def d(A, ax, closed):
        if closed: return np.roll(A, -1, ax) - np.roll(A, 1, ax)
        return np.gradient(A, axis=ax)
    n = np.cross(d(P, 0, cu), d(P, 1, cv)); l = np.linalg.norm(n, axis=2, keepdims=True); n /= np.maximum(l, 1e-14)
    if cu: P = np.concatenate([P, P[:1]], 0); n = np.concatenate([n, n[:1]], 0); nu += 1
    if cv: P = np.concatenate([P, P[:, :1]], 1); n = np.concatenate([n, n[:, :1]], 1); nv += 1
    if uv is None:
        su = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]; sv = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0))]; uv = np.stack(np.meshgrid(su, sv, indexing='ij'), -1)
    i = np.arange(nu * nv).reshape(nu, nv); a, b, c, e = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel(); V = P.reshape(-1, 3)
    s = np.linalg.norm(V[a] - V[c], axis=1) <= np.linalg.norm(V[b] - V[e], axis=1)
    f = np.r_[np.stack([a, b, c], 1)[s], np.stack([a, c, e], 1)[s], np.stack([a, b, e], 1)[~s], np.stack([b, c, e], 1)[~s]]
    ar = np.linalg.norm(np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]), axis=1); f = f[ar > 1e-13]
    m = Mesh(V, f, n.reshape(-1, 3), uv=uv.reshape(-1, 2)); return (m.flip() if flip else m).trim()

def lathe(prof, seg=48, axis='x', uv=None, arc=2 * math.pi, smooth=True):
    """Revolve (radius, axial) profile, outside on the right-hand side: axial grows on outer walls, radius shrinks on front caps.
    Consecutive repeated points make a hard edge. A cap given from its centre outwards is reversed automatically."""
    prof = np.asarray(prof, float); runs = []; s = 0
    if prof[0, 0] < 1e-9 and prof[0, 1] >= prof[-1, 1]: prof = prof[::-1]
    for i in range(1, len(prof)):
        if np.allclose(prof[i], prof[i - 1]): runs.append(prof[s:i]); s = i
    runs.append(prof[s:]); a = np.linspace(0, arc, seg + 1); out = []; full = abs(arc - 2 * math.pi) < 1e-9; L = 0.
    for r in runs:
        if len(r) < 2: continue
        P = np.empty((seg + 1, len(r), 3)); P[:, :, 1] = r[None, :, 0] * np.cos(a)[:, None]; P[:, :, 2] = r[None, :, 0] * np.sin(a)[:, None]; P[:, :, 0] = r[None, :, 1]
        t = np.gradient(r, axis=0); n2 = np.stack([t[:, 1], -t[:, 0]], 1); n2 /= np.maximum(np.linalg.norm(n2, axis=1), 1e-12)[:, None]
        l = L + np.r_[0, np.cumsum(np.linalg.norm(np.diff(r, axis=0), axis=1))]; L = l[-1]
        m = grid(P, uv=np.stack(np.meshgrid(a / (2 * math.pi), l, indexing='ij'), -1))
        N = np.empty((seg + 1, len(r), 3)); N[:, :, 1] = n2[None, :, 0] * np.cos(a)[:, None]; N[:, :, 2] = n2[None, :, 0] * np.sin(a)[:, None]; N[:, :, 0] = n2[None, :, 1]
        # grid() trims unused vertices, so rebuild normals from position lookup
        g = Mesh(P.reshape(-1, 3), np.zeros((0, 3)), N.reshape(-1, 3)); i = np.arange((seg + 1) * len(r)).reshape(seg + 1, len(r)); A, B, C, D = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
        f = np.r_[np.stack([A, B, C], 1), np.stack([A, C, D], 1)]; V = g.v; fn = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]); f = f[np.linalg.norm(fn, axis=1) > 1e-13]
        g.f = f; g.at['uv'] = np.stack(np.meshgrid(a / (2 * math.pi), l, indexing='ij'), -1).reshape(-1, 2)
        fn = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]])
        if (fn * g.n[f[:, 0]]).sum() < 0: g.f = f[:, ::-1]
        out.append(g.trim())
    m = join(out)
    if axis == 'y': m = m.xf(np.array([[0, -1, 0, 0], [1, 0, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.]]))
    if axis == 'z': m = m.xf(np.array([[0, 0, -1, 0], [0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1.]]))
    return m

def smooth_path(P, n, closed=False):
    P = np.asarray(P, float); Q = np.r_[P, P[:1]] if closed else P; t = np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(Q, axis=0), axis=1), 1e-9) ** .7)]
    c = CubicSpline(t, Q, bc_type='periodic' if closed else 'natural'); u = np.linspace(0, t[-1], 4000); X = c(u); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]
    w = np.linspace(0, s[-1], n + 1 if closed else n); w = w[:-1] if closed else w; return c(np.interp(w, s, u))

def outline(pts, r=.02, step=.02, closed=True):
    """Polygon [(x, y[, radius])] -> dense outline with rounded corners (squircle-like blend for smooth reflections)."""
    n = len(pts); out = []
    for i in range(n):
        p = np.array(pts[i][:2], float); a = np.array(pts[i - 1][:2], float); b = np.array(pts[(i + 1) % n][:2], float); q = pts[i][2] if len(pts[i]) > 2 else r
        if q <= 1e-6: out.append(p[None]); continue
        u = (a - p) / np.linalg.norm(a - p); w = (b - p) / np.linalg.norm(b - p); ang = math.acos(np.clip(u @ w, -1, 1)); d = min(q / max(math.tan(ang / 2), 1e-3), .49 * np.linalg.norm(a - p), .49 * np.linalg.norm(b - p)); k = max(3, int(math.ceil((math.pi - ang) / .22)) + 1)
        t = np.linspace(0, 1, k)[:, None]; s, e = p + u * d, p + w * d; h = .5523 + .1; out.append((1 - t) ** 3 * s + 3 * (1 - t) ** 2 * t * (s + (p - s) * h) + 3 * (1 - t) * t * t * (e + (p - e) * h) + t ** 3 * e)
    P = np.concatenate(out); Q = []
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]; L = np.linalg.norm(b - a)
        if L < 1e-7: continue
        k = max(1, int(round(L / step))); Q.append(a + (b - a) * np.linspace(0, 1, k, endpoint=False)[:, None])
    return np.concatenate(Q)

def inside(poly, P):
    x, y = P[:, 0], P[:, 1]; r = np.zeros(len(P), bool); a = poly; b = np.roll(poly, -1, 0)
    for (x0, y0), (x1, y1) in zip(a, b):
        if y0 == y1: continue
        c = (y0 > y) != (y1 > y); r ^= c & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return r

def fill(poly, step, holes=()):
    """Triangulate a dense simple polygon (minus holes) with interior points at about step."""
    from scipy.spatial import Delaunay, cKDTree
    B = np.concatenate([poly, *holes]) if len(holes) else poly; ins = lambda P: inside(poly, P) & ~np.any([inside(h, P) for h in holes], 0) if len(holes) else inside(poly, P)
    lo, hi = poly.min(0), poly.max(0); nx = max(1, int((hi[0] - lo[0]) / step)); ny = max(1, int((hi[1] - lo[1]) / (step * .866)))
    g = np.array([(lo[0] + (i + .5 * (j % 2)) * step, lo[1] + (j + .5) * step * .866) for j in range(ny + 1) for i in range(nx + 2)]); g = g[ins(g)]
    if len(g): d, _ = cKDTree(B).query(g); g = g[d > .55 * step]
    P = np.r_[B, g]; f = Delaunay(P + 1e-9 * np.random.RandomState(1).randn(*P.shape)).simplices; f = f[ins(P[f].mean(1))]
    u, w = P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]]; a = u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]; f[a < 0] = f[a < 0][:, ::-1]; return P, f[np.abs(a) > 1e-12]

def plate(poly, t, surf, step=.03, edge=3, uvs=1., holes=()):
    """Thin panel: 2D outline, thickness (number or function of 2D points), surf(P2)->(n,3) mid surface. Rounded rim, optional holes."""
    ar = lambda p: .5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]); poly = np.asarray(poly, float); poly = poly if ar(poly) > 0 else poly[::-1]; holes = [h if ar(h) < 0 else h[::-1] for h in map(np.asarray, holes)]
    P, f = fill(poly, step, holes); th = t if callable(t) else (lambda Q: np.full(len(Q), t)); e = 1e-4
    def nrm(P): du = (surf(P + [e, 0]) - surf(P - [e, 0])); dv = (surf(P + [0, e]) - surf(P - [0, e])); N = np.cross(du, dv); return N / np.linalg.norm(N, axis=1)[:, None]
    N = nrm(P); M = surf(P); h = th(P)[:, None] / 2; res = [Mesh(M + N * h, f, N, uv=P * uvs), Mesh(M - N * h, f[:, ::-1], -N, uv=P * uvs)]; a = np.linspace(math.pi / 2, -math.pi / 2, edge + 1)
    for loop in [poly, *holes]:
        nb = len(loop); tan = np.roll(loop, -1, 0) - np.roll(loop, 1, 0); tan /= np.maximum(np.linalg.norm(tan, axis=1), 1e-12)[:, None]; o2 = np.stack([tan[:, 1], -tan[:, 0]], 1); Nb = nrm(loop); Mb = surf(loop); hb = th(loop)[:, None] / 2
        out = surf(loop + o2 * e) - surf(loop - o2 * e); out -= (out * Nb).sum(1)[:, None] * Nb; out /= np.linalg.norm(out, axis=1)[:, None]
        R = Mb[:, None] + Nb[:, None] * (np.sin(a)[None, :, None] * hb[:, None]) + out[:, None] * (np.cos(a)[None, :, None] * hb[:, None] * .9)
        RN = Nb[:, None] * np.sin(a)[None, :, None] + out[:, None] * np.cos(a)[None, :, None]; i = np.arange(nb * (edge + 1)).reshape(nb, edge + 1); j = np.roll(i, -1, 0); a_, b_, c_, d_ = i[:, :-1].ravel(), j[:, :-1].ravel(), j[:, 1:].ravel(), i[:, 1:].ravel()
        F_ = np.r_[np.stack([a_, d_, c_], 1), np.stack([a_, c_, b_], 1)]; V = R.reshape(-1, 3); fn = np.cross(V[F_[:, 1]] - V[F_[:, 0]], V[F_[:, 2]] - V[F_[:, 0]])
        if (fn * RN.reshape(-1, 3)[F_[:, 0]]).sum() < 0: F_ = F_[:, ::-1]
        res.append(Mesh(V, F_, RN.reshape(-1, 3), uv=np.repeat(loop, edge + 1, 0) * uvs))
    return join(res)

def foil(n=22, t=.12, camber=.10, pos=.42, te=.012, le=1.):
    """Closed aerofoil loop in (chord 0..1, thickness), rounded nose, thin rounded tail. Camber bulges to +y."""
    b = np.linspace(0, math.pi, n); x = (1 - np.cos(b)) / 2; yt = 5 * t * (.2969 * le * np.sqrt(x) - .126 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1015 * x ** 4); yt = yt - x * yt[-1] + te / 2 * np.minimum(1, x * 3)
    yc = np.where(x < pos, camber / pos ** 2 * (2 * pos * x - x * x), camber / (1 - pos) ** 2 * (1 - 2 * pos + 2 * pos * x - x * x)); dy = np.where(x < pos, 2 * camber / pos ** 2 * (pos - x), 2 * camber / (1 - pos) ** 2 * (pos - x)); a = np.arctan(dy)
    U = np.stack([x - yt * np.sin(a), yc + yt * np.cos(a)], 1); L = np.stack([x + yt * np.sin(a), yc - yt * np.cos(a)], 1); te_ = np.array([[1 + te * .35, (U[-1, 1] + L[-1, 1]) / 2]])
    return np.r_[U[::-1], L[1:], te_]   # tail (top) -> nose -> tail (bottom)

def loft(sections, uv=None, caps=(True, True), capbulge=.5, flip=None):
    """Closed sections (ns, n, 3) -> skin with rounded end caps."""
    S = np.asarray(sections, float); m = grid(S, cv=True); c = S.mean((0, 1)); out = [m]
    for e in (0, 1):
        if not caps[e]: continue
        s = S[0] if e == 0 else S[-1]; d = (S[0] - S[1]) if e == 0 else (S[-1] - S[-2]); d = d.mean(0); d /= np.linalg.norm(d); cen = s.mean(0); k = len(s)
        # cap: collapse the loop to its camber line in three rounded steps
        mid = (s + s[(k - 2 - np.arange(k)) % k]) / 2 if k % 2 == 0 else (s + s[::-1]) / 2; hw = np.linalg.norm(s - mid, axis=1).max() * capbulge; a = np.linspace(0, math.pi / 2, 4); R = np.stack([mid + (s - mid) * math.cos(t) + d * hw * math.sin(t) for t in a])
        g = grid(R if e == 1 else R[::-1], cv=True); n0 = np.concatenate([(s - mid) * 0]); out.append(g)
    m = join(out); fn = np.cross(m.v[m.f[:, 1]] - m.v[m.f[:, 0]], m.v[m.f[:, 2]] - m.v[m.f[:, 0]]); vol = (m.v[m.f].mean(1) * fn).sum()
    if (vol < 0) if flip is None else flip: m = m.flip()
    m.set('uv', m.at['uv'] if uv is None else uv); return m

def sweep(path, sec, up=(0, 1, 0), scale=None, twist=None, caps=True, seg=None):
    """Sweep a closed 2D section (n,2) along a 3D path. up fixes the section's y axis. scale (k,) or (k,2)."""
    P = np.asarray(path, float); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; up = np.asarray(up, float); up = np.tile(up, (len(P), 1)) if up.ndim == 1 else up
    x = np.cross(up, t); x /= np.maximum(np.linalg.norm(x, axis=1), 1e-9)[:, None]; y = np.cross(t, x); sc = np.ones((len(P), 2)) if scale is None else np.asarray(scale, float); sc = np.stack([sc, sc], 1) if sc.ndim == 1 else sc
    if twist is not None: c, s = np.cos(twist)[:, None], np.sin(twist)[:, None]; x, y = x * c + y * s, y * c - x * s
    sec = np.asarray(sec, float); S = P[:, None] + x[:, None] * (sec[None, :, :1] * sc[:, None, :1]) + y[:, None] * (sec[None, :, 1:] * sc[:, None, 1:]); m = grid(S, cv=True); fn = np.cross(m.v[m.f[:, 1]] - m.v[m.f[:, 0]], m.v[m.f[:, 2]] - m.v[m.f[:, 0]]); cen = P[np.abs(m.v[m.f].mean(1)[:, None] - P[None]).sum(2).argmin(1)] if len(m.f) * len(P) < 4e6 else None
    if cen is not None and ((m.v[m.f].mean(1) - cen) * fn).sum() < 0: m = m.flip()
    out = [m]
    if caps:
        for e in (0, -1):
            s = S[e]; c = s.mean(0); d = -t[0] if e == 0 else t[-1]; n = len(s); V = np.r_[s, c[None]]; f = np.stack([np.arange(n), (np.arange(n) + 1) % n, np.full(n, n)], 1); a = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]).sum(0)
            if a @ d < 0: f = f[:, ::-1]
            out.append(Mesh(V, f, np.tile(d, (n + 1, 1)), uv=np.r_[sec * sc[e], [[0, 0]]]))
    return join(out)

def ring(r, n=16, ry=None): a = np.linspace(0, 2 * math.pi, n, endpoint=False); return np.stack([np.cos(a) * r, np.sin(a) * (r if ry is None else ry)], 1)

def superring(a, b, n=24, p=2.6):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False); c, s = np.cos(t), np.sin(t); return np.stack([a * np.sign(c) * np.abs(c) ** (2 / p), b * np.sign(s) * np.abs(s) ** (2 / p)], 1)

def box(sx, sy, sz, r=.003, seg=2):
    """Rounded box centred at the origin: 6 faces, bevel strips and corners with smooth bevel normals."""
    k = seg + 1; a = np.linspace(-1, 1, 2); pts = []; h = np.array([sx, sy, sz]) / 2; r = min(r, h.min() * .98)
    g = np.r_[-np.sin(np.linspace(math.pi / 4, 0, k)), np.sin(np.linspace(0, math.pi / 4, k))]; core = np.r_[-np.ones(k), np.ones(k)]; ms = []
    for ax in range(3):
        for sg in (-1, 1):
            u, v = (ax + 1) % 3, (ax + 2) % 3; n = len(g); D = np.zeros((n, n, 3)); C = np.zeros((n, n, 3)); D[:, :, ax] = sg; D[:, :, u] = (g * math.sqrt(2) / np.sqrt(np.maximum(1e-9, 1 - 0 * g)))[:, None] * 1.; D[:, :, v] = (g * math.sqrt(2))[None]
            D[:, :, u] = np.tan(np.arcsin(np.clip(g, -.7072, .7072)))[:, None]; D[:, :, v] = np.tan(np.arcsin(np.clip(g, -.7072, .7072)))[None]
            D /= np.linalg.norm(D, axis=2, keepdims=True); C[:, :, ax] = sg * (h[ax] - r); C[:, :, u] = core[:, None] * (h[u] - r); C[:, :, v] = core[None] * (h[v] - r); P = C + D * r; m = grid(P, uv=np.stack([P[:, :, u], P[:, :, v]], -1)); i = np.arange(n * n).reshape(n, n)
            q = Mesh(P.reshape(-1, 3), np.r_[np.stack([i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel()], 1), np.stack([i[:-1, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()], 1)], D.reshape(-1, 3), uv=np.stack([P[:, :, u], P[:, :, v]], -1).reshape(-1, 2))
            if sg < 0: q.f = q.f[:, ::-1]
            ms.append(q)
    return join(ms)

# ------------------------------------------------------------------ ambient occlusion
@njit(cache=True)
def _bvh(tri):
    n = tri.shape[0]; lo = np.empty((n, 3)); hi = np.empty((n, 3)); c = np.empty((n, 3))
    for i in range(n):
        for a in range(3):
            lo[i, a] = min(tri[i, 0, a], tri[i, 1, a], tri[i, 2, a]); hi[i, a] = max(tri[i, 0, a], tri[i, 1, a], tri[i, 2, a]); c[i, a] = (lo[i, a] + hi[i, a]) / 2
    idx = np.arange(n); box_ = np.empty((2 * n, 6)); kid = np.empty((2 * n, 2), np.int64); st = [(0, n, 0)]; nn = 1
    while st:
        s, e, k = st.pop(); b0 = np.full(3, 1e9); b1 = np.full(3, -1e9); c0 = np.full(3, 1e9); c1 = np.full(3, -1e9)
        for t in range(s, e):
            i = idx[t]
            for a in range(3): b0[a] = min(b0[a], lo[i, a]); b1[a] = max(b1[a], hi[i, a]); c0[a] = min(c0[a], c[i, a]); c1[a] = max(c1[a], c[i, a])
        box_[k, :3] = b0; box_[k, 3:] = b1
        if e - s <= 4: kid[k, 0] = -s - 1; kid[k, 1] = e; continue
        ax = 0
        for a in range(3):
            if c1[a] - c0[a] > c1[ax] - c0[ax]: ax = a
        # binned SAH
        best = 1e30; bs = -1; w = c1[ax] - c0[ax]
        if w > 1e-12:
            cnt = np.zeros(12, np.int64); bb = np.empty((12, 6)); bb[:, :3] = 1e9; bb[:, 3:] = -1e9
            for t in range(s, e):
                i = idx[t]; q = min(11, int((c[i, ax] - c0[ax]) / w * 12)); cnt[q] += 1
                for a in range(3): bb[q, a] = min(bb[q, a], lo[i, a]); bb[q, a + 3] = max(bb[q, a + 3], hi[i, a])
            for q in range(1, 12):
                l0 = np.full(3, 1e9); l1 = np.full(3, -1e9); r0 = np.full(3, 1e9); r1 = np.full(3, -1e9); nl = 0; nr = 0
                for t in range(12):
                    if t < q:
                        nl += cnt[t]
                        for a in range(3): l0[a] = min(l0[a], bb[t, a]); l1[a] = max(l1[a], bb[t, a + 3])
                    else:
                        nr += cnt[t]
                        for a in range(3): r0[a] = min(r0[a], bb[t, a]); r1[a] = max(r1[a], bb[t, a + 3])
                if nl == 0 or nr == 0: continue
                dl = l1 - l0; dr = r1 - r0; cost = nl * (dl[0] * dl[1] + dl[1] * dl[2] + dl[2] * dl[0]) + nr * (dr[0] * dr[1] + dr[1] * dr[2] + dr[2] * dr[0])
                if cost < best: best = cost; bs = q
        if bs < 0: m = (s + e) // 2
        else:
            i = s; j = e - 1
            while i <= j:
                if min(11, int((c[idx[i], ax] - c0[ax]) / w * 12)) < bs: i += 1
                else: t = idx[i]; idx[i] = idx[j]; idx[j] = t; j -= 1
            m = i
        kid[k, 0] = nn; kid[k, 1] = nn + 1; st.append((s, m, nn)); st.append((m, e, nn + 1)); nn += 2
    return idx, box_[:nn], kid[:nn]

@njit(cache=True)
def _hit(o, d, tri, idx, bx, kid, tmin, tmax):
    ix, iy, iz = 1. / (d[0] if abs(d[0]) > 1e-12 else 1e-12), 1. / (d[1] if abs(d[1]) > 1e-12 else 1e-12), 1. / (d[2] if abs(d[2]) > 1e-12 else 1e-12); st = np.empty(64, np.int64); sp = 1; st[0] = 0
    while sp:
        sp -= 1; k = st[sp]; b = bx[k]
        a0 = (b[0] - o[0]) * ix; a1 = (b[3] - o[0]) * ix; t0 = min(a0, a1); t1 = max(a0, a1); a0 = (b[1] - o[1]) * iy; a1 = (b[4] - o[1]) * iy; t0 = max(t0, min(a0, a1)); t1 = min(t1, max(a0, a1)); a0 = (b[2] - o[2]) * iz; a1 = (b[5] - o[2]) * iz; t0 = max(t0, min(a0, a1)); t1 = min(t1, max(a0, a1))
        if t1 < max(t0, tmin) or t0 > tmax: continue
        if kid[k, 0] >= 0: st[sp] = kid[k, 0]; st[sp + 1] = kid[k, 1]; sp += 2; continue
        for q in range(-kid[k, 0] - 1, kid[k, 1]):
            T = tri[idx[q]]; e1x, e1y, e1z = T[1, 0] - T[0, 0], T[1, 1] - T[0, 1], T[1, 2] - T[0, 2]; e2x, e2y, e2z = T[2, 0] - T[0, 0], T[2, 1] - T[0, 1], T[2, 2] - T[0, 2]
            px, py, pz = d[1] * e2z - d[2] * e2y, d[2] * e2x - d[0] * e2z, d[0] * e2y - d[1] * e2x; det = e1x * px + e1y * py + e1z * pz
            if abs(det) < 1e-14: continue
            inv = 1. / det; sx, sy, sz = o[0] - T[0, 0], o[1] - T[0, 1], o[2] - T[0, 2]; u = (sx * px + sy * py + sz * pz) * inv
            if u < 0 or u > 1: continue
            qx, qy, qz = sy * e1z - sz * e1y, sz * e1x - sx * e1z, sx * e1y - sy * e1x; v = (d[0] * qx + d[1] * qy + d[2] * qz) * inv
            if v < 0 or u + v > 1: continue
            t = (e2x * qx + e2y * qy + e2z * qz) * inv
            if tmin < t < tmax: return True
    return False

@njit(parallel=True, cache=True)
def _ao(P, N, tri, idx, bx, kid, nr, bias, tmax, ground):
    out = np.empty(P.shape[0]); ga = 2.399963229728653
    for i in prange(P.shape[0]):
        n = N[i]; s = 1. if n[2] >= 0 else -1.; a = -1. / (s + n[2]); b = n[0] * n[1] * a; t1 = np.array([1 + s * n[0] * n[0] * a, s * b, -s * n[0]]); t2 = np.array([b, s + n[1] * n[1] * a, -n[1]]); acc = 0.; o = P[i] + n * bias; d = np.empty(3); ph = (i * .6180339887) % 1. * 6.283185
        for k in range(nr):
            u = (k + .5) / nr; r = math.sqrt(u); z = math.sqrt(1 - u); x = r * math.cos(k * ga + ph); y = r * math.sin(k * ga + ph)
            for c in range(3): d[c] = t1[c] * x + t2[c] * y + n[c] * z
            if _hit(o, d, tri, idx, bx, kid, 1e-4, tmax): continue
            if d[1] < 0 and ground:
                t = o[1] / -d[1]; gx = abs(o[0] + d[0] * t); gz = abs(o[2] + d[2] * t); e = math.sqrt(max(gx - .75, 0.) ** 2 + max(gz - 2., 0.) ** 2); acc += .08 + .92 * min(1., e / .7)
            else: acc += 1.
        out[i] = acc / nr
    return out

def ao(P, N, occluders, rays=192, bias=1.2e-3, tmax=3., ground=True):
    tri = np.concatenate([m.v[m.f] for m in occluders]); idx, bx, kid = _bvh(tri); return _ao(P, N, tri, idx, bx, kid, rays, bias, tmax, ground)
