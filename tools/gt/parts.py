"""Everything of the GT car that is not skin: wheels, floor, wings, lamps, small parts. parts(), wheels() -> [(group, mesh, bone, glow slot, both sides)]; group 'paint:<slot>' = painted, 'thin' = carbon that casts no soft shade on the skin that it stands in."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(HERE, '../car')) if p not in sys.path]
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from geo import *
import trim, dims as D, shape as S
UP, WH, SP = 1, 5, 9                                          # bones: 0 car, 4 uprights, 4 wheels, 4 sets of spokes (hidden at speed); order FL FR RL RR
SW = {k: v for k, v in trim.SW.items() if k not in ('gold', 'nut', 'caliper', 'wood', 'tcam', 'soot', 'kevlar')}; SW.update(bronze=('#b98a4a', .30, .85), calred=('#d8432f', .40, .1), interior=('#0b0b0d', .85, 0), plate=('#15161a', .45, .2), lamp=('#f4f1ea', .35, 0), tailred=('#4a0506', .30, 0))
NAMES = list(SW); assert len(NAMES) <= 48
def sw(n): i = NAMES.index(n); return np.array([(i % trim.PER + .5) * trim.CELL / trim.SIZE, 1 - (i // trim.PER + .5) * trim.CELL / trim.SIZE])
def dye(m, n): return m.set('uv', sw(n))
def turned(P, seg, n): return dye(lathe(P, seg), n)           # profile (radius, x)
SIZE = {True: (D.RF, .1380, D.BF / 2), False: (D.RR, .1500, D.BR / 2)}; RB = .2465          # radius, half width of the tread, half width overall; radius of the rim's edge (18 inches)
def tyre(front, seg=80, lod=0):
    """The texture is the one of the endurance car (slick() in js/car/lm.js): v 0 to .46 side wall from the tread edge to the rim, .82 to 1 across the tread."""
    R, wt, wb = SIZE[front]; H = R - RB; crown = lambda x: R - .0030 * (x / wt) ** 2 - .0016 * (x / wt) ** 6
    side = CubicSpline(range(9), np.array([(crown(wt), wt), (R - .0115, wt + .0065), (R - .16 * H - .010, wb - .0045), (R - .34 * H - .006, wb - .0005), (R - .52 * H, wb), (R - .70 * H, wb - .0035), (R - .85 * H, wb - .0105), (RB + .0035, wb - .0180), (RB - .0060, wb - .0225)]))
    P = [(r, -x) for r, x in side([0, 1.7, 4, 8] if lod else [0, 1.2, 2.8, 4.6, 6.4, 8])[::-1]] + [(crown(x), x) for x in ((-.5 * wt, .5 * wt) if lod else (-.72 * wt, -.36 * wt, 0, .36 * wt, .72 * wt))] + [tuple(p) for p in side([0, 1.7, 4, 8] if lod else [0, .6, 1.4, 2.4, 3.6, 5, 6.2, 7.2, 8])]; m = lathe(P, seg)
    r = np.hypot(m.v[:, 1], m.v[:, 2]); x = m.v[:, 0]; ax = np.abs(x); q = side(np.linspace(0, 8, 400)); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; _, i = cKDTree(q).query(np.stack([r, ax], 1)); on = (ax <= wt + 1e-9) & (r > R - .03); m.at['uv'][:, 1] = np.where(on, .82 + .18 * (x + wt) / (2 * wt), l[i] / l[-1] * .46)
    f = m.f; t = on[f].all(1); k = np.unique(f[~t][on[f[~t]]]); new = np.arange(len(m.v)); new[k] = len(m.v) + np.arange(len(k)); return Mesh(np.r_[m.v, m.v[k]], np.r_[f[t], new[f[~t]]], np.r_[m.n, m.n[k]], uv=np.r_[m.at['uv'], np.stack([m.at['uv'][k, 0], np.zeros(len(k))], 1)]).trim()
NS = 12; ARM = lambda q: .066 - .056 * q ** 1.7               # six forks of two arms; how deep they lie behind the outer face from the hub (0) to the rim (1)
def wheel(front):
    """In the frame of the wheel (axle x, outside +x): [(group, mesh, bone, glow)]."""
    R, wt, wb = SIZE[front]; f = wb * .925; out = [('tyre', tyre(front), WH, 0)]
    out.append(('trim', turned([(.2400, f - .012), (.2475, f - .004), (.2475, f + .0040), (.2450, f + .0070), (.2400, f + .0050), (.2330, f - .004), (.2280, f - .016), (.2240, f - .040), (.2160, f - .100), (.2200, -wb * .80), (.2420, -wb * .85)], 68, 'bronze'), WH, 0)); arms = []
    for i in range(NS // 2):
        a = 2 * math.pi * i / (NS // 2) + .1
        for s in (-1, 1): q = np.linspace(0, 1, 9); rad = .046 + .186 * q; ang = a + s * (.035 + .205 * np.clip((q - .12) / .88, 0, 1) ** 1.25); P = np.stack([f - ARM(q), np.sin(ang) * rad, np.cos(ang) * rad], 1); arms.append(sweep(P, np.array([(-.0125, -.016), (.0125, -.016), (.0095, .013), (-.0095, .013)]), up=(1, 0, 0), scale=np.linspace(1.12, .86, 9)))
    out.append(('trim', dye(join(arms), 'bronze'), SP, 0)); rr = np.array([.050, .070, .100, .140, .180, .215, .232]); v = lathe(np.stack([rr, f - ARM((rr - .046) / .186) + .010], 1)[::-1], 34); v.at['uv'] = np.stack([np.interp(np.hypot(v.v[:, 1], v.v[:, 2]), rr, np.minimum(1, NS * .0235 / (2 * math.pi * rr))), np.ones(len(v.v))], 1); out.append(('clear', v, WH, 0))
    out.append(('trim', turned([(.0680, f - .090), (.0640, f - .058), (.0540, f - .050), (.0540, f - .050), (.0330, f - .048)], 30, 'bronze'), WH, 0)); out.append(('trim', turned([(.0340, f - .052), (.0330, f - .030), (.0290, f - .026), (.0290, f - .026), (.0180, f - .026), (.0165, f - .034), (0, f - .034)], 18, 'redmetal' if front else 'bluemetal'), WH, 0))
    ro = .195 if front else .185; x0, x1 = f - .160, f - .125; d = lathe([(.108, x0), (ro, x0), (ro, x0), (ro, x1), (ro, x1), (.108, x1), (.108, x1), (.108, x0)], 52); d.set('uv', trim.region('disc', np.stack([d.at['uv'][:, 0] * 6 % 1.0001, (np.hypot(d.v[:, 1], d.v[:, 2]) - .106) / (ro - .104)], 1))); out.append(('trim', d, WH, 1)); out.append(('trim', turned([(.110, x1 - .008), (.106, x1 + .004), (.080, x1 + .018), (.064, f - .088)], 34, 'darkmetal'), WH, 0))
    b = np.linspace(-.55, .55, 9) + (0 if front else math.pi); c = np.stack([np.full(9, (x0 + x1) / 2), np.sin(b) * .168, np.cos(b) * .168], 1); out.append(('trim', dye(sweep(c, np.array([(-.040, -.031), (-.032, -.038), (.032, -.038), (.040, -.031), (.040, .031), (.032, .038), (-.032, .038), (-.040, .031)]), up=(1, 0, 0)), 'calred'), UP, 0))
    out.append(('trim', turned([(.2200, f - .168), (0, f - .170)], 34, 'interior'), UP, 0)); return out
def wheels():
    out = []
    for front in (True, False):
        for side in (0, 1):
            i = (0 if front else 2) + side; M = T4(((D.TF if front else D.TR) / 2, D.RF if front else D.RR, D.ZF if front else D.ZR))
            for g, m, b, gl in wheel(front):
                q = m.xf(M); q = q if side else q.mirror()
                if g == 'tyre' and not side: q.at['uv'] = q.at['uv'] * (-1, 1) + (1, 0)          # mirrored wheel: turn the texture round, so that the words read normally from outside
                out.append((g, q, b + i, gl and gl + i, False))
    return out
# ------------------------------------------------------------------ boards
def slab(p2, t, place, r=.02, step=.06, edge=1): return plate(outline(p2, r, step), t, place, step=step, edge=edge)
flat = lambda y: (lambda P: np.stack([P[:, 0], y(P) if callable(y) else np.full(len(P), y), P[:, 1]], 1)); wall = lambda x: (lambda P: np.stack([np.full(len(P), x), P[:, 1], P[:, 0]], 1)); facing = lambda z: (lambda P: np.stack([P[:, 0], P[:, 1], np.full(len(P), z)], 1))
DY = lambda z: .080 + .30 * np.clip((z - 1.38) / .90, 0, 1) ** 1.35
W = .955                                                      # half span of the rear wing
def blade(c, z0, y0, inc, th, cam, n=16):
    q = np.array(foil(n, th, cam), float).reshape(-1, 2); a, b = math.cos(inc), math.sin(inc); return loft([np.stack([np.full(len(q), x), y0 + q[:, 0] * c * b - q[:, 1] * c * a, z0 + q[:, 0] * c * a + q[:, 1] * c * b], 1) for x in np.linspace(-W, W, 5)], capbulge=0)
def parts():
    out = []; put = lambda g, m, both=True, glow=0: out.append((g, m, 0, glow, both)); C = lambda m, both=True: put('carbon', m, both); T = lambda n, m, both=True, glow=0: put('trim', dye(m, n), both, glow)
    nz = lambda x: np.interp(np.abs(x), np.arange(200) * .005, S.TAB[S.nF][1:201]); C(slab([(-.985, -1.62), *[(x, nz(x) - .075 + .05 * max(x - .8, 0)) for x in np.linspace(-.955, .955, 31)], (.985, -1.62)], .014, flat(.078), .01, .09), False)
    C(slab([(-1.62, .070), (-1.93, .070), (-1.90, .150), (-1.66, .205)], .008, wall(.985), .015)); C(slab([(0, -.84), (.955, -.84), (.968, -.70), (.968, .60), (.955, .82), (0, .82)], .016, flat(.074), .01, .4)); C(slab([(-.80, .066), (.78, .066), (.74, .150), (.50, .118), (-.40, .112), (-.76, .135)], .007, wall(.968), .015))
    for y0, z0, w0 in ((.440, -2.00, .11), (.300, -2.02, .13)): put('thin', slab([(0, 0), (w0 * .55, .06), (w0, .30), (w0 * .92, .33), (0, .33)], .006, lambda P: np.stack([.945 + .02 * P[:, 1] + P[:, 0] * .55, y0 + .42 * P[:, 1] + P[:, 0] * .12, z0 + P[:, 1]], 1), .012))
    C(slab([(0, .84), (.58, .84), (.58, 1.66), (.80, 1.70), (.80, 2.27), (0, 2.27)], .012, flat(lambda P: DY(P[:, 1])), .01, .09))
    for x in (.14, .36, .58, .795): zz = np.linspace(1.52, 2.30, 10); C(slab([(1.52, .076), (1.95, .110), (2.26, .215), (2.29, float(DY(2.29)) + .01), *[(z, float(DY(z)) + .004) for z in zz[-2:0:-1]]], .006, wall(x), .004, .12))
    T('interior', slab([(0, .30), (.84, .30), (.84, .52), (0, .52)], .01, facing(1.90), .01, .4))
    for y in np.linspace(.515, .745, 5): w = .66 + .10 * (y - .47) / .3; C(slab([(0, 0), (w, 0), (w, .06), (0, .06)], .007, lambda P: np.stack([P[:, 0], y + .25 * P[:, 1], 1.985 - .14 * (.8 - y) + P[:, 1]], 1), .004, .4))
    # wiper, tow straps, rain light, aerial, exhausts
    def glass_y(x, z):
        a, b = np.full(len(z), .5), np.full(len(z), 1.3)
        for _ in range(28): m = (a + b) / 2; i = S.BODY.pts(np.ascontiguousarray(np.stack([x, m, z], 1)), S.TAB) < 0; a = np.where(i, m, a); b = np.where(i, b, m)
        return a
    z = np.linspace(-.775, -.400, 9); x = np.linspace(.004, -.014, 9); b = np.stack([x, glass_y(x, z) + .009, z], 1); T('interior', sweep(b, superring(.0045, .0085, 8), up=(0, 1, .5)), False)          # blade on the glass, arm above it
    T('interior', sweep(smooth_path(np.array([(.075, .800, -.93), (.055, .866, -.830), (.020, b[3, 1] + .026, b[3, 2]), (b[4, 0], b[4, 1] + .013, b[4, 2])]), 10), ring(.0055, 6)), False); T('interior', slab([(-.052, .425), (.052, .425), (.052, .469), (-.052, .469)], .02, facing(2.050), .008, .1), False); T('tailred', slab([(-.044, .433), (.044, .433), (.044, .461), (-.044, .461)], .004, facing(2.0625), .004, .1), False, 5)
    T('interior', sweep(np.array([(.12, 1.150, .42), (.12, 1.20, .45), (.12, 1.25, .48)]), ring(.004, 6)), False); T('red', slab([(0, 0), (.034, 0), (.034, .078), (0, .078)], .004, lambda P: np.stack([-.31 + P[:, 0], .108 + .0 * P[:, 1], -2.262 - P[:, 1]], 1), .008, .1), False); T('red', slab([(0, 0), (.034, 0), (.034, .078), (0, .078)], .004, lambda P: np.stack([-.31 + P[:, 0], .432 + .0 * P[:, 1], 2.06 + P[:, 1]], 1), .008, .1), False)
    pipe = lathe([(0, 1.), (.17, 1.)][:0] or [(.0425, .02), (.0425, .168), (.0450, .172), (.0480, .168), (.0480, 0)], 26, 'x'); pipe.set('uv', trim.region('heat', np.stack([.25 + .7 * pipe.v[:, 0] / .172, np.full(len(pipe.v), .5)], 1))); put('trim', pipe.xf(T4((.075, .600, 1.93), ry=-math.pi / 2))); T('hole', lathe([(.0430, .03), (0, .03)], 16, 'x').xf(T4((.075, .600, 1.93), ry=-math.pi / 2)))
    # mirrors on two arms: a drop of carbon with a flat glass
    t = [(-.545, .30), (-.525, .55), (-.490, .80), (-.445, .96), (-.400, 1.), (-.372, 1.)]; q = superring(.086, .041, 20); C(loft([np.stack([.962 + q[:, 0] * s, .985 + q[:, 1] * s, np.full(20, z)], 1) for z, s in t])); T('mirror', slab([tuple(p) for p in superring(.080, .035, 20) + (.962, .985)], .002, facing(-.3705), .001, .4))
    for dz in (-.03, .05): C(sweep(np.array([(.722, .785, -.43 + dz), (.80, .865, -.44 + dz), (.90, .965, -.45 + dz * .6)]), ring(.007, 6)))
    # rear wing: main blade, flap, end plates, necks that carry it from above
    C(blade(.300, 2.000, 1.232, math.radians(7), .11, .09), False); put('paint:dark', blade(.115, 2.292, 1.290, math.radians(26), .10, .07), False)
    C(slab([(1.960, 1.150), (1.975, 1.262), (2.120, 1.290), (2.430, 1.352), (2.440, 1.320), (2.400, 1.105), (2.290, 1.080), (2.080, 1.128)], .008, wall(W + .003), .02))
    p = smooth_path(np.array([(1.66, .83), (1.72, 1.03), (1.83, 1.190), (1.96, 1.266), (2.08, 1.282), (2.17, 1.268)]), 18); q = np.gradient(p, axis=0); q /= np.linalg.norm(q, axis=1)[:, None]; n = np.stack([-q[:, 1], q[:, 0]], 1); w = np.interp(np.linspace(0, 1, 18), [0, .4, 1], [.085, .034, .020])[:, None]; C(plate(np.r_[p + n * w, (p - n * w)[::-1]], .012, wall(.36), step=.05, edge=1)); return out
