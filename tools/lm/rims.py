"""Wheels, brakes and uprights of the endurance car. Made in the wheel frame: axle = x, outside = +x, origin in the middle of the tyre."""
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
SIZE = {True: (D.RF, .1370, .1500), False: (D.RR, .1620, .1775)}   # radius, half width of the tread, half width overall
RB = .2485                                                    # radius of the rim's edge
SIDE, FACE, TREAD = (0, .46), (.50, .78), (.82, 1.)           # shares of the height of the tyre texture: side wall from the tread edge to the rim, cover disc of the front wheel from .066 to .208 m, tread

def tyre(front, seg=72, lod=0):
    R, wt, wb = SIZE[front]; H = R - RB; crown = lambda x: R - .0030 * (x / wt) ** 2 - .0016 * (x / wt) ** 6
    side = CubicSpline(range(9), np.array([(crown(wt), wt), (R - .0125, wt + .0085), (R - .16 * H - .010, wb - .0045), (R - .34 * H - .006, wb - .0005), (R - .52 * H, wb), (R - .70 * H, wb - .0035), (R - .85 * H, wb - .0105), (RB + .0035, wb - .0190), (RB - .0060, wb - .0235)]))
    P = [(r, -x) for r, x in side([0, 1.7, 4, 8] if lod else [0, 1.2, 2.8, 4.6, 6.4, 8])[::-1]] + [(crown(x), x) for x in ((-.5 * wt, .5 * wt) if lod else (-.72 * wt, -.36 * wt, 0, .36 * wt, .72 * wt))] + [tuple(p) for p in side([0, 1.7, 4, 8] if lod else [0, .6, 1.4, 2.4, 3.6, 5, 6.2, 7.2, 8])]; m = lathe(P, seg)
    r = np.hypot(m.v[:, 1], m.v[:, 2]); x = m.v[:, 0]; ax = np.abs(x); q = side(np.linspace(0, 8, 400)); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; _, i = cKDTree(q).query(np.stack([r, ax], 1)); on = (ax <= wt + 1e-9) & (r > R - .03); m.at['uv'][:, 1] = np.where(on, TREAD[0] + (TREAD[1] - TREAD[0]) * (x + wt) / (2 * wt), l[i] / l[-1] * SIDE[1])
    f = m.f; t = on[f].all(1); k = np.unique(f[~t][on[f[~t]]]); new = np.arange(len(m.v)); new[k] = len(m.v) + np.arange(len(k)); return Mesh(np.r_[m.v, m.v[k]], np.r_[f[t], new[f[~t]]], np.r_[m.n, m.n[k]], uv=np.r_[m.at['uv'], np.stack([m.at['uv'][k, 0], np.zeros(len(k))], 1)]).trim()

# front: a flat disc covers the wheel and turns with it. rear: five wide spokes deep inside a polished rim
NS, WS = 5, .0300; GEO = {True: (.1520, .1000), False: (.0900, .0340)}           # spokes, half their width; x of the face at the rim and at the hub
@njit
def _rim(x, y, z, T):
    N, xr, xh = T[0], T[1], T[2]; r = math.sqrt(y * y + z * z) + 1e-9; a = math.atan2(z, y); s = 2 * math.pi / N; a = a - s * math.floor(a / s + .5); t = abs(math.sin(a)) * r
    u = clamp((r - .052) / .110, 0., 1.); xf = xh + (xr - xh) * u ** 1.25; d = abs(x - xf + .0110) - .0110; d = smax(d, r - .1955, .0025); hole = smax(smax(r - .1565, WS - t, .034), .062 - r, .012); d = smax(d, -hole, .0065)
    hub = smax(r - .0590, abs(x - xh + .012) - .0190, .008); d = smin(d, hub, .012); return smax(d, .0300 - r, .002)
