"""Wheels, brakes and uprights of the Le Mans car. Made in the wheel frame: axle = x, outside = +x, origin in the middle of the tyre."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(HERE, '../car')) if p not in sys.path]
import numpy as np
from numba import njit
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from geo import *
import body, trim, dims as D
from trim import sw, region
FRAME, UP, WH, SP = 0, 1, 5, 9                                # bones: car, 4 uprights, 4 wheels, 4 sets of spokes (hidden at speed); order FL FR RL RR
def bone(m, a): m.at['bone'] = np.tile([a, a, 0.], (len(m.v), 1)); return m
SIZE = {True: (D.RF, .1320, .1500), False: (D.RR, .1585, .1775)}   # radius, half width of the tread, half width overall
RB = .2365                                                    # radius of the rim's edge (18 inch)

def tyre(front, seg=72, lod=0):
    """v in the tyre texture: 0..0.46 side wall from the tread edge to the rim, 0.5..1 across the tread."""
    R, wt, wb = SIZE[front]; H = R - RB; crown = lambda x: R - .0030 * (x / wt) ** 2 - .0016 * (x / wt) ** 6
    side = CubicSpline(range(9), np.array([(crown(wt), wt), (R - .0125, wt + .0085), (R - .16 * H - .010, wb - .0045), (R - .34 * H - .006, wb - .0005), (R - .52 * H, wb), (R - .70 * H, wb - .0035), (R - .85 * H, wb - .0105), (RB + .0035, wb - .0190), (RB - .0060, wb - .0235)]))
    P = [(r, -x) for r, x in side([0, 1.7, 4, 8] if lod else [0, 1.2, 2.8, 4.6, 6.4, 8])[::-1]] + [(crown(x), x) for x in ((-.5 * wt, .5 * wt) if lod else (-.72 * wt, -.36 * wt, 0, .36 * wt, .72 * wt))] + [tuple(p) for p in side([0, 1.7, 4, 8] if lod else [0, .6, 1.4, 2.4, 3.6, 5, 6.2, 7.2, 8])]; m = lathe(P, seg)
    r = np.hypot(m.v[:, 1], m.v[:, 2]); x = m.v[:, 0]; ax = np.abs(x); q = side(np.linspace(0, 8, 400)); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; _, i = cKDTree(q).query(np.stack([r, ax], 1)); on = (ax <= wt + 1e-9) & (r > R - .03); m.at['uv'][:, 1] = np.where(on, .5 + .5 * (x + wt) / (2 * wt), l[i] / l[-1] * .46)
    f = m.f; t = on[f].all(1); k = np.unique(f[~t][on[f[~t]]]); new = np.arange(len(m.v)); new[k] = len(m.v) + np.arange(len(k)); return Mesh(np.r_[m.v, m.v[k]], np.r_[f[t], new[f[~t]]], np.r_[m.n, m.n[k]], uv=np.r_[m.at['uv'], np.stack([m.at['uv'][k, 0], np.zeros(len(k))], 1)]).trim()

NS = 8                                                        # spokes, each one opens into a fork
GEO = {True: (.1130, .0880), False: (.1360, .0640)}           # x of the spokes at the rim and at the hub
@njit
def _rim(x, y, z, T):
    N, xr, xh = T[0], T[1], T[2]; r = math.sqrt(y * y + z * z) + 1e-9; a = math.atan2(z, y); s = 2 * math.pi / N; a = a - s * math.floor(a / s + .5); t = abs(math.sin(a)) * r
    u = clamp((r - .050) / .165, 0., 1.); xf = xh + (xr - xh) * (.30 * u + .70 * u * u); dp = .030 - .013 * u; sp = .0385 * sst(.105, .222, r); w = .0128 - .0060 * sst(.07, .15, r)
    q1 = abs(t - sp) - w; q2 = abs(x - xf + dp / 2) - dp / 2; d = smax(q1, q2, .007); d = smax(d, r - .218, .002); d = smax(d, .036 - r, .002)
    hub = smax(r - .060, abs(x - xh + .014) - .022, .010); d = smin(d, hub, .016); ring_ = smax(abs(r - .2150) - .0075, abs(x - xr + .010) - .013, .004); d = smin(d, ring_, .009); d = smax(d, .036 - r, .004)
    pk = math.sqrt(((r - .0790) * .55) ** 2 + (r * math.sin(abs(a) - s / 2)) ** 2) - .0085; return smax(d, -pk, .004)
RIM = vec(_rim)
@njit
def _nut(x, y, z, T):
    r = math.sqrt(y * y + z * z); a = math.atan2(z, y); s = 2 * math.pi / 6; a = a - s * math.floor(a / s + .5); d = smax(smax(r * math.cos(a) - .0315, r - .0345, .002), abs(x - .012) - .020, .004); fl = smax(r - .044, abs(x + .002) - .006, .003); d = smin(d, fl, .003); return smax(d, -smax(r - .0205, -x + .008, .003), .003)
NUT = vec(_nut)
def rim(front, seg=56):
    """Spokes (gold, replaced by a veil at speed), polished rim with its bolts, centre nut."""
    xr, xh = GEO[front]; T = np.array([float(NS), xr, xh]); wb = SIZE[front][2]; f = sdf_mesh(RIM, T, (xh - .050, -.23, -.23), (xr + .010, .23, .23), .0024, err=7e-4, maxlen=.07); f.set('uv', sw('bronze'))
    b = lathe([(.2300, -wb + .020), (.2160, -wb + .034), (.2110, -.060), (.2110, xr - .034), (.2215, xr - .012), (.2235, xr + .004), (.2262, wb - .0330), (.2290, wb - .0255), (.2330, wb - .0215), (.2372, wb - .0215), (.2392, wb - .0245), (.2388, wb - .0290)][::-1], seg); b.set('uv', sw('chrome'))
    n = sdf_mesh(NUT, T, (-.012, -.05, -.05), (.036, .05, .05), .0013, err=3.6e-4, maxlen=.03).xf(T4((xh + .010, 0, 0))); n.set('uv', sw('redmetal')); a = (np.arange(NS * 3) + .5) * math.tau / (NS * 3); k = 6; q = np.arange(k) * math.tau / k; out = [b, n]
    for t in a: c = np.array([0, math.cos(t), math.sin(t)]) * .2150; P = np.stack([0 * q, np.cos(q) * .0042, np.sin(q) * .0042], 1) + c + (xr + .0036, 0, 0); m = Mesh(np.r_[P, [c + (xr + .0052, 0, 0)]], [[i, (i + 1) % k, k] for i in range(k)], np.tile([1., 0, 0], (k + 1, 1))); m.set('uv', sw('alu')); out.append(m)
    return f, join(out)
def veil(front, seg=30):
    """Stand-in for the spokes at speed; cov = share of the circle that they cover."""
    xr, xh = GEO[front]; rr = np.array([.036, .060, .0615, .085, .11, .14, .17, .2075]); u = np.clip((rr - .05) / .165, 0, 1); xf = xh + (xr - xh) * (.30 * u + .70 * u * u) - .002; s = np.clip((rr - .07) / .08, 0, 1); w = .0128 - .0060 * s * s * (3 - 2 * s); n = np.where(rr > .135, 2, 1); cov = np.minimum(1, NS * n * 2 * w / (2 * math.pi * rr)); cov[rr < .061] = 1.; m = lathe(np.stack([rr, xf], 1)[::-1], seg); r = np.hypot(m.v[:, 1], m.v[:, 2]); m.at['cov'] = np.interp(r, rr, cov)[:, None]; return m
def brake(front):
    """Disc with its bell (turning), caliper and dark back plate (standing)."""
    s = .020 if front else .010; ro = .180 if front else .172; disc = lathe([(.112, s - .016), (ro, s - .016), (ro, s - .016), (ro, s + .016), (ro, s + .016), (.112, s + .016), (.112, s + .016), (.112, s - .016)], 56); disc.set('uv', region('disc', np.stack([disc.at['uv'][:, 0] * 6 % 1.0001, (np.hypot(disc.v[:, 1], disc.v[:, 2]) - .110) / (ro - .108)], 1)))
    bell = lathe([(.034, s + .050), (.066, s + .046), (.090, s + .022), (.113, s + .014), (.113, s - .012)][::-1], 40); bell.set('uv', sw('darkmetal')); back = lathe([(.030, s - .070), (.150, s - .066), (.186, s - .050), (.190, s - .030), (.186, s - .028), (.180, s - .046), (.146, s - .060), (.03, s - .064)], 34); back.set('uv', sw('carbonblack'))
    @njit
    def cal(x, y, z, T):
        r = math.sqrt(y * y + z * z); a = math.atan2(y, z); w = (abs(a - T[1]) - .52) * r; d = smax(smax(r - T[2] - .012, T[2] - .062 - r, .008), smax(abs(x - T[0]) - .044, w, .012), .010); return smax(d, -smax(abs(x - T[0]) - .0185, r - T[2] - .003, .004), .004)
    c = sdf_mesh(vec(cal), np.array([s, .30 if not front else 2.85, ro]), (s - .06, -.21, -.21), (s + .06, .21, .21), .0036, err=8e-4, maxlen=.05); c.set('uv', sw('red')); return join([disc]), bell, join([back, c])
def parts(fast=False):
    """[(group, mesh, bone, glow slot)] of all four wheels in the frame of the car."""
    out = []
    for front in (True, False):
        t = tyre(front, 64 if fast else 84); f, b = rim(front); v = veil(front); disc, bell, fix = brake(front); v.at['uv'] = np.c_[v.at.pop('cov'), np.ones(len(v.v))]
        for side in (0, 1):
            i = (0 if front else 2) + side; M = T4(((D.TF if front else D.TR) / 2, D.RF if front else D.RR, D.ZF if front else D.ZR)); put = lambda m: (lambda q: q if side else q.mirror())(m.xf(M))
            for g, m, b_, gl in (('tyre', t, WH + i, 0), ('trim', f, SP + i, 0), ('trim', b, WH + i, 0), ('clear', v, WH + i, 0), ('trim', disc, WH + i, 1 + i), ('trim', bell, WH + i, 0), ('trim', fix, UP + i, 0)):
                q = put(m)
                if g == 'tyre' and not side: q.at['uv'] = q.at['uv'] * (-1, 1) + (1, 0)          # mirrored wheel: turn the texture round, so that the words read normally from outside
                out.append((g, q, b_, gl))
    return out
