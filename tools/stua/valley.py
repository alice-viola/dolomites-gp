"""Valley floor and mountains round the race: middle mesh (24.6 km, 8 m grid, heights measured near the road, elevation model beyond), far mesh (67 km, 66 m grid), colours, rivers -> assets/stua/{mid,far1}.*, mid_photo.bc1, water.bin, far.json"""
import sys, json, glob, re, os, numpy as np; sys.path[:0] = ['tools', 'tools/stua']; import grid, far, bc1, osm, rtin, bld, tex; from grid import D; from scipy import ndimage as nd; from scipy.spatial import cKDTree; from PIL import Image, ImageDraw; from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
Y0 = grid.Y0; O = 'assets/stua/'; MX, MZ, MS, MN = -28672, 22528, 8, 3073; FX, FZ = -15320, 34170; PX = 768
def mosaic(kind, z):
    F = glob.glob(f'raw/stua/far/{kind}/{z}_*'); K = [tuple(map(int, re.findall(r'/\d+_(\d+)_(\d+)\.', f)[0])) for f in F]; x0, y0 = min(k[0] for k in K), min(k[1] for k in K); w, h = max(k[0] for k in K) - x0 + 1, max(k[1] for k in K) - y0 + 1; import imagecodecs; O_ = None
    for f, (x, y) in zip(F, K):
        im = imagecodecs.imread(f)[..., :3]; S = im.shape[0]
        if kind == 'dem': im = im.astype(np.float32); im = im[..., 0] * 256 + im[..., 1] + im[..., 2] / 256 - 32768
        if O_ is None: O_ = np.zeros((h * S, w * S) + im.shape[2:], np.float32)
        O_[(y - y0) * S:(y - y0 + 1) * S, (x - x0) * S:(x - x0 + 1) * S] = im
    return O_, x0, y0, S, z
