"""Compact binary export: quantised, delta coded, byte planes, gzip. Decoded by js/car/load.js."""
import gzip, json, struct
import numpy as np
from numba import njit

@njit(cache=True)
def tipsify(F, nv, k=20):
    """Vertex-cache friendly triangle order (Sander et al.)."""
    nf = F.shape[0]; cnt = np.zeros(nv + 1, np.int64)
    for f in range(nf):
        for c in range(3): cnt[F[f, c] + 1] += 1
    off = np.cumsum(cnt); fill = off[:-1].copy(); adj = np.empty(3 * nf, np.int64); live = np.zeros(nv, np.int64)
    for f in range(nf):
        for c in range(3): v = F[f, c]; adj[fill[v]] = f; fill[v] += 1; live[v] += 1
    ts = np.zeros(nv, np.int64); done = np.zeros(nf, np.bool_); out = np.empty(nf, np.int64); n = 0; s = k + 1; cur = 0; dead = [0]; dead.pop(); v = 0
    while v >= 0:
        cand = [0]; cand.pop()
        for e in range(off[v], off[v + 1]):
            f = adj[e]
            if done[f]: continue
            done[f] = True; out[n] = f; n += 1
            for c in range(3):
                w = F[f, c]; dead.append(w); cand.append(w); live[w] -= 1
                if s - ts[w] > k: ts[w] = s; s += 1
        b = -1; m = -1
        for w in cand:
            if live[w] > 0:
                p = 0
                if s - ts[w] + 2 * live[w] <= k: p = s - ts[w]
                if p > m: m = p; b = w
        if b < 0:
            while dead:
                w = dead.pop()
                if live[w] > 0: b = w; break
            if b < 0:
                while cur < nv and live[cur] == 0: cur += 1
                b = cur if cur < nv else -1
        v = b
    return out[:n]

def oct16(n, bits=13):
    n = n / np.maximum(np.abs(n).sum(1), 1e-12)[:, None]; x, y = n[:, 0].copy(), n[:, 1].copy(); lo = n[:, 2] < 0
    sx, sy = np.where(x >= 0, 1, -1), np.where(y >= 0, 1, -1); x2, y2 = (1 - np.abs(y)) * sx, (1 - np.abs(x)) * sy; x[lo] = x2[lo]; y[lo] = y2[lo]
    m = (1 << (bits - 1)) - 1; return np.stack([np.round(x * m) + m, np.round(y * m) + m], 1).astype(np.uint16)

class Pack:
    def __init__(s): s.b = bytearray(); s.o = 0
    def _add(s, a):
        o = len(s.b); s.b += a.tobytes(); return o
    def p16(s, a):
        a = np.asarray(a).astype(np.int64); d = np.diff(a, axis=0, prepend=np.zeros((1, a.shape[1]), np.int64)); d = (d + 32768) % 65536 - 32768; z = np.where(d >= 0, 2 * d, -2 * d - 1).astype(np.uint32); r = np.concatenate([np.concatenate([(z[:, k] & 255), (z[:, k] >> 8)]) for k in range(a.shape[1])]).astype(np.uint8); return s._add(r)
    def p8(s, a):
        a = np.asarray(a).astype(np.int64); d = np.diff(a, axis=0, prepend=np.zeros((1, a.shape[1]), np.int64)) % 256; return s._add(d.T.astype(np.uint8).reshape(-1))
    def idx(s, f):
        f = f.reshape(-1).astype(np.int64); hw = np.maximum.accumulate(np.r_[-1, f])[:-1] + 1; z = (hw - f).astype(np.uint32); return s._add(np.concatenate([z & 255, (z >> 8) & 255, z >> 16]).astype(np.uint8))

def write(path, meshes, extra):
    """meshes: list of (name, Mesh). Attributes used: uv, ao, pl, ci, bone (a, b, weight of b), par (extra bytes)."""
    P = Pack(); info = []
    for name, m in meshes:
        o = tipsify(m.f, len(m.v)); f = m.f[o]; first = np.full(len(m.v), -1, np.int64); _, i = np.unique(f.reshape(-1), return_index=True); order = f.reshape(-1)[np.sort(i)]; first[order] = np.arange(len(order)); f = first[f]
        v = m.v[order]; n = m.n[order]; at = {k: a[order] for k, a in m.at.items()}; lo, hi = v.min(0), v.max(0); sc = np.maximum(hi - lo, 1e-6) / 65535
        d = dict(name=name, nv=len(v), nt=len(f), lo=[round(float(x), 6) for x in lo], sc=[float('%.8g' % x) for x in sc], pos=P.p16(np.round((v - lo) / sc)), nrm=P.p16(oct16(n)), idx=P.idx(f))
        if 'uv' in at:
            u = at['uv'][:, :2]; a, b = u.min(0), u.max(0); k = np.maximum(b - a, 1e-6) / 65535; d.update(uv=P.p16(np.round((u - a) / k)), uvlo=[float('%.7g' % x) for x in a], uvsc=[float('%.8g' % x) for x in k])
        for k in ('ao', 'pl'):
            if k in at: d[k] = P.p8(np.clip(np.round(at[k][:, :1] * 255), 0, 255))
        if 'ci' in at: d['ci'] = P.p8(at['ci'][:, :1])
        if 'bone' in at: b = at['bone']; d['bone'] = P.p8(np.stack([b[:, 0], b[:, 1], np.round(b[:, 2] * 255)], 1))
        info.append(d)
    J = json.dumps(dict(extra, meshes=info), separators=(',', ':')).encode(); J += b' ' * (-len(J) % 4); raw = struct.pack('<II', 0x52414354, len(J)) + J + bytes(P.b)
    z = gzip.compress(raw, 9, mtime=0); open(path, 'wb').write(z); return len(raw), len(z)
