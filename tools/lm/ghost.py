"""Ghost and distant car: the same shape in one coarse mesh without cabin (under 10,000 triangles)."""
from body import *
import rims as RM
MATS = [('orange', '#ff5206', .34, 0), ('green', '#00853a', .34, 0), ('white', '#f6f7f4', .4, 0), ('glass', '#0a0d10', .08, 0), ('dark', '#08080a', .8, 0), ('carbon', '#15161a', .5, .1), ('tyre', '#141415', .85, 0), ('gold', '#b98a3e', .35, .9), ('lamp', '#c9ced4', .2, .6), ('rain', '#5a0508', 1., 0), ('num', '#0a0a0c', .5, 0)]
I = {m[0]: i for i, m in enumerate(MATS)}
def col(m, n): m.fa = {}; m.at = {}; m.set('ci', float(I[n])); return m
def build(fast=False):
    pal, atl = CL.PAL, CL.PART; CL.PAL = I; CL.PART = dict(skin=0)
    try:
        m = CL.start(dense(SH.BODY, *BOX, .020, drop=[O_LOW, O_TAIL, O_FW, O_RW]), 'orange'); m = CL.zone(m, mountains, 'green', 0); m = CL.zone(m, lambda P: windows(P) + .006, 'glass', 0); m = CL.zone(m, O_LAMP, 'lamp', 0); m = CL.zone(m, lambda P: mx(O_MOUTH(P), O_VENT(P)), 'dark', 0)
        m = CL.finish(m, [], 3.2e-3, .55, (SH.BODY, TAB), True, np.ones(len(m.f)), bw=2.); m.at = dict(ci=np.round(m.at['ci'])); m.fa = {}
    finally: CL.PAL, CL.PART = pal, atl
    out = [(m, True)]
    for h in houses(True): V, A = simplify(h.v, h.f, h.n, 0, 6e-3, .5, 2., sym=False)[:2]; out.append((col(Mesh(V, A), 'dark'), True))
    out.append((col(plate(outline([(0, -2.311, 0), (.62, -2.278, 0), (.955, -2.09, 0), (.992, -1.70, 0), (.500, -1.70, 0), (.500, -.955, 0), (.96, -.955, 0), (.985, .925, 0), (.512, .925, 0), (.512, 1.62, 0), (0, 1.62, 0)], 0, 9), .018, lambda Q: np.stack([Q[:, 0], np.full(len(Q), .069), Q[:, 1]], 1), 1., 1), 'carbon'), True))
    b = lambda x0, x1, y0, y1, z0, z1, n, two: out.append((col(box(x1 - x0, y1 - y0, z1 - z0, .002, 0).xf(T4(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))), n), two))
    b(0, .505, .10, .64, 1.60, 1.62, 'dark', True); b(-.975, .975, .800, .830, 2.09, 2.37, 'orange', False); b(-.975, .975, .845, .880, 2.36, 2.46, 'orange', False); b(.976, .986, .67, .925, 2.05, 2.47, 'green', True); b(.394, .406, .60, .80, 1.85, 2.25, 'carbon', True); b(-.05, .05, .36, .42, 2.20, 2.22, 'rain', False)
    out = [(m, 0, two) for m, two in out]
    for front in (True, False):
        i = 0 if front else 2; t = RM.tyre(front, 20, 1); xr, xh = RM.GEO[front]; r = lathe([(.060, xh), (.150, (xh + xr) / 2), (.236, xr + .010)][::-1], 16); s = lathe([(.0, xh + .02), (.06, xh + .012), (.06, xh)][::-1], 8)
        for side in (0, 1):
            M = T4(((D.TF if front else D.TR) / 2, D.RF if front else D.RR, D.ZF if front else D.ZR)); put = lambda m: m.xf(M) if side else m.xf(M).mirror(); [out.append((col(put(q), n), RM.WH + i + side, False)) for q, n in ((t, 'tyre'), (r, 'gold'), (s, 'dark'))]
    return out
