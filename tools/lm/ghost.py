"""Ghost and distant car: the same shape in one coarse mesh without cabin (under 10,000 triangles)."""
from body import *
import rims as RM, fittings as FT
MATS = [('orange', '#f26000', .34, 0), ('green', '#007a30', .34, 0), ('white', '#f6f7f4', .4, 0), ('glass', '#0a0d10', .08, 0), ('dark', '#08080a', .8, 0), ('carbon', '#15161a', .5, .1), ('tyre', '#141415', .85, 0), ('gold', '#a8874c', .40, .5), ('lamp', '#23262a', .12, .3), ('rain', '#5a0508', 1., 0), ('cover', '#a9b3b8', .34, 0), ('field', '#17181a', .34, 0), ('rim', '#c9ccd0', .2, 1)]
I = {m[0]: i for i, m in enumerate(MATS)}
def col(m, n): m.fa = {}; m.at = {}; m.set('ci', float(I[n])); return m
def build(fast=False):
    pal, atl = CL.PAL, CL.PART; CL.PAL = I; CL.PART = dict(skin=0)
    try:
        m = CL.start(dense(SH.BODY, *BOX, .020, drop=[O_LOW, O_FW, O_RW]), 'orange')
        for f, n in FIELDS: m = CL.zone(m, f, n, 0)
        for k in (DASH[0], DASH[1], DASH[3], DASH[4], DASH[5]): m = CL.zone(m, lambda P, k=k: k.strip(P) - .0015, 'white', 0)
        for f, n in ((lambda P: mx(SH.BAND(P), SH.SIDE(P)), 'glass'), (SH.STRIP, 'orange'), (O_LAMP, 'lamp'), (O_SLOT, 'dark'), (O_MOUTH, 'dark'), (dark, 'dark')): m = CL.zone(m, f, n, 0)
        m = CL.finish(m, [], 3.4e-3, .55, (SH.BODY, TAB), True, np.ones(len(m.f)), bw=2.); m.at = dict(ci=np.round(m.at['ci'])); m.fa = {}
    finally: CL.PAL, CL.PART = pal, atl
    out = [(m, True)]
    for h in houses(True): V, A = simplify(h.v, h.f, h.n, 0, 6e-3, .5, 2., sym=False)[:2]; out.append((col(Mesh(V, A), 'dark'), True))
    q = lambda P, n, two=True: out.append((col(plate(outline([(a, b, 0) for a, b in P], 0, 9), .018, lambda Q: np.stack([Q[:, 0], np.full(len(Q), .069), Q[:, 1]], 1), 1., 1), n), two))
    q([(0, -2.326), (.50, -2.326), (.70, -2.252), (.878, -2.032), (.952, -1.690), (.520, -1.690), (.520, -.985), (.965, -.985), (.972, 1.010), (.520, 1.010), (.520, 1.30), (0, 1.30)], 'carbon')
    b = lambda x0, x1, y0, y1, z0, z1, n, two: out.append((col(box(x1 - x0, y1 - y0, z1 - z0, .002, 0).xf(T4(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))), n), two))
    b(0, .500, .10, .57, 1.315, 1.33, 'dark', True); b(0, .575, .285, .300, 1.33, 1.985, 'carbon', True); b(.575, .585, .09, .300, 1.62, 1.985, 'carbon', True); b(.264, .380, .380, .420, 1.835, 1.856, 'rain', True); b(-.062, .062, .477, .523, 1.825, 1.846, 'rain', False)
    up, lo = FT.section(5); s = np.r_[up, lo[::-1]]; x = (-.98, .98); g = grid(np.stack([np.stack([np.full(len(s), a), s[:, 1], s[:, 0]], 1) for a in x]), cv=True); c = np.array([0, .80, 2.20]); out.append((col(g if ((g.v - c) * g.n * (0, 1, 1)).sum(1).mean() > 0 else g.flip(), 'orange'), False))
    out.append((col(plate(outline([(1.925, .758, 0), (1.950, .797, 0), (2.150, .864, 0), (2.420, .894, 0), (2.485, .668, 0), (2.450, .633, 0), (2.150, .652, 0), (1.942, .722, 0)], 0, 9), .010, lambda Q: np.stack([np.full(len(Q), .9845), Q[:, 1], Q[:, 0]], 1), 1., 1), 'orange'), True)); b(.144, .156, .52, .76, 1.84, 2.17, 'carbon', True); b(.690, .860, .835, .915, -1.335, -1.230, 'orange', True); b(.775, .800, .66, .84, -1.325, -1.27, 'orange', True)
    out = [(m, 0, two) for m, two in out]
    for front in (True, False):
        i = 0 if front else 2; t = RM.tyre(front, 20, 1); xr, xh = RM.GEO[front]; L = [(t, 'tyre')]; w = RM.SIZE[front][2]; L.append((lathe([(.246, w - .02), (.246, w - .008), (.230, w - .010), (.210, xr - .02)], 16), 'rim'))
        if front: L += [(lathe([(.210, xr), (.131, xr)], 16), 'gold'), (lathe([(.131, xr), (.064, xr)], 14), 'white'), (lathe([(.064, xr), (0, xr - .02)], 8), 'dark')]
        else: L += [(lathe([(.210, xr), (.150, xr - .005), (.060, xh)], 16), 'gold'), (lathe([(.060, xh + .005), (0, xh)], 8), 'dark')]
        for side in (0, 1):
            M = T4(((D.TF if front else D.TR) / 2, D.RF if front else D.RR, D.ZF if front else D.ZR)); put = lambda m: m.xf(M) if side else m.xf(M).mirror(); [out.append((col(put(q), n), RM.WH + i + side, False)) for q, n in L]
    return out
