"""Ground of the strip, 1 m nodes, fitted to the road -> data/garda/{gnd,gs,edge}.dat (metres above Y0; edge holds 99 - distance to the barrier), retain.npz, hole.npz, near.json; mesh -> assets/garda/terrain.bin/json. Same method as build_ground.py and build_mesh.py of the lap."""
import sys, json, os, numpy as np; sys.path[:0] = ['tools', 'tools/garda']; import grid; from grid import X0, Z0, NX, NZ, D; from scipy import ndimage as nd; from scipy.spatial import cKDTree; from concurrent.futures import ProcessPoolExecutor
Y0 = 65.; T = np.load(D + 'track.npz'); p, nr, t_, y, cf, bl, br = [T[k] for k in ('p', 'nr', 't', 'y', 'cf', 'bl', 'br')]; n = len(p); meta = json.load(open('assets/garda/track.json'))
def dem():
    import far, glob, re, imagecodecs
    F = glob.glob('raw/garda/far/dem/14_*'); K = [tuple(map(int, re.findall(r'14_(\d+)_(\d+)\.', f)[0])) for f in F]; x0, y0 = min(k[0] for k in K), min(k[1] for k in K); O = np.full(((max(k[1] for k in K) - y0 + 1) * 512, (max(k[0] for k in K) - x0 + 1) * 512), np.nan, np.float32)
    for f, (a, b) in zip(F, K): im = imagecodecs.imread(f)[..., :3].astype(np.float32); O[(b - y0) * 512:(b - y0 + 1) * 512, (a - x0) * 512:(a - x0 + 1) * 512] = im[..., 0] * 256 + im[..., 1] + im[..., 2] / 256 - 32768
    return (O, x0, y0, 512, 14)
_G = {}
def prep(a):
    (bi, bj), bias = a; import far
    if 'm' not in _G: _G['m'] = dem()
    i0, j0, m = bi * 512, bj * 512, 90; A = grid.arr('dtm', np.uint16, .5); r0, r1, c0, c1 = i0 - m, i0 + 513 + m, j0 - m, j0 + 513 + m; q = np.full((2 * (r1 - r0), 2 * (c1 - c0)), np.nan, np.float32); u0, u1, w0, w1 = max(0, 2 * r0 - 1), min(A.shape[0], 2 * r1 - 1), max(0, 2 * c0 - 1), min(A.shape[1], 2 * c1 - 1); q[u0 - 2 * r0 + 1:u1 - 2 * r0 + 1, w0 - 2 * c0 + 1:w1 - 2 * c0 + 1] = A[u0:u1, w0:w1]; q[q < 5000] = np.nan
    c = np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, :-1], q[1:, 1:]])[:, ::2, ::2] / 100; ok = np.isfinite(c); H = np.where(ok, c, 0).sum(0) / np.maximum(ok.sum(0), 1); v = ok.any(0); gx, gz = np.meshgrid(np.arange(c0, c1) + X0, np.arange(r0, r1) + Z0)
    if not v.all():
        F = far.sample(_G['m'], gx[::4, ::4], gz[::4, ::4]).astype(np.float32); F = nd.zoom(F, (H.shape[0] / F.shape[0], H.shape[1] / F.shape[1]), order=1)[:H.shape[0], :H.shape[1]] + bias
        if v.any(): d, ix = nd.distance_transform_edt(~v, return_indices=True); e = nd.gaussian_filter(np.nan_to_num((H - F)[tuple(ix)]), 6); H = np.where(v, H, F + e * np.exp(-d / 40))
        else: H = F
    G = grid.arr('gnd', np.float32, 1., 1); s = np.s_[i0 - r0:i0 - r0 + 513, j0 - c0:j0 - c0 + 513]; w = np.asarray(grid.arr('lake', np.uint8, 1., 1)[i0:i0 + 513, j0:j0 + 513]) / 4.; Q = H[s]; Q = np.where(w > 0, 64.9 - np.clip(.12 + .33 * w, 0, 12), np.maximum(Q, 65.05)); G[i0:i0 + 513, j0:j0 + 513] = Q - Y0; return float(v[s].mean())