RIM = vec(_rim)
def studs(n, r, x, k=6, w=.0042, h=.0016, name='darkmetal', shift=.5):
    """Ring of small screw heads, flat fans facing outwards."""
    out = []; q = np.arange(k) * math.tau / k
    for t in (np.arange(n) + shift) * math.tau / n: c = np.array([0, math.cos(t), math.sin(t)]) * r; P = np.stack([0 * q, np.cos(q) * w, np.sin(q) * w], 1) + c + (x, 0, 0); m = Mesh(np.r_[P, [c + (x + h, 0, 0)]], [[i, (i + 1) % k, k] for i in range(k)], np.tile([1., 0, 0], (k + 1, 1))); m.set('uv', sw(name)); out.append(m)
    return join(out)
def turned(P, seg, name): m = lathe(P, seg); m.set('uv', sw(name)); return m          # profile (r, x) from the outside inwards: its face looks outwards
def cover(seg):
    """Cover disc of a front wheel: its picture lies in the tyre texture (v by the radius), so that it smears at speed like the words of the tyre."""
    x = GEO[True][0]; m = lathe([(.2080, x - .006), (.2080, x - .0006), (.2074, x), (.1330, x), (.0665, x)], seg); r = np.hypot(m.v[:, 1], m.v[:, 2]); m.at['uv'][:, 1] = FACE[0] + (FACE[1] - FACE[0]) * np.clip((r - .066) / .142, .004, .996); return m
def rim(front, seg=56):
    """What turns with the wheel: (spokes, replaced by a veil at speed, or None), the rest."""
    xr, xh = GEO[front]; wb = SIZE[front][2]; T = np.array([float(NS), xr, xh])
    if front:
        x = xr; b = turned([(.2440, wb - .036), (.2490, wb - .030), (.2490, wb - .013), (.2472, wb - .0085), (.2390, wb - .0080), (.2316, wb - .0105), (.2288, wb - .0170), (.2276, wb - .0400)], seg, 'chrome'); g = turned([(.2278, wb - .0390), (.1950, wb - .0400)], seg, 'black')
        c = turned([(.0668, x + .0002), (.0655, x - .0030), (.0560, x - .0480), (.0560, x - .0480), (.0500, x - .0490)], 28, 'white'); h = turned([(.0520, x - .0486), (.0500, x - .0330), (.0465, x - .0300), (.0465, x - .0300), (.0360, x - .0290), (.0340, x - .0210), (.0290, x - .0200), (.0290, x - .0200), (.0235, x - .0220), (.0215, x - .0700)], 26, 'darkmetal'); e = turned([(.0220, x - .066), (0, x - .067)], 14, 'hole')
        back = turned([(.2130, -.052), (.2130, x - .030), (.2130, x - .030), (.0600, x - .034)], 40, 'carbonblack').flip(); o = turned([(.2110, .1000), (.2110, -.060), (.2160, -wb + .034), (.2300, -wb + .020)], 44, 'darkmetal'); return None, join([b, g, c, h, e, back, o, studs(24, .2185, wb - .0396, 5, .0028, .0010, 'alu')])
    f = sdf_mesh(RIM, T, (xh - .045, -.205, -.205), (xr + .008, .205, .205), .0024, err=6e-4, maxlen=.07); f.set('uv', sw('wheelgold'))
    b = turned([(.2440, wb - .036), (.2490, wb - .030), (.2490, wb - .0120), (.2468, wb - .0060), (.2405, wb - .0055), (.2362, wb - .0100), (.2340, wb - .0200), (.2325, wb - .0400), (.2325, wb - .0400), (.2240, wb - .0430), (.2205, wb - .0480), (.2190, xr + .0220), (.2165, xr + .0100), (.2120, xr + .0020), (.2075, xr - .0020), (.2065, xr - .0100), (.2065, xr - .0100), (.1900, xr - .0110)], seg, 'chrome')
    i = turned([(.2110, xr - .012), (.2110, -.060), (.2160, -wb + .034), (.2300, -wb + .020)], 44, 'darkmetal'); h = join([turned([(.0555, xh - .004), (.0555, xh + .0105), (.0535, xh + .0130), (.0470, xh + .0130), (.0460, xh + .0100)], 30, 'wheelgold'), turned([(.0462, xh + .0105), (.0455, xh + .0150), (.0400, xh + .0165), (.0330, xh + .0165), (.0285, xh + .0120), (.0270, xh - .0500)], 26, 'darkmetal')]); e = turned([(.0300, xh - .040), (0, xh - .041)], 16, 'hole'); return f, join([b, i, h, e, studs(30, .1815, xr + .0002)])