lin = lambda im: (lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))(np.clip(im.astype(np.float32) / 255, 0, 1))
def tone(c): l = c.mean(-1, keepdims=True); return np.clip((l + (c - l) * 1.15) * .80, 0, .5) # same as the lap's mountains
enc = lambda c: (np.sqrt(np.clip(c * 2, 0, 1)) * 255).round().astype(np.uint8)
def layers(kind, zs, X, Z, feather=40):
    """coarse tiles everywhere, finer ones where they are on disk, with a soft change between them"""
    O_ = None
    for z in zs:
        a, x0, y0, S, zz = mosaic(kind, z); lat, lon = far.xz2ll(X, Z); n = 2 ** zz; u = ((lon + 180) / 360 * n - x0) * S - .5; v = ((1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * n - y0) * S - .5; have = (a > 0) if a.ndim == 2 else a.sum(-1) > 0; c = lambda q, o=1, m='nearest': nd.map_coordinates(q, [v, u], order=o, mode=m); q = c(a) if a.ndim == 2 else np.stack([c(a[..., i]) for i in range(3)], -1)
        if O_ is None: O_ = q; continue
        ok = nd.map_coordinates(have.astype(np.uint8), [v, u], order=0, mode='constant', cval=0) > 0; w = np.clip(nd.distance_transform_edt(np.pad(ok, 1))[1:-1, 1:-1] / feather - .05, 0, 1); O_ = O_ * (1 - (w if q.ndim == 2 else w[..., None])) + q * (w if q.ndim == 2 else w[..., None])
    return O_
def heights():
    P = np.load(D + 'track.npz')['p']; ax, az = MX + np.arange(MN) * MS, MZ + np.arange(MN) * MS; X, Z = np.meshgrid(ax, az); H = layers('dem', (10, 12, 13, 14), X, Z).astype(np.float64); H = nd.gaussian_filter(H, .6)
    # measured heights where they exist: mean of the 0.5 m cells round every node
    A = grid.arr('dtm', np.uint32, .5); q = np.zeros_like(H); w = np.zeros_like(H); g = np.arange(-3.75, 4, 1.5); near = cKDTree(P[::20]).query(np.c_[X[::8, ::8].ravel(), Z[::8, ::8].ravel()])[0].reshape(X[::8, ::8].shape); sel = np.kron(near < 1100, np.ones((8, 8), bool))[:MN, :MN]; sel &= (X > grid.X0 + 8) & (X < grid.X0 + grid.NX - 8) & (Z > grid.Z0 + 8) & (Z < grid.Z0 + grid.NZ - 8); xs, zs = X[sel], Z[sel]; s = np.zeros(len(xs)); c = np.zeros(len(xs))
    for a in g:
        for b in g: v = A[grid.cell(xs + a, zs + b, .5)].astype(np.float32); o = v > 5000; s += np.where(o, v, 0); c += o
    good = c > 20; t = np.zeros(len(xs)); t[good] = s[good] / c[good] / 100; M = np.zeros_like(H); M[sel] = t; has = M > 0; d = nd.distance_transform_edt(has); k = np.clip(d / 6, 0, 1); H = np.where(has, M * k + H * (1 - k), H); D0 = np.full_like(H, 9e3); tr = cKDTree(P[::10]); D0 = np.kron(tr.query(np.c_[X[::4, ::4].ravel(), Z[::4, ::4].ravel()], workers=8)[0].reshape(X[::4, ::4].shape), np.ones((4, 4)))[:MN, :MN]
    return X, Z, H - Y0, D0
def inside(X, Z):
    """metres inside the ground blocks of the strip (positive), outside negative"""
    B = json.load(open(D + 'near.json')); m = np.zeros(X.shape, bool)
    for a, b in B: x, z = grid.X0 + b * 512, grid.Z0 + a * 512; j0, i0 = (x - MX) // MS, (z - MZ) // MS; m[i0:i0 + 512 // MS + 1, j0:j0 + 512 // MS + 1] = True
    return (nd.distance_transform_edt(m) - 1) * MS * m - nd.distance_transform_edt(~m) * MS * ~m
def write(name, x, z, step, H, tol, ins, N):
    e = rtin.errors(H, tol, np.zeros((N, N), bool)); buf = bytearray(); meta = []; st = np.zeros((4096, 6), np.int64); tot = 0; k_ = (N - 1) // 256
    for j in range(k_):
        for i in range(k_):
            a0, b0 = i * 256, j * 256; out = np.zeros((140000, 6), np.int64); k = rtin.tile(e, a0, b0, None, out, st); t = out[:k].reshape(-1, 3, 2); XX, YY = t[..., 0] + a0, t[..., 1] + b0; t = t[~(ins[YY, XX] > step * 3).all(1)]
            if not len(t): continue
            key = t[..., 1] * 257 + t[..., 0]; u, inv = np.unique(key, return_inverse=True); inv = inv.reshape(-1, 3); v = np.c_[u % 257, u // 257]; p, q, r = v[inv[:, 0]], v[inv[:, 1]], v[inv[:, 2]]; ar = (q[:, 0] - p[:, 0]) * (r[:, 1] - p[:, 1]) - (q[:, 1] - p[:, 1]) * (r[:, 0] - p[:, 0]); inv[ar > 0] = inv[ar > 0][:, ::-1]
            y = H[v[:, 1] + b0, v[:, 0] + a0].astype('<f4'); o = len(buf); buf += v.astype('<u2').tobytes() + y.tobytes() + inv.astype('<u4').tobytes(); meta.append([float(x + a0 * step), float(z + b0 * step), len(v), len(inv) * 3, o, float(y.min()), float(y.max())]); tot += len(inv)
    open(O + name + '.bin', 'wb').write(buf); print(name, 'triangles', tot, 'MB', round(len(buf) / 1e6, 1)); return meta
def normals(name, h, step): gz, gx = np.gradient(nd.gaussian_filter(h, .5), step); L = np.sqrt(1 + gx * gx + gz * gz); (np.stack([-gx / L * .5 + .5, -gz / L * .5 + .5], -1) * 255).round().clip(0, 255).astype(np.uint8).tofile(O + name + '_n.bin')
def colour(name, x, z, size, px, zi): q = (np.arange(px) + .5) / px * size; X, Z = np.meshgrid(x + q, z + q); c = tone(lin(layers('s2', zi, X, Z))); open(O + name + '.bc1', 'wb').write(bc1.chain(enc(c))); return c
def photo(a, C):
    """aerial photo of one 2048 m square, brought to the colours of the satellite picture on large scale"""
    r, s = a; im = Image.open(f'raw/stua/ortho/m_{r}_{s}.jpg').convert('RGB').resize((PX, PX), Image.BOX); c = lin(np.asarray(im)); k = 2048 * 2048 // 24576; x, z = (s * 2048 - MX) * 2048 // 24576, (r * 2048 - MZ) * 2048 // 24576; q = (np.arange(PX) + .5) / PX * k - .5; far_ = np.stack([nd.map_coordinates(C[..., i], np.meshgrid(z + q, x + q, indexing='ij'), order=1, mode='nearest') for i in range(3)], -1)
    g = lambda v: np.stack([nd.gaussian_filter(v[..., i], 45, mode='nearest') for i in range(3)], -1); return np.clip(c * np.clip(g(far_) / np.maximum(g(c), .004), .3, 1.6), 0, .5)
def main():
    X, Z, H, DT = heights(); ins = inside(X, Z); np.savez_compressed(D + 'mid.npz', h=H.astype(np.float32), ins=ins.astype(np.float32)); Hm = H - np.clip(ins / MS, 0, 3) * MS * .10 - (ins > 0) * 2.
    ring = np.maximum(np.maximum(np.abs(X - MX - 12288), np.abs(Z - MZ - 12288)) - 12288 + 400, 0); tol = .30 + .0021 * DT; tol = np.where((ins < 0) & (ins > -40), .25, tol)
    J = dict(mid=dict(step=MS, x=MX, z=MZ, size=(MN - 1) * MS, px=2048, npx=1536, tiles=write('mid', MX, MZ, MS, Hm, tol, ins, MN))); normals('mid', H[:-1, :-1].reshape(1536, 2, 1536, 2).mean((1, 3)), 16); C = colour('mid', MX, MZ, 24576, 2048, (12, 14))
    n, st = 1025, 66; x0, z0 = FX - 512 * st, FZ - 512 * st; x, z = np.meshgrid(x0 + np.arange(n) * st, z0 + np.arange(n) * st); m10 = mosaic('dem', 10); h = nd.gaussian_filter(far.sample(m10, x, z).astype(np.float64) - Y0, .6); i2 = np.minimum(np.minimum(x - MX, MX + 24576 - x), np.minimum(z - MZ, MZ + 24576 - z)) - 30.; J['far1'] = dict(step=st, x=x0, z=z0, size=1024 * st, px=2048, npx=1024, tiles=write('far1', x0, z0, st, h - np.clip(i2 / st, 0, 3) * st * .12 - (i2 > 0) * 2., 8 + .0011 * np.hypot(x - FX, z - FZ), i2, n)); normals('far1', far.sample(m10, x[:-1, :-1] + 33, z[:-1, :-1] + 33).astype(np.float32), st); colour('far1', x0, z0, 1024 * st, 2048, (12, 11))
    S = sorted([int(v) for v in re.findall(r'm_(-?\d+)_(-?\d+)\.', f)[0]] for f in glob.glob('raw/stua/ortho/m_*.jpg')); os.makedirs(D + 'mphoto', exist_ok=True)
    with ThreadPoolExecutor(5) as ex: L = list(ex.map(lambda a: photo(a, C), S))
    [np.save(f'{D}mphoto/{a}_{b}.npy', c.astype(np.float16)) for (a, b), c in zip(S, L)]
    # all squares of one mip level follow each other, as a texture array wants it
    open(O + 'mid_photo.bc1', 'wb').write(tex.array([tex.chain(enc(c)) for c in L])); J['photo'] = dict(px=PX, list=[[b * 2048, a * 2048] for a, b in S]); water(H, J); json.dump(J, open(O + 'far.json', 'w')); print('photo squares', len(S), 'MB', round(os.path.getsize(O + 'mid_photo.bc1') / 1e6, 1))
def water(H, J):
    """river surface on an 8 m grid that reaches under the banks; also the mask at 2 m for the ground materials. Reservoirs are left out, but not the lake of Pra da Stua at the finish"""
    k = 4; N = 3072; im = Image.new('L', (N * k, N * k)); d = ImageDraw.Draw(im); E = json.load(open('raw/stua/land.json'))['elements']; f = lambda g: [((x - MX) * k / MS, (z - MZ) * k / MS) for x, z in g]; c = 0
    for e in E:
        t = e.get('tags', {})
        if not (t.get('natural') == 'water' or t.get('waterway') == 'riverbank') or (t.get('water') in ('basin', 'reservoir', 'pond', 'wastewater') and e['id'] != 1358472): continue
        if e['type'] == 'way' and len(e.get('geometry', [])) > 3: d.polygon(f(osm.geom(e['geometry'])), fill=1); c += 1
        elif e['type'] == 'relation':
            for r in bld.rings(e['members'], 'outer'): d.polygon(f(bld.xz(r)), fill=1); c += 1
            for r in bld.rings(e['members'], 'inner'): d.polygon(f(bld.xz(r)), fill=0)
    w = np.asarray(im); w8 = w.reshape(N, k, N, k).mean((1, 3)); np.save(D + 'water2.npy', np.packbits(w > 0, axis=1)); print('water areas', c, 'km2', round(float(w.sum()) * 4 / 1e6, 2)); h = H[:-1, :-1]; ok = w8 > .25; lv = np.where(ok, np.minimum(np.minimum(h, np.roll(h, -1, 1)), np.minimum(np.roll(h, -1, 0), np.roll(np.roll(h, -1, 0), -1, 1))), np.nan); lab, m = nd.label(nd.binary_dilation(ok, iterations=2) & (w8 > .05)); sz = nd.sum(ok, lab, range(1, m + 1)); big = np.isin(lab, [i + 1 for i, s in enumerate(sz) if s >= 14]) & ok
    d_, ix = nd.distance_transform_edt(~big, return_indices=True); f_ = lv[tuple(ix)]; a, b = nd.gaussian_filter(np.where(big, f_, 0), 3.), nd.gaussian_filter(big.astype(float), 3.); f_ = np.where(b > .02, a / np.maximum(b, 1e-6), f_); cell = d_ <= 1.5; P = np.pad(f_, ((0, 1), (0, 1)), mode='edge'); Y = (P + np.roll(P, 1, 0) + np.roll(P, 1, 1) + np.roll(np.roll(P, 1, 0), 1, 1)) / 4; js, is_ = np.where(cell); need = np.zeros((N + 1, N + 1), bool)
    for a_, b_ in ((0, 0), (0, 1), (1, 0), (1, 1)): need[js + a_, is_ + b_] = True
    # the lake ends at the dam: what reaches past the wall moves back to it
    import dam; vj, vi = np.where(need); q_ = np.c_[MX + vi * 8., MZ + vj * 8.]; n_ = np.where(np.hypot(*(q_ - dam.line()[0].mean(0)).T) < 130)[0]; o_, in_, c_ = dam.off(q_[n_]); past = np.zeros(len(vj), bool); past[n_] = in_ & (o_ > 0); q_[n_[past[n_]]] = c_[past[n_]]; print('points of the lake moved back to the dam', int(past.sum())); vid = -np.ones((N + 1, N + 1), int); vid[vj, vi] = np.arange(len(vj)); V = np.c_[q_[:, 0], Y[vj, vi] + .12, q_[:, 1]].astype('<f4'); I = np.c_[vid[js, is_], vid[js + 1, is_], vid[js + 1, is_ + 1], vid[js, is_], vid[js + 1, is_ + 1], vid[js, is_ + 1]].astype('<u4'); I = I.reshape(-1, 3); I = I[~past[I].all(1)]; np.r_[len(V), I.size].astype('<u4').tofile(O + 'water.bin'); open(O + 'water.bin', 'ab').write(V.tobytes() + I.tobytes()); print('water', len(V), 'vertices, level', V[:, 1].min().round(1), V[:, 1].max().round(1))
if __name__ == '__main__': main()