def smooth(b):
    i0, j0, m = b[0] * 512, b[1] * 512, 16; r0, c0 = max(0, i0 - m), max(0, j0 - m); G = grid.arr('gnd', np.float32, 1., 1)[r0:i0 + 513 + m, c0:j0 + 513 + m]; E = 99 - grid.arr('edge', np.float32, 1., 1)[r0:i0 + 513 + m, c0:j0 + 513 + m]; DT = grid.arr('dist', np.float32, 1., 1)[r0:i0 + 513 + m, c0:j0 + 513 + m]
    ok = G != 0; S = nd.gaussian_filter(np.where(ok, G, 0), 1.6) / np.maximum(nd.gaussian_filter(ok.astype(np.float32), 1.6), 1e-3); w = np.clip((DT - 30) / 60, 0, 1); w[E < 14] = 0; q = G * (1 - w) + S * w
    # cliffs: the scan has one height per square metre, so the edge of a wall jumps from cell to cell and leaves grooves as high as the wall. Smoothed behind the barrier, not beside it
    gy, gx = np.gradient(np.where(ok, G, 0)); gs_ = np.hypot(gx, gy); c = np.clip((gs_ - 1.) / 1.2, 0, 1); hs = np.asarray(grid.arr('standing', np.uint8, .5)[r0 * 2:(r0 + G.shape[0]) * 2:2, c0 * 2:(c0 + G.shape[1]) * 2:2]) > 0; hs = nd.binary_dilation(np.pad(hs, ((0, G.shape[0] - hs.shape[0]), (0, G.shape[1] - hs.shape[1])), mode='edge'), iterations=4); c = nd.gaussian_filter(np.where(hs, c, np.maximum(c, np.clip((gs_ - .55) / .6, 0, 1))), 1.2); # small ridges on the slopes too, not at the houses
    away = np.clip((E - 1.4) / 1.6, 0, 1); fb = np.ones(G.shape, np.float32); yb = 1e4
    for a, b_, k in meta['structures']: # the last metres before a tunnel: the front stands 4 m before the rock and the game cuts the tube free, so the rock may be smoothed there too
        if k != 'tunnel': continue
        for i, sg in ((a, -1), (b_, 1)):
            u, v = p[i, 1] - Z0 - r0, p[i, 0] - X0 - c0
            if i < 2 or not (-20 < u < G.shape[0] + 20 and -20 < v < G.shape[1] + 20): continue
            R, C = np.ogrid[:G.shape[0], :G.shape[1]]; dx, dz = C - v, R - u; al = (dx * t_[i, 0] + dz * t_[i, 1]) * sg; dd = dx * nr[i, 0] + dz * nr[i, 1]; away = np.maximum(away, np.clip((4.4 - al) / 3, 0, 1) * (al > -14) * np.clip((np.where(dd < 0, bl[i], br[i]) + 5 - np.abs(dd)) / 2, 0, 1))
    for a, b_, k in meta['structures']: # bridges: the ground below stays as measured
        if k != 'bridge': continue
        q0 = p[a:b_ + 1:2] - [X0 + c0, Z0 + r0]; q0 = q0[(q0 > -12).all(1) & (q0[:, 1] < G.shape[0] + 12) & (q0[:, 0] < G.shape[1] + 12)]
        if len(q0): yb = float(T['y'][a:b_ + 1].max()); R, C = np.mgrid[:G.shape[0], :G.shape[1]]; m_ = np.ones(G.shape, bool); i_ = np.round(q0).astype(int); ok_ = (i_ >= 0).all(1) & (i_[:, 1] < G.shape[0]) & (i_[:, 0] < G.shape[1]); m_[i_[ok_][:, 1], i_[ok_][:, 0]] = False; fb *= np.clip((nd.distance_transform_edt(m_) - 9) / 3, 0, 1).astype(np.float32) if ok_.any() else 1
    c = np.clip(c * 1.6, 0, 1) * away * fb; hi = np.clip((nd.maximum_filter(G, 5) - nd.minimum_filter(G, 5) - 10) / 14, 0, 1); hi = nd.gaussian_filter(hi, 2.); S3 = nd.gaussian_filter(np.where(ok, G, 0), 2.6) / np.maximum(nd.gaussian_filter(ok.astype(np.float32), 2.6), 1e-3); q = q * (1 - c) + (S * (1 - hi) + S3 * hi) * c
    # a tall wall right behind the barrier leans back 1 m in 3.5: that only takes rock away from the road, and gives the wall enough width for clean triangles
    W = nd.gaussian_filter(nd.maximum_filter(np.clip((nd.maximum_filter(G, 5) - nd.minimum_filter(G, 5) - 5) / 3, 0, 1) * ~hs, 5), 1.5) * np.maximum(fb, np.clip((G - yb - 1) / 3, 0, 1)) * np.clip((16 - E) / 4, 0, 1); W = np.clip(W * 3, 0, 1)
    if W.max() > .01:
        u, v = np.mgrid[-8:9, -8:9]; V = nd.grey_erosion(np.where(ok, q, 1e4), structure=-3.5 * np.hypot(u, v), mode='nearest'); V = np.where(ok, V, 0); V = V + (nd.gaussian_filter(V, 1.1) - V) * np.clip((E - 1.2) / 1.2, 0, 1) * (nd.minimum_filter(ok, 5)); q = q * (1 - W) + np.minimum(V, q + .3) * W
        # its foot follows the barrier, not the cells of the grid; not on top of the tunnels
        k_ = np.flatnonzero(((W > .01) & (E < 14)).ravel())
        if len(k_): R, C = np.unravel_index(k_, G.shape); kk = cKDTree(p).query(np.c_[C + c0 + X0, R + r0 + Z0])[1]; yr = y[kk]; tn = np.min([np.maximum(a - kk, kk - b_) for a, b_, k in meta['structures'] if k == 'tunnel'], 0); x_ = np.maximum(E.ravel()[k_] - .9, 0); cap = yr + .3 + 3.5 * x_ * x_ / (x_ + 1.5); v_ = q.ravel()[k_]; w_ = W.ravel()[k_] * np.clip((tn - 5) / 8, 0, 1); q = q.copy(); q.ravel()[k_] = v_ * (1 - w_) + np.minimum(v_, cap) * w_
    q[~ok] = 0; O = grid.arr('gs', np.float32, 1., 1); s = np.s_[i0 - r0:i0 - r0 + 513, j0 - c0:j0 - c0 + 513]; O[i0:i0 + 513, j0:j0 + 513] = q[s]