def veil(seg=30):
    """Stand-in for the spokes of a rear wheel at speed; cov = share of the circle that they cover."""
    xr, xh = GEO[False]; rr = np.array([.050, .066, .075, .090, .110, .130, .150, .158, .1955]); u = np.clip((rr - .052) / .110, 0, 1); xf = xh + (xr - xh) * u ** 1.25 - .002; cov = np.where((rr < .070) | (rr > .154), 1., np.minimum(1, NS * 2 * np.arcsin(np.minimum(WS / rr, 1)) / math.tau)); m = lathe(np.stack([rr, xf], 1)[::-1], seg); r = np.hypot(m.v[:, 1], m.v[:, 2]); m.at['cov'] = np.interp(r, rr, cov)[:, None]; return m
def brake(front):
    """Disc with its bell (turning), caliper and dark back plate (standing)."""
    s = .020 if front else -.046; ro = .180 if front else .172; disc = lathe([(.112, s - .016), (ro, s - .016), (ro, s - .016), (ro, s + .016), (ro, s + .016), (.112, s + .016), (.112, s + .016), (.112, s - .016)], 56); disc.set('uv', region('disc', np.stack([disc.at['uv'][:, 0] * 6 % 1.0001, (np.hypot(disc.v[:, 1], disc.v[:, 2]) - .110) / (ro - .108)], 1)))
    bell = lathe([(.034, s + .050), (.066, s + .046), (.090, s + .022), (.113, s + .014), (.113, s - .012)][::-1], 40); bell.set('uv', sw('darkmetal')); back = lathe([(.030, s - .070), (.150, s - .066), (.186, s - .050), (.190, s - .030), (.186, s - .028), (.180, s - .046), (.146, s - .060), (.03, s - .064)], 34); back.set('uv', sw('carbonblack'))
    @njit
    def cal(x, y, z, T):
        r = math.sqrt(y * y + z * z); a = math.atan2(y, z); w = (abs(a - T[1]) - .52) * r; d = smax(smax(r - T[2] - .012, T[2] - .062 - r, .008), smax(abs(x - T[0]) - .044, w, .012), .010); return smax(d, -smax(abs(x - T[0]) - .0185, r - T[2] - .003, .004), .004)
    c = sdf_mesh(vec(cal), np.array([s, .30 if not front else 2.85, ro]), (s - .06, -.21, -.21), (s + .06, .21, .21), .0036, err=8e-4, maxlen=.05); c.set('uv', sw('red')); return join([disc]), bell, join([back, c])
def parts(fast=False):
    """[(group, mesh, bone, glow slot)] of all four wheels in the frame of the car."""
    out = []
    for front in (True, False):
        t = tyre(front, 64 if fast else 84); f, b = rim(front); disc, bell, fix = brake(front); L = [('tyre', t, WH, 0), ('trim', b, WH, 0), ('trim', disc, WH, 1), ('trim', bell, WH, 0), ('trim', fix, UP, 0)]
        if front: L.append(('tyre', cover(64), WH, 0))
        else: v = veil(); v.at['uv'] = np.c_[v.at.pop('cov'), np.ones(len(v.v))]; L += [('trim', f, SP, 0), ('clear', v, WH, 0)]
        for side in (0, 1):
            i = (0 if front else 2) + side; M = T4(((D.TF if front else D.TR) / 2, D.RF if front else D.RR, D.ZF if front else D.ZR)); put = lambda m: (lambda q: q if side else q.mirror())(m.xf(M))
            for g, m, b_, gl in L:
                q = put(m)
                if g == 'tyre' and not side: q.at['uv'] = q.at['uv'] * (-1, 1) + (1, 0)          # mirrored wheel: turn the texture round, so that the words read normally from outside
                out.append((g, q, b_ + i, gl and gl + i))
    return out
