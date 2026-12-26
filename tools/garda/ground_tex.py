"""Materials (1 m) and colours (0.67 m) of the ground blocks along the road, as build_ground_tex.py does for the lap -> data/garda/cls.dat, assets/garda/ground_class.bin (square atlas of the blocks), ground_albedo.bc1 (texture array), blocks.json"""
import sys, json, os, numpy as np; sys.path[:0] = ['tools', 'tools/garda']; import grid, osm, bld, tex; from grid import X0, Z0, D; from PIL import Image, ImageDraw; from scipy import ndimage as nd; from concurrent.futures import ProcessPoolExecutor
ASPH, SETT, SLAB, GRASS, DIRT, GRAV, CONC, BALL, FOREST, ROCK, VINE = range(11); M = 24; W = 512 + 2 * M; _G = {}
AREA = [('landuse', ('farmland', 'farmyard', 'greenhouse_horticulture'), DIRT), ('landuse', ('grass', 'meadow', 'village_green', 'recreation_ground', 'cemetery', 'flowerbed', 'allotments'), GRASS), ('leisure', ('park', 'garden', 'golf_course', 'dog_park'), GRASS), ('natural', ('grassland', 'scrub'), GRASS), ('landuse', ('orchard',), GRASS), ('landuse', ('vineyard',), VINE), ('landuse', ('forest',), FOREST), ('natural', ('wood',), FOREST), ('natural', ('bare_rock', 'scree', 'cliff'), ROCK), ('landuse', ('construction', 'brownfield'), DIRT), ('amenity', ('parking',), ASPH), ('leisure', ('pitch', 'track'), GRASS), ('leisure', ('playground',), GRASS)]
WID = dict(motorway=11, trunk=9, primary=8.5, secondary=8, tertiary=7, unclassified=6, residential=6, living_street=5.5, service=4, pedestrian=6, footway=2, cycleway=2.5, path=1.5, steps=2, track=2.8, motorway_link=6, trunk_link=6, primary_link=6, secondary_link=6, tertiary_link=6)
def surf(t): s = t.get('surface', ''); return SETT if s in ('sett', 'cobblestone', 'unhewn_cobblestone') else SLAB if s in ('paving_stones', 'stone', 'paved_stone', 'porphyry') else GRAV if s in ('gravel', 'fine_gravel', 'pebblestone', 'compacted') else DIRT if s in ('dirt', 'ground', 'earth', 'unpaved') else GRASS if s == 'grass' else CONC if s.startswith('concrete') else ASPH
def shapes():
    """draw list of the whole valley: (order, kind, bbox, points, class, width)"""
    L = []; E = json.load(open('raw/garda/land.json'))['elements']; R = json.load(open('raw/garda/roads.json'))['elements']
    def polys(e): return [osm.geom(e['geometry'])] if e['type'] == 'way' and len(e.get('geometry', [])) > 3 else [bld.xz(r) for r in bld.rings(e.get('members', []), 'outer')] if e['type'] == 'relation' else []
    def add(o, k, q, c, w=0): L.append((o, k, (*(q.min(0) - w), *(q.max(0) + w)), q, c, w))
    for i, (key, vals, cl) in enumerate(AREA):
        for e in E:
            t = e.get('tags', {})
            if t.get(key) not in vals: continue
            c = cl
            if key == 'leisure' and t['leisure'] in ('pitch', 'track'): c = GRASS if t.get('surface', 'grass') == 'grass' and t.get('sport', 'soccer') in ('soccer', 'rugby') else CONC
            [add(i, 'p', q, c) for q in polys(e)]
    for e in R:
        t = e.get('tags', {}); h = t.get('highway')
        if e['type'] != 'way' or not h or len(e.get('geometry', [])) < 2 or t.get('tunnel') in ('yes', 'building_passage') or t.get('bridge') == 'yes': continue
        c = surf(t); c = DIRT if c == ASPH and not t.get('surface') and h in ('path', 'track') else c; q = osm.geom(e['geometry']); w = float(WID.get(h, 3)); add(100 + w, 'p' if t.get('area') == 'yes' and len(q) > 3 else 'l', q, c, w)
    for e in E + R:
        t = e.get('tags', {})
        if t.get('highway') == 'pedestrian' and (t.get('area') == 'yes' or e['type'] == 'relation'): [add(200, 'p', q, surf(t)) for q in polys(e)]
        if t.get('railway') in ('rail', 'narrow_gauge') and e['type'] == 'way' and t.get('tunnel') != 'yes' and len(e.get('geometry', [])) > 1: add(210, 'l', osm.geom(e['geometry']), BALL, 4)
        if t.get('natural') == 'water' or t.get('waterway') == 'riverbank': [add(300, 'p', q, GRAV) for q in polys(e)]
    L.sort(key=lambda a: a[0]); return L