def dist(b):
    i0, j0 = b[0] * 512, b[1] * 512; x = np.arange(0, 521, 4); q, r = np.meshgrid(x + j0 + X0, x + i0 + Z0); d = cKDTree(p).query(np.c_[q.ravel(), r.ravel()])[0].reshape(q.shape); f = nd.zoom(d, 521 / 131, order=1, grid_mode=False)[:513, :513]
    u = np.arange(513) / 4; d = nd.map_coordinates(d, np.meshgrid(u, u, indexing='ij'), order=1); grid.arr('dist', np.float32, 1., 1)[i0:i0 + 513, j0:j0 + 513] = d
def mesh(a):
    (bi, bj), B = a; g = _G
    if 'e' not in g: import rtin; g['e'], g['t'], g['h'] = rtin.errors, rtin.tile, np.load(D + 'hole.npz')['q']
    i0, j0, m = bi * 512, bj * 512, 256; r0, c0 = max(0, i0 - m), max(0, j0 - m); r1, c1 = min(NZ, i0 + 512 + m), min(NX, j0 + 512 + m); s = np.s_[r0:r1 + 1, c0:c1 + 1]; G = grid.arr('gs', np.float32, 1., 1)[s].astype(np.float64); E = 99 - grid.arr('edge', np.float32, 1., 1)[s]; DT = grid.arr('dist', np.float32, 1., 1)[s]; N = 1025; none = G == 0
    def full(q, v): o = np.full((N, N), v, q.dtype); u, w = r0 - (i0 - m), c0 - (j0 - m); o[u:u + q.shape[0], w:w + q.shape[1]] = q; return o
    G, E, DT, none = full(G, 0.), full(E, 99.), full(np.asarray(DT), 9999.), full(none, True); tol = np.interp(DT, [0, 12, 30, 60, 200, 600, 1500], [.04, .07, .18, .45, 1.1, 2.2, 4.0]); tol[E < -.9] = .5; tol[none] = 1e9
    hole = np.zeros((N, N), bool); q = g['h'] - [i0 - m, j0 - m]; q = q[(q >= 0).all(1) & (q < N).all(1)]; hole[q[:, 0], q[:, 1]] = True; e = g['e'](G, tol, hole); gy, gx = np.gradient(G); L = np.sqrt(gx * gx + gy * gy + 1); nx, nz, ny = -gx / L, -gy / L, 1 / L
    sy, sx = np.gradient(nd.gaussian_filter(G, 1.)); l = np.sqrt(sx * sx + sy * sy + 1); k = np.clip((.80 - 1 / l) / .2, 0, 1) * np.clip((E - 1.) / 1.5, 0, 1); nx, nz, ny = nx * (1 - k) - sx / l * k, nz * (1 - k) - sy / l * k, ny * (1 - k) + k / l; l = np.sqrt(nx * nx + ny * ny + nz * nz); nx, ny, nz = nx / l, ny / l, nz / l # calm light on the cliffs
    sy, sx = np.gradient(nd.gaussian_filter(G, 3.2)); slope = 1 / np.sqrt(sx * sx + sy * sy + 1) # wide slope, fourth number of the normal: rock or soil is chosen from it, not triangle by triangle
    st = np.zeros((4096, 6), np.int64); R = []; have = {tuple(b) for b in B}
    for j in range(2):
        for i in range(2):
            x0, y0 = m + i * 256, m + j * 256; out = np.zeros((140000, 6), np.int64); k = g['t'](e, x0, y0, None, out, st); t = out[:k].reshape(-1, 3, 2); X, Y = t[..., 0] + x0, t[..., 1] + y0; drop = (E[Y, X] < -.95).all(1); t = t[~drop] # the mouths of the tunnels stay closed here: the game cuts them out exactly (cutTunnels), dropped triangles would tear holes into the cliff above
            if not len(t): continue
            key = t[..., 1] * 257 + t[..., 0]; u, inv = np.unique(key, return_inverse=True); inv = inv.reshape(-1, 3); v = np.c_[u % 257, u // 257]; a_, b_, c_ = v[inv[:, 0]], v[inv[:, 1]], v[inv[:, 2]]; ar = (b_[:, 0] - a_[:, 0]) * (c_[:, 1] - a_[:, 1]) - (b_[:, 1] - a_[:, 1]) * (c_[:, 0] - a_[:, 0]); inv[ar > 0] = inv[ar > 0][:, ::-1]
            X, Y = v[:, 0] + x0, v[:, 1] + y0; h = G[Y, X].astype('<f4'); nq = np.round(np.c_[nx[Y, X], ny[Y, X], nz[Y, X], slope[Y, X]] * 127).astype('<i1')
            # skirt where no other near block follows: hides the step to the coarser ground of the valley
            for sd, (di, dj) in enumerate(((0, -1), (0, 1), (-1, 0), (1, 0))):
                if (sd < 2 and i != dj * .5 + .5) or (sd > 1 and j != di * .5 + .5) or (bi + di, bj + dj) in have: continue
                on = np.where((v[:, 0] == (0 if dj < 0 else 256)) if sd < 2 else (v[:, 1] == (0 if di < 0 else 256)))[0]; on = on[np.argsort(v[on, 1 if sd < 2 else 0])]; o = len(v); v = np.r_[v, v[on]]; h = np.r_[h, h[on] - 9.]; nq = np.r_[nq, nq[on]]; a0, a1 = on[:-1], on[1:]; b0, b1 = o + np.arange(len(on) - 1), o + 1 + np.arange(len(on) - 1); f = np.r_[np.c_[a0, b0, b1], np.c_[a0, b1, a1]]; f = f if sd in (1, 2) else f[:, ::-1]; inv = np.r_[inv, f]
            I = inv.astype('<u4' if len(v) > 65535 else '<u2').tobytes(); I += b'\0' * (-len(I) % 4); R.append(((j0 + i * 256 + X0, i0 + j * 256 + Z0, len(v), len(inv) * 3, 0, round(float(h.min()), 1), round(float(h.max()), 1), 1 if len(v) > 65535 else 0), v.astype('<u2').tobytes() + h.astype('<f4').tobytes() + nq.tobytes() + I))
    return R
def main():
    R = 260
    while len(B := grid.blocks(p, R)) > 100: R -= 2
    print(len(B), 'blocks, every place closer than', R, 'm to the road'); json.dump(B, open(D + 'near.json', 'w')); step = sys.argv[1:] or ['prep', 'fit', 'mesh']
    import rtin; rtin.tile(rtin.errors(np.zeros((257, 257)), np.ones((257, 257)), np.zeros((257, 257), bool)), 0, 0, None, np.zeros((140000, 6), np.int64), np.zeros((4096, 6), np.int64)) # compile once
    with ProcessPoolExecutor(8) as ex:
        if 'prep' in step:
            import far
            [grid.arr(k, np.float32, 1., 1, new=True) for k in ('gnd', 'gs', 'edge', 'dist')]; q = p[np.random.default_rng(1).integers(0, n, 9000)] + np.random.default_rng(2).normal(0, 130, (9000, 2)); h = grid.sample(grid.arr('dtm', np.uint16, .5), q[:, 0], q[:, 1], .5) / 100; f = far.sample(dem(), q[:, 0], q[:, 1]); ok = h > 67; bias = float(np.median((h - f)[ok])); print('LiDAR minus elevation model', round(bias, 2), 'spread', np.percentile((h - f)[ok] - bias, [10, 90]).round(2))
            v = list(ex.map(prep, [(b, bias) for b in B])); list(ex.map(dist, B)); print('blocks not fully measured', sum(a < .999 for a in v), 'least', round(min(v), 2))
        if 'fit' in step: fit(); list(ex.map(smooth, B))
        if 'mesh' in step:
            buf = bytearray(); M = []
            for r in ex.map(mesh, [(b, B) for b in B]):
                for m, b in r: M.append([*m[:4], len(buf), *m[5:]]); buf += b
            open('assets/garda/terrain.bin', 'wb').write(buf); json.dump(dict(tile=256, tiles=M), open('assets/garda/terrain.json', 'w')); print('triangles', sum(m[3] for m in M) // 3, 'tiles', len(M), 'MB', round(len(buf) / 1e6, 1), 'largest', max(m[3] // 3 for m in M))
def fit():
    st = np.zeros(n, np.uint8)
    for a, b, k in meta['structures']: st[a:b + 1] = 1 if k == 'bridge' else 2
    o = np.arange(-27, 28); W = NX + 1; I0 = np.round(p[::4] - [X0, Z0]).astype(np.int64); U = np.unique(((I0[:, 1][:, None, None] + o[None, :, None]) * W + I0[:, 0][:, None, None] + o[None, None, :]).ravel()); J, I = U // W, U % W; Q = np.c_[I + X0, J + Z0].astype(float); d, K = cKDTree(p).query(Q, workers=8); m = d < 24; J, I, Q, K = J[m], I[m], Q[m], K[m]
    G = grid.arr('gnd', np.float32, 1., 1); h = G[J, I].astype(np.float64); dv = ((Q - p[K]) * nr[K]).sum(1); al = ((Q - p[K]) * t_[K]).sum(1); b = np.where(dv < 0, bl[K], br[K]); e = np.abs(dv) - b; yr = y[K] + cf[K] * np.clip(dv, -b - 1, b + 1) + np.gradient(y)[K] * np.clip(al, -2, 2); g = yr - h; skip = st[K] > 0
    SOL = grid.arr('solid', np.uint8, .5); inb = np.zeros(len(J), bool)
    for a in (-2, 0, 2):
        for c in (-2, 0, 2): inb |= SOL[np.clip(J * 2 + a, 0, NZ * 2 - 1), np.clip(I * 2 + c, 0, NX * 2 - 1)] == 1
    def rwall(side):
        m = (np.sign(dv) == side) & (e > .8) & (e < 2.6) & ~inb; top = np.full(n, -9.); np.maximum.at(top, K[m], -(g[m])); v = np.where(top > -8, top, 0); v = nd.maximum_filter1d(v, 5, mode='nearest'); v = nd.gaussian_filter1d(nd.median_filter(v, 11, mode='nearest'), 3, mode='nearest'); v[st > 0] = 0; on = nd.binary_closing(nd.binary_opening(v > .55, np.ones(5)), np.ones(9)); rock = nd.binary_dilation(nd.maximum_filter1d(top, 9) > 3.4, np.ones(7)); on &= ~rock; ROCK[side] = rock & (st == 0); return np.where(on, np.maximum(v, .3) + .18, 0).astype(np.float32)
    ROCK = {}; RW = {-1: rwall(-1), 1: rwall(1)}
    rw = np.where(dv < 0, RW[-1][K], RW[1][K]); W_ = np.clip(2.5 + 1.6 * np.abs(g), 3, 13); W_ = np.where(g > 2.5, np.interp(g, [2.5, 5.], [6.5, 1.5]), W_); W_ = np.where((rw > 0) | np.where(dv < 0, ROCK[-1][K], ROCK[1][K]) & (g < 0), 1., W_); u = np.clip((e - .9) / W_, 0, 1); k = 1 - u * u * (3 - 2 * u); z = h + g * k; z = np.where(e < .45, yr - .30, z); z = np.where(skip, h, z); z = np.where((st[K] == 1) & (e < 2.5), np.minimum(h, yr - .9), z); G[J, I] = z
    E = grid.arr('edge', np.float32, 1., 1); E[J, I] = 99 - np.where(skip, 3., e); H = []
    for a, b_, kk in meta['structures']:
        if kk == 'tunnel': [H.append(np.c_[J, I][(np.abs(K - c) <= 2) & (e < .6)]) for c in (a, b_)]
    np.savez(D + 'hole.npz', q=np.concatenate(H) if H else np.zeros((0, 2), int)); np.savez(D + 'retain.npz', l=RW[-1], r=RW[1]); np.c_[RW[-1], RW[1]].astype('<f4').tofile('assets/garda/retain.bin'); np.savez(D + 'trackfield.npz', J=J, I=I, s=K, d=dv, e=e)
    print('fitted nodes', len(J), 'cut and fill (5 to 95 %)', np.percentile(g[(e < .4) & ~skip], [1, 5, 50, 95, 99]).round(2), 'retaining walls', int((RW[-1] > 0).sum()), int((RW[1] > 0).sum()), 'm, highest', max(RW[1].max(), RW[-1].max()).round(1), 'bare rock beside the road', int(ROCK[-1].sum()), int(ROCK[1].sum()), 'm')
if __name__ == '__main__': main()
