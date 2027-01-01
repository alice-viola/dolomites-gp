"""Vines and apple trees stand in rows: direction, distance and place of the rows of every field are found in the measured heights and in the aerial photo (a regular pattern gives a clear peak in the spectrum) -> assets/cei/vines.bin + vines.json.
Per square of 256 m: n x (x0, z0, x1, z1) uint16 (1/128 m, from 64 m before the corner), n x (y0, y1) uint16 (1/64 m above the square's lowest), n x (kind, seed, height * 40, half width * 100) uint8. Kinds: 0 espalier, 1 pergola, 2 apple trees, 3 hedge."""
import sys, json, os, math, numpy as np; np.seterr(all='ignore'); sys.path[:0] = ['tools', 'tools/cei']; import grid, osm, bld, tex; from grid import D, X0, Z0; from scipy import ndimage as nd; from scipy.spatial import cKDTree; from PIL import Image, ImageDraw; from concurrent.futures import ProcessPoolExecutor
T = np.load(D + 'track.npz'); P = T['p']; tree = cKDTree(P); REACH = 480.; O = 'assets/cei/'; W = 128; _G = {}
def fields():
    F = []
    for e in json.load(open('raw/cei/land.json'))['elements']:
        t = e.get('tags', {}); k = t.get('landuse')
        if k in ('vineyard', 'orchard'):
            o = [osm.geom(e['geometry'])] if e['type'] == 'way' and len(e.get('geometry', [])) > 3 else [bld.xz(r) for r in bld.rings(e.get('members', []), 'outer')]; h = [bld.xz(r) for r in bld.rings(e['members'], 'inner')] if e['type'] == 'relation' else []
            for r in o:
                q = np.concatenate([a + np.linspace(0, 1, max(2, int(math.dist(a, b) // 20)), endpoint=False)[:, None] * (b - a) for a, b in zip(r, np.roll(r, -1, 0))])
                if tree.query(q)[0].min() < REACH: F.append((e['id'], k, r, [x for x in h if bld.inside(x[0], r)]))
    return F
def photo(i0, j0, h, w):
    """brightness of the photo on the 0.5 m cells i0..i0+h, j0..j0+w"""
    out = np.zeros((h, w), np.float32)
    for bi in range(i0 // 1024, (i0 + h - 1) // 1024 + 1):
        for bj in range(j0 // 1024, (j0 + w - 1) // 1024 + 1):
            f = grid.photo(bi, bj)
            if not os.path.exists(f): continue
            if (bi, bj) not in _G:
                if len(_G) > 12: _G.pop(next(iter(_G)))
                _G[bi, bj] = np.asarray(Image.open(f).convert('L').resize((1024, 1024), Image.BICUBIC)).astype(np.float32)
            a, b, c, d = max(i0, bi * 1024), min(i0 + h, bi * 1024 + 1024), max(j0, bj * 1024), min(j0 + w, bj * 1024 + 1024); out[a - i0:b - i0, c - j0:d - j0] = _G[bi, bj][a - bi * 1024:b - bi * 1024, c - bj * 1024:d - bj * 1024]
    return out
def signal(a, ok, s):
    m = ok.astype(np.float32); k = nd.gaussian_filter(m, s) + 1e-3; hp = np.where(ok, a - nd.gaussian_filter(np.where(ok, a, 0), s) / k, 0); v = np.sqrt(nd.gaussian_filter(hp * hp, 24) / (nd.gaussian_filter(m, 24) + 1e-3)) + 1e-3; return hp / v
fy, fx = np.meshgrid(np.fft.fftfreq(W, .5), np.fft.fftfreq(W, .5), indexing='ij'); fr = np.hypot(fx, fy); RING = (fr > 1 / 7.) & (fr < 1 / 1.9) & ((fy > 0) | (fy == 0) & (fx > 0)); han = np.hanning(W)[:, None] * np.hanning(W)[None]
def peak(a, b):
    p = np.zeros((W, W))
    for s in (a, b):
        q = np.abs(np.fft.fft2(s * han)) ** 2; t = q[RING].sum()
        if t > 0: p += q / t
    p = nd.uniform_filter(p, 3, mode='wrap') * RING; i, j = np.unravel_index(p.argmax(), p.shape); return fx[i, j], fy[i, j], p[i, j] / max(np.median(p[RING]), 1e-9)
def refine(X, Z, v, k, size):
    """wave vector that fits the whole piece of field best, starting from that of a 64 m window"""
    k = np.array(k); d = 1 / 64.
    if len(X) > 9000: s = np.random.default_rng(1).choice(len(X), 9000, replace=False); X, Z, v = X[s], Z[s], v[s]
    while True:
        g = np.linspace(-d, d, 7); K = np.stack(np.meshgrid(g, g, indexing='ij'), -1).reshape(-1, 2) + k; A = np.abs(np.exp(2j * np.pi * (K[:, :1] * X[None] + K[:, 1:] * Z[None])) @ v); k = K[A.argmax()]; d /= 2.6
        if d < .08 / max(size, 40): break
    c = np.exp(2j * np.pi * (k[0] * X + k[1] * Z)) @ v; return k, np.angle(c) / (2 * np.pi), abs(c) / (np.abs(v).sum() + 1e-6)
def one(f):
    id_, kind, r, holes = f; lo, hi = r.min(0) - 4, r.max(0) + 4; j0, i0 = max(0, int((lo[0] - X0) * 2)), max(0, int((lo[1] - Z0) * 2)); j1, i1 = min(grid.NX * 2, int((hi[0] - X0) * 2) + 2), min(grid.NZ * 2, int((hi[1] - Z0) * 2) + 2); h, w = i1 - i0, j1 - j0
    if h < 12 or w < 12: return []
    im = Image.new('L', (w, h)); d = ImageDraw.Draw(im); q = lambda r: [((x - X0) * 2 - j0, (z - Z0) * 2 - i0) for x, z in r]; d.polygon(q(r), fill=1); [d.polygon(q(x), fill=0) for x in holes]; M = np.asarray(im) > 0; M &= np.asarray(grid.arr('standing', np.uint8, .5)[i0:i1, j0:j1]) == 0
    A = np.asarray(grid.arr('dsm', np.uint32, .5)[i0:i1, j0:j1]).astype(np.float32); B = np.asarray(grid.arr('dtm', np.uint32, .5)[i0:i1, j0:j1]).astype(np.float32); ok = (A > 0) & (B > 0); C = np.where(ok, (A - B) / 100, 0); high = nd.binary_dilation(nd.binary_opening(C > 3.6, np.ones((4, 4))), iterations=2) if kind == 'vineyard' else nd.binary_dilation(nd.binary_opening(C > 5.5, np.ones((5, 5))), iterations=2)
    # the race road with its barriers and every hard surface stay free
    ii, jj = (np.arange(h) + i0) // 2, (np.arange(w) + j0) // 2; E = 99 - np.asarray(grid.arr('edge', np.float32, 1., 1)[ii[0]:ii[-1] + 1, jj[0]:jj[-1] + 1])[np.ix_(ii - ii[0], jj - jj[0])]; K = np.asarray(grid.arr('cls', np.uint8)[ii[0]:min(ii[-1] + 1, grid.NZ), jj[0]:jj[-1] + 1])[np.ix_(np.minimum(ii, grid.NZ - 1) - ii[0], jj - jj[0])]; nb = np.zeros((h, w), bool)
    for a, b in json.load(open(D + 'near.json')): nb[max(0, a * 1024 - i0):max(0, a * 1024 + 1024 - i0), max(0, b * 1024 - j0):max(0, b * 1024 + 1024 - j0)] = True
    hard = nb & np.isin(K, [0, 1, 2, 5, 6, 7]); free = M & ~high & ~hard & (E > 2.6); free &= nd.uniform_filter(free.astype(np.float32), 7) > .55
    if free.sum() < 400: return []
    s1 = signal(np.clip(C, 0, 3.4), M & ok & ~high, 3.); L = photo(i0, j0, h, w); s2 = -signal(L, M & (L > 0) & ~high, 4.)
    # spectrum of windows of 64 m
    WIN = []; H = 64
    for a in range(-H, h, H):
        for b in range(-H, w, H):
            m = np.zeros((W, W), bool); a0, b0, a1, b1 = max(a, 0), max(b, 0), min(a + W, h), min(b + W, w)
            if a1 <= a0 or b1 <= b0: continue
            u = np.zeros((2, W, W), np.float32); m[a0 - a:a1 - a, b0 - b:b1 - b] = M[a0:a1, b0:b1]
            if m.mean() < .16: continue
            for n, s in enumerate((s1, s2)): u[n, a0 - a:a1 - a, b0 - b:b1 - b] = s[a0:a1, b0:b1]
            x, z, g = peak(*u); WIN.append((a + H, b + H, x, z, g, m.mean()))
    if not WIN: return []
    WIN = np.array(WIN); good = WIN[:, 4] > 14; ang = np.arctan2(WIN[:, 3], WIN[:, 2]) % np.pi; lab = np.full(len(WIN), -1); dirs = []
    left = good.copy()
    while left.any() and len(dirs) < 4: # directions that many windows share
        wgt = np.where(left, np.minimum(WIN[:, 4], 80) * WIN[:, 5], 0); dd = np.abs((ang[:, None] - ang[None] + np.pi / 2) % np.pi - np.pi / 2) < .14; sc = (dd * wgt[None]).sum(1) * left; k = sc.argmax(); mem = dd[k] & left; dirs.append(k); lab[mem] = len(dirs) - 1; left &= ~mem
    out = []; yy, xx = np.nonzero(free); rng = np.random.default_rng(abs(id_) % 2 ** 31)
    if not dirs: # no pattern seen: along the longer side
        c = r - r.mean(0); u, s, vt = np.linalg.svd(c, full_matrices=False); t = vt[0]; k = np.array([-t[1], t[0]]) / 2.9; parts = [(free, k, 0., 0.)]
    else:
        g = lab >= 0; near = cKDTree(WIN[g, :2]).query(np.c_[yy, xx])[1]; l = lab[g][near]; parts = []
        for n, k0 in enumerate(dirs):
            m = np.zeros((h, w), bool); m[yy[l == n], xx[l == n]] = True
            if m.sum() < 500: continue
            # one field may have several distances between its rows: take the connected pieces one by one
            cl, nc = nd.label(nd.binary_closing(m, iterations=3)); cl = np.where(m, cl, 0)
            for c in range(1, nc + 1):
                mm = cl == c
                if mm.sum() < 300: continue
                a, b = np.nonzero(mm); X, Z = X0 + (b + j0 + .5) * .5, Z0 + (a + i0 + .5) * .5; ox, oz = X.mean(), Z.mean(); v = (s1 + s2)[a, b]; cand = np.where(lab == n)[0]; best = cand[np.argmin(np.hypot(WIN[cand, 0] - a.mean(), WIN[cand, 1] - b.mean()) - np.minimum(WIN[cand, 4], 60))]; k, ph, q = refine(X - ox, Z - oz, v, WIN[best, 2:4], max(np.ptp(X), np.ptp(Z))); parts.append((mm, k, ph + (k[0] * ox + k[1] * oz), q))
    for m, k, ph, q in parts:
        L_ = np.hypot(*k); lam = 1 / L_; u = k / L_; t = np.array([-u[1], u[0]]); a, b = np.nonzero(m); X, Z = X0 + (b + j0 + .5) * .5, Z0 + (a + i0 + .5) * .5; off = X * u[0] + Z * u[1]; al = X * t[0] + Z * t[1]; ph0 = ph if q else .3
        if kind == 'orchard': ty = 2; p95 = np.percentile(C[a, b], 97); hgt = float(np.clip(p95 + .5, 2.6, 4.0)) if p95 > 1.5 else 3.3; hw = .55
        else: ty = 1 if lam > 3.5 or lam > 2.45 and rng.random() < .6 else 0; hgt = 2.15 if ty == 1 else 1.95 + .2 * rng.random(); hw = float(np.clip(lam * .36, .7, 1.5)) if ty == 1 else .32
        for n in range(math.floor(off.min() * L_ - ph0), math.ceil(off.max() * L_ - ph0) + 1):
            o_ = (n + ph0) * lam; sel = np.abs(off - o_) < .75
            if sel.sum() < 12: continue
            s = np.arange(al[sel].min(), al[sel].max(), .5); x, z = o_ * u[0] + s * t[0], o_ * u[1] + s * t[1]; i, j = ((z - Z0) * 2).astype(int) - i0, ((x - X0) * 2).astype(int) - j0; g = (i >= 0) & (j >= 0) & (i < h) & (j < w); g[g] = m[i[g], j[g]]; g = nd.binary_closing(np.pad(g, 6), iterations=3)[6:-6]; e = np.flatnonzero(np.diff(np.r_[0, g.view(np.int8), 0]))
            for s0, s1_ in zip(e[::2], e[1::2]):
                a0, a1 = s[s0] + .3, s[s1_ - 1] - .3; Lr = a1 - a0
                if Lr < 5: continue
                N = max(1, int(round(Lr / 15.))); c = np.linspace(a0, a1, N + 1); out.append((ty, hgt, hw, np.c_[o_ * u[0] + c * t[0], o_ * u[1] + c * t[1]]))
    return out
def hedges():
    out = []
    for e in json.load(open('raw/cei/land.json'))['elements']:
        if e.get('tags', {}).get('barrier') != 'hedge' or e['type'] != 'way' or len(e.get('geometry', [])) < 2: continue
        q = osm.geom(e['geometry']); d = tree.query(q)[0]
        if d.min() > 220: continue
        for a, b in zip(q[:-1], q[1:]):
            L = math.dist(a, b)
            if L < 1.2: continue
            N = max(1, round(L / 14)); c = np.linspace(0, 1, N + 1)[:, None]; out.append((3, 1.7, .42, a + (b - a) * c))
    return out
def main():
    F = fields(); F.sort(key=lambda f: (int(f[2][:, 1].mean() // 1024), f[2][:, 0].mean())); print(len(F), 'fields'); import city; city.bc.GS = grid.arr('gs', np.float32, 1., 1); city.bc.MID = np.load(D + 'mid.npz')['h']; E = grid.arr('edge', np.float32, 1., 1)
    with ProcessPoolExecutor(int(os.environ.get('JOBS', 8))) as ex: R = [q for r in ex.map(one, F, chunksize=8) for q in r]
    R += hedges(); tiles = {}; rng = np.random.default_rng(3); tot = np.zeros(4); used = []
    for ty, h, hw, q in R:
        d = tree.query(q)[0]; y = [city.ground(*p) for p in q]
        for k in range(len(q) - 1):
            if min(d[k], d[k + 1]) > REACH: continue
            a, b = q[k], q[k + 1]; m = (a + b) / 2
            if ty == 1: # a pergola never hangs over the barrier
                v = np.stack([a, m, b]); u = tree.query(v)[1]; o = ((v - P[u]) * T['nr'][u]).sum(1)
                if (np.abs(o) - np.where(o < 0, T['bl'][u], T['br'][u])).min() < hw + .1: continue
            if ty == 3: # a hedge never stands in the road
                i, j = np.round(np.stack([a, m, b])[:, 1] - Z0).astype(int), np.round(np.stack([a, m, b])[:, 0] - X0).astype(int)
                if (99 - E[i, j]).min() < 1.3: continue
            t = (int((m[0] + 2048) // 256), int((m[1] + 2560) // 256)); tiles.setdefault(t, []).append((*a, *b, y[k], y[k + 1], ty, int(rng.integers(256)), h * rng.uniform(.95, 1.05), hw)); tot[ty] += math.dist(a, b)
    buf = bytearray(); meta = []; n = 0
    for (i, j), L in sorted(tiles.items()):
        A = np.array(L); x0, z0 = i * 256 - 2048 - 64, j * 256 - 2560 - 64; y0 = math.floor(A[:, 4:6].min() - .5); o = len(buf); buf += np.round((A[:, :4] - [x0, z0, x0, z0]) * 128).clip(0, 65535).astype('<u2').tobytes() + np.round((A[:, 4:6] - y0) * 64).clip(0, 65535).astype('<u2').tobytes() + np.c_[A[:, 6], A[:, 7], A[:, 8] * 40, A[:, 9] * 100].round().clip(0, 255).astype(np.uint8).tobytes(); meta.append([i, j, o, len(A), y0, round(float(A[:, 4:6].max() + 4), 1)]); n += len(A)
    open(O + 'vines.bin', 'wb').write(buf); json.dump(dict(n=n, tiles=meta), open(O + 'vines.json', 'w'), separators=(',', ':')); print(n, 'pieces of rows,', len(meta), 'squares, km of espalier, pergola, apple trees, hedge', (tot / 1000).round(1), 'MB', round(len(buf) / 1e6, 2))
    import pickle; pickle.dump(R, open(D + 'rows.pkl', 'wb'))
if __name__ == '__main__': main()