TB = {ASPH: (.105, (1.02, 1, .97), .30, .25), SETT: (.17, (1.12, .97, .93), .25, .25), SLAB: (.20, (1.1, .98, .94), .25, .25), GRASS: (.085, (.92, 1.12, .42), .65, .55), DIRT: (.15, (1.2, .98, .68), .6, .6), GRAV: (.22, (1.04, 1, .92), .5, .4), CONC: (.22, (1.02, 1, .96), .35, .3), BALL: (.12, (1.08, 1, .92), .4, .3), FOREST: (.045, (.92, 1.1, .5), .8, .6), ROCK: (.24, (1.05, 1, .9), .6, .5), VINE: (.085, (1.0, 1.08, .5), .95, .6)}
def block(b):
    g = _G
    if 'L' not in g: g['L'] = shapes(); g['near'] = {tuple(q) for q in json.load(open(D + 'near.json'))}; g['P'] = np.load(D + 'track.npz'); from scipy.spatial import cKDTree; g['T'] = cKDTree(g['P']['p'])
    i0, j0 = b[0] * 512, b[1] * 512; x0, z0 = X0 + j0 - M, Z0 + i0 - M; O = tex.photo(i0, j0, M); small = np.asarray(Image.fromarray(O).resize((W, W), Image.BOX)).astype(np.float32); lum = small.mean(-1); veg = nd.gaussian_filter((2 * small[..., 1] - small[..., 0] - small[..., 2]) / (lum + 12), 1.)
    sol = grid.arr('solid', np.uint8, .5); m = 90; r0, r1, c0, c1 = [int(np.clip(v, 0, k)) for v, k in ((i0 - M - m, grid.NZ), (i0 + 512 + M + m, grid.NZ), (j0 - M - m, grid.NX), (j0 + 512 + M + m, grid.NX))]; s = np.zeros((W + 2 * m, W + 2 * m), np.float32); q = (np.asarray(sol[2 * r0:2 * r1:2, 2 * c0:2 * c1:2]) == 1); s[r0 - (i0 - M - m):r0 - (i0 - M - m) + q.shape[0], c0 - (j0 - M - m):c0 - (j0 - M - m) + q.shape[1]] = q; dens = nd.gaussian_filter(s, 45)[m:-m, m:-m]
    C = np.where(veg > np.interp(dens, [.08, .25], [.06, .135]), GRASS, ASPH).astype(np.uint8); im = Image.fromarray(C); d = ImageDraw.Draw(im); f = lambda q: [(x - x0, z - z0) for x, z in q]; phase = 0
    for o, k, bb, q, c, w in g['L']:
        if bb[0] > x0 + W or bb[2] < x0 or bb[1] > z0 + W or bb[3] < z0: continue
        if phase == 0 and o >= 100:
            C = np.array(im); C[(C == DIRT) & (veg > .05)] = GRASS; C[(C == GRASS) & (veg < -.015) & (lum > 95)] = DIRT; C[(C == ROCK) & (veg > .03)] = FOREST; im = Image.fromarray(C); d = ImageDraw.Draw(im); phase = 1
        if k == 'p': d.polygon(f(q), fill=int(c))
        else:
            d.line(f(q), fill=int(c), width=max(1, int(round(w)))); r = w / 2 - .5
            if w > 4: [d.ellipse([x - r, y - r, x + r, y + r], fill=int(c)) for x, y in f(q)]
    C = np.array(im); gs = grid.arr('gs', np.float32, 1., 1); h = np.asarray(gs[max(0, i0 - M):i0 + 512 + M, max(0, j0 - M):j0 + 512 + M]); h = np.pad(h, ((max(0, M - i0), 0), (max(0, M - j0), 0)), mode='edge'); h = np.pad(h, ((0, W - h.shape[0]), (0, W - h.shape[1])), mode='edge') if h.shape != (W, W) else h
    sl = np.hypot(*np.gradient(nd.gaussian_filter(h, 1.5))); hd = np.isin(C, [ASPH, SETT, SLAB, CONC]); st = nd.binary_opening(hd & (sl > .35) & (sl < 5), np.ones((3, 3))); st = nd.binary_dilation(st, iterations=3, mask=hd & (sl > .20)); C[st] = np.where(dens[st] > .27, CONC, GRASS)
    C[nd.binary_opening((sl > 1.05) & ~hd, np.ones((2, 2)))] = ROCK; w = np.zeros((W, W), np.uint8); LK = grid.arr('lake', np.uint8, 1., 1); a, e, c, u = max(0, i0 - M), min(grid.NZ, i0 + 512 + M), max(0, j0 - M), min(grid.NX, j0 + 512 + M); w[a - i0 + M:e - i0 + M, c - j0 + M:u - j0 + M] = LK[a:e, c:u]; C[w > 0] = GRAV
    grid.arr('cls', np.uint8)[i0:i0 + 512, j0:j0 + 512] = C[M:-M, M:-M]
    # colour: hue and contrast from the photo, average level from the material
    n = O.shape[0]; L = (O.astype(np.float32) / 255) ** 2.2; Y = L @ np.array([.3, .6, .1], np.float32); G = lambda a, s: nd.gaussian_filter(a, s, mode='nearest'); base = G(Y, 13); rel = np.clip((Y + .02) / (base + .02), .45, 1.9); mean = np.stack([G(L[..., k], 8) for k in range(3)], -1); ch = mean / ((mean @ np.array([.3, .6, .1], np.float32))[..., None] + .015); idx = np.asarray(Image.fromarray(C).resize((n, n), Image.NEAREST)); tb = lambda k: np.array([TB[c][k] for c in range(11)], np.float32); soft = lambda a: nd.uniform_filter(a, 3); co = tb(1); kh = soft(tb(3)[idx]); r = 1 + (rel - 1) * soft(tb(2)[idx]); lev = soft(tb(0)[idx]); out = np.stack([lev * r * (soft(co[:, k][idx]) * (1 - kh) + np.clip(ch[..., k], 0, 2.5) * kh) for k in range(3)], -1)
    # towards the outer edge the colour becomes that of the coarser picture of the valley
    u = (np.arange(n) + .5) / 1.5 - M; dx = np.full((n, n), 999.)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            if (di or dj) and (b[0] + di, b[1] + dj) not in g['near']: a = np.maximum(0, (u if di < 0 else 512 - u) if di else np.maximum(-u, u - 512)); c = np.maximum(0, (u if dj < 0 else 512 - u) if dj else np.maximum(-u, u - 512)); dx = np.minimum(dx, np.hypot(a[:, None], c[None]))
    if dx.min() < 80:
        x, z = X0 + j0, Z0 + i0; F = f'{D}mphoto/{z // 2048}_{x // 2048}.npy'
        if os.path.exists(F): P = np.load(F).astype(np.float32); k = 768 / 2048; v = np.clip(((z % 2048) + u) * k - .5, 0, 767), np.clip(((x % 2048) + u) * k - .5, 0, 767); far_ = np.stack([nd.map_coordinates(P[..., c], np.meshgrid(*v, indexing='ij'), order=1) for c in range(3)], -1) * 1.3; w = np.clip(1 - dx / 80, 0, 1); w = (w * w * (3 - 2 * w))[..., None]; out = out * (1 - w) + far_ * w
    S = np.sqrt(np.clip(out * 2., 0, 1)) * 255; q = ((np.arange(768) - 3.5) / 760 * 512 + M) * 1.5 - .5; S = np.stack([nd.map_coordinates(S[..., k], np.meshgrid(q, q, indexing='ij'), order=1) for k in range(3)], -1); return tex.chain(np.clip(S, 0, 255).astype(np.uint8)), np.bincount(C.ravel(), minlength=11) / C.size
def main():
    B = json.load(open(D + 'near.json')); grid.arr('cls', np.uint8, new=True); import bc1; bc1.enc(np.zeros((8, 8, 3), np.float32))
    with ProcessPoolExecutor(8) as ex: R = list(ex.map(block, B))
    open('assets/garda/ground_albedo.bc1', 'wb').write(tex.array([r[0] for r in R])); q = int(np.ceil(np.sqrt(len(B)))); A = np.zeros((q * 512, q * 512), np.uint8); c = grid.arr('cls', np.uint8)
    for k, (a, b) in enumerate(B): A[k // q * 512:k // q * 512 + 512, k % q * 512:k % q * 512 + 512] = c[a * 512:a * 512 + 512, b * 512:b * 512 + 512]
    A.tofile('assets/garda/ground_class.bin'); json.dump(dict(x=X0, z=Z0, size=512, nx=grid.BX, nz=grid.BZ, list=[[b, a] for a, b in B]), open('assets/garda/blocks.json', 'w')); print('share of materials %', (np.mean([r[1] for r in R], 0) * 100).round(1), 'MB', round(os.path.getsize('assets/garda/ground_albedo.bc1') / 1e6, 1))
if __name__ == '__main__': main()
