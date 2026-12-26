"""Bodywork of the Le Mans car "Adamello R4": the skin of shape.py with its openings, colour zones, panel gaps and pictures, the linings behind the openings, floor, wing, glass.
Everything is made for the right half and mirrored in bake.py. Uses the kernel of tools/car."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(HERE, '../car')) if p not in sys.path]
import numpy as np
from numba import njit, prange
from geo import *
import livery as CL, trim
from trim import sw, region
import shape as SH, dims as D
from shape import TAB, X, Y, Z, mn, _psd, shape2
for k, v in dict(satin=('#15161a', .44, .25), bronze=('#b98a3e', .27, 1), chrome=('#eceff2', .06, 1), heat=('#6e5a50', .38, .9), matt=('#0a0a0b', .80, 0), board=('#6e5029', .62, 0), baremetal=('#c6c5c1', .50, .40), framesteel=('#17181a', .50, .35), amber=('#d97a08', .22, 0), orangeplate=('#ff6408', .45, 0), wheelgold=('#a88c56', .42, .25), splitter=('#131416', .72, 0), liner=('#34353a', .80, 0), gearbox=('#57554f', .48, .7)).items(): trim.SW.setdefault(k, v)
trim.NAMES[:] = list(trim.SW)
mx = lambda *a: np.maximum.reduce([np.broadcast_to(q, np.shape(a[0])) for q in a])
tab = SH.tab

# ------------------------------------------------------------------ chart of the whole skin: (z, |x| - y) runs without a jump from the middle over the shoulder down to the sill; in the inlets it is taken from the outer skin
def _outer(P):
    """|x| of a point, in the side inlets that of the skin outside them."""
    a, y, z = X(P), Y(P), Z(P); q = SH.AIR.pts(np.ascontiguousarray(np.asarray(P, float)), TAB) < .010; w = a.copy()
    if q.any(): w[q] = np.maximum(a[q], _side_x(y[q], z[q], TAB))
    return w
@njit
def _side_x(y, z, T):
    out = np.empty(len(y))
    for i in range(len(y)): out[i] = SH.side_x(y[i], z[i], T)
    return out
def chart(P): P = np.ascontiguousarray(np.asarray(P, float).reshape(-1, 3)); return np.ascontiguousarray(np.stack([Z(P), _outer(P) - Y(P)], 1))
@njit(parallel=True)
def _march(o, d, T):
    """First point of the skin on every ray."""
    out = np.empty(len(o))
    for i in prange(len(o)):
        t = 0.
        for _ in range(600):
            e = SH._whole(o[i, 0] + d[0] * t, o[i, 1] + d[1] * t, o[i, 2] + d[2] * t, T)
            if e < 1e-5 or t > 3: break
            t += e * .8
        out[i] = t
    return o + np.outer(out, d)
def lift(c): c = np.asarray(c, float).reshape(-1, 2); return _march(np.stack([c[:, 1] + 1.15, np.full(len(c), 1.15), c[:, 0]], 1), np.array([-1., -1, 0]) / math.sqrt(2), TAB)
_dens = lambda p, h=.02: np.concatenate([np.linspace(a, b, max(int(np.linalg.norm(np.subtract(b, a)) / h), 1) + 1)[:-1] for a, b in zip(p[:-1], p[1:])] + [np.array([p[-1]], float)])
def above(*p): q = _dens(p); P = _march(np.stack([q[:, 0], np.full(len(q), 1.15), q[:, 1]], 1), np.array([0, -1., 0]), TAB); return np.stack([P[:, 2], P[:, 0] - P[:, 1]], 1)          # line given from above, (x, z)
def beside(*p): q = _dens(p); P = _march(np.stack([np.full(len(q), 1.15), q[:, 1], q[:, 0]], 1), np.array([-1., 0, 0]), TAB); return np.stack([P[:, 2], P[:, 0] - P[:, 1]], 1)        # line given from the side, (z, y)
class Seam:
    """A line on the skin through chart points: near(P) -> distance in metres (its sign tells the side) and the way along it."""
    def __init__(s, c):
        from scipy.spatial import cKDTree
        P = lift(_dens(c, .006)); w = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; q = np.arange(0, w[-1], .001); s.P = np.stack([np.interp(q, w, P[:, k]) for k in range(3)], 1); s.w = q; s.len = w[-1]; s.t = np.gradient(gaussian_filter1d(s.P, 4, axis=0, mode='nearest'), axis=0); s.t /= np.linalg.norm(s.t, axis=1)[:, None]; s.tree = cKDTree(s.P); s.c = chart(s.P); d = np.gradient(s.c, axis=0); s.n = np.stack([-d[:, 1], d[:, 0]], 1)
    def near(s, P, reach=.2):
        Q = np.abs(P) * (1, 0, 0) + P * (0, 1, 1); c = chart(P); w = _outer(Q); Q = np.c_[w, Q[:, 1:]]; d, i = s.tree.query(Q, distance_upper_bound=reach, workers=4); o = np.isinf(d); i[o] = 0; e = Q - s.P[i]; a = (e * s.t[i]).sum(1); d = np.where(o, 9., np.sqrt(np.maximum((e * e).sum(1) - a * a, 1e-14))); return d * np.where(((c - s.c[i]) * s.n[i]).sum(1) < 0, -1., 1.), s.w[i] + a
    def dist(s, P): return s.near(P)[0]

# ------------------------------------------------------------------ openings of the skin, positive inside, metres
_yes = lambda f, c: lambda P: np.where(c(P), f(P), -1.)
_arch = lambda c, *p: _yes(shape2(*p, r=.05), lambda P: (X(P) > .80) & (np.abs(Z(P) - c) < .45))
LIP = .014                                                    # the edge of the arches is rolled inwards; the outlines below are those of the skin, the visible edge lies LIP inside them
def _round(zc, yc, deg, mm, first, last):
    """Arch outline: radius of the visible edge round the hub (0 = forward, 90 = up, 180 = back; measured in two photos), with corners in front and behind."""
    from scipy.interpolate import PchipInterpolator
    a = np.radians(np.arange(deg[0], deg[-1] + .1, 4.)); r = PchipInterpolator(np.radians(deg), np.array(mm) * 1e-3)(a) + LIP; return _arch(zc, *first, *[(zc - math.cos(q) * w, yc + math.sin(q) * w, 0) for q, w in zip(a, r)], *last)
O_FW = _round(D.ZF, D.RF, (-6, 6, 18, 30, 42, 54, 66, 78, 90, 102, 114, 126, 138, 150, 162, 174), (339, 335, 334, 333, 334, 334, 333, 332, 331, 331, 331, 330, 329, 328, 329, 331), [(-1.679, -.02, 0), (-1.681, .160, .3)], [(-.987, .300, .1), (-.987, .249, .028), (-.860, .249, .010), (-.860, -.02, 0)])
O_RW = _round(D.ZR, D.RR, (0, 6, 18, 30, 42, 54, 66, 78, 90, 102, 114, 126, 138, 150, 162, 174), (401, 399, 389, 380, 374, 368, 363, 358, 355, 355, 356, 359, 363, 368, 377, 388), [(.958, -.02, 0), (.949, .090, .1), (.927, .195, .2), (.914, .290, .2)], [(1.736, .340, .1), (1.745, .300, .012), (1.745, -.02, 0)])
_low = lambda P: np.where((Z(P) > .985) & (Z(P) < 1.80) & (X(P) < .92), np.where(Z(P) < 1.592, .330, .302), .0865)
def O_LOW(P): return _low(P) - Y(P)
def O_HUB(P): return np.minimum(np.minimum(D.RR + .038 - np.hypot(Y(P) - D.RR, Z(P) - D.ZR), X(P) - .550), .936 - X(P))          # no skin where the rear tyre turns
def O_BAY(P): return np.minimum(np.minimum(X(P) - .498, 0) * 0 + (1.312 - Z(P)), .580 - Y(P))          # the front wall of the bay is left out, the dark parts of fittings.py stand there
_front = lambda f, z=-2.04: _yes(f, lambda P: (Z(P) < z) & (Y(P) < .32))
O_MOUTH = _front(shape2((-.432, .086, .012), (.432, .086, .012), (.434, .188, .030), (-.434, .188, .030), axes=(0, 1)))
O_DUCT = _front(shape2((.472, .110, .012), (.735, .116, .040), (.768, .138, .022), (.768, .188, .018), (.566, .196, .2), (.472, .192, .020), axes=(0, 1)))
_lens = shape2((.492, .216, .030), (.484, .280, .10), (.500, .452, .040), (.585, .486, .060), (.830, .490, .060), (.900, .448, .080), (.960, .400, 0), (.960, .212, 0), (.720, .211, .30), (.560, .207, .06), axes=(0, 1))
def O_LAMP(P): a = _lens(P); b = (-1.790 - Z(P) - .05 * (Y(P) - .3)) * .95; h = np.maximum(.030 - np.abs(a - b), 0) / .030; return np.where((Z(P) < -1.70) & (X(P) > .44), np.minimum(a, b) - h * h * .0075, -1.)
def rect2(xc, zc, a, b, r=.008, axes=(0, 2)): return shape2((xc - a, zc - b, r), (xc + a, zc - b, r), (xc + a, zc + b, r), (xc - a, zc + b, r), axes=axes)
_above = lambda f, y=.40: _yes(f, lambda P: Y(P) > y)
O_SLOT = _above(shape2((-.337, -1.768, .044), (.337, -1.768, .044), (.337, -1.677, .044), (-.337, -1.677, .044), axes=(0, 2)))
LOUV = [_above(rect2(xc, -1.246 + .036 * k, .054 if xc > .7 else .049, .0062, .0060), .5) for xc in (.803, .680) for k in range(8)]
O_EYE = _yes(lambda P: .0215 - np.hypot(np.hypot(X(P) - .322, Y(P) - .868), Z(P) - .209), lambda P: Y(P) > .7)
O_SLIT = _yes(shape2((.584, .504, .012), (.820, .504, .012), (.820, .529, .012), (.584, .529, .012), axes=(0, 1)), lambda P: Z(P) > 1.76)
O_PORT = _yes(shape2((.255, .488, .012), (.288, .488, .012), (.288, .546, .012), (.255, .546, .012)), lambda P: X(P) > .9)
# name, outline, box around it, depth, what its floor shows
POCKETS = [('mouth', O_MOUTH, (-.012, .06, -2.30), (.46, .22, -2.12), .150, 'rad'), ('duct', O_DUCT, (.45, .09, -2.30), (.80, .22, -2.02), .085, 'mesh'), ('lamp', O_LAMP, (.45, .18, -2.27), (.95, .52, -1.74), lambda P: -1.768 - Z(P), 'matt'), ('slot', O_SLOT, (-.012, .38, -1.80), (.36, .52, -1.64), .055, 'interior'),
    ('eye', O_EYE, (.28, .82, .17), (.37, .91, .25), .030, 'mesh'), ('slit', O_SLIT, (.56, .48, 1.77), (.84, .55, 1.86), .045, 'hole'), ('port', O_PORT, (.92, .47, .24), (1.0, .56, .30), .020, 'interior')] + [('louv', f, (.60, .60, -1.262 + .036 * (k % 8)), (.88, .76, -1.230 + .036 * (k % 8)), .0145, 'hole') for k, f in enumerate(LOUV)]
def windows(P): return mx(SH.screen(P), SH.side_window(P))

# ------------------------------------------------------------------ colours: orange and green fields with white dashed lines between them, grey engine cover
SLOT = dict(orange=('#f26000', 0), green=('#007a30', 0), white=('#f6f7f4', 0), helmsep=('#f6f7f4', 0), black=('#050506', 0), satin=('#101113', 1), inner=('#0b0b0c', 1), silver=('#b9bdc2', .8), cover=('#8f9a9f', 0), field=('#121315', 0), film=('#f26000', .5), film2=('#101113', .5))
CL.PAL = {k: i for i, k in enumerate(SLOT)}; CL.PART = dict(skin=0, wing=1, plate=2, fin=3, mirror=4)
C0 = (-.290, .518)                                             # where the two lines cross on the door (z, y)
L1 = np.r_[above((.163, -2.222), (.330, -2.025), (.500, -1.845), (.668, -1.645), (.765, -1.535), (.845, -1.430), (.900, -1.335)), beside((-1.268, .655), (-1.225, .590))]
L2 = above((.040, -1.622), (.128, -1.530), (.190, -1.455), (.255, -1.385), (.325, -1.315), (.400, -1.235), (.480, -1.145), (.565, -1.055), (.655, -.920), (.735, -.775), (.810, -.630), (.875, -.525), (.912, -.482)); L2 = np.r_[L2, beside((-.455, .638), (-.395, .607), (-.345, .572), C0)]
L3 = above((.605, -1.002), (.674, -1.056), (.752, -1.125), (.839, -1.202), (.905, -1.262))
XF, XB = beside(C0, (-.445, .383), (-.530, .312), (-.605, .245), (-.700, .157), (-.780, .080)), beside(C0, (-.170, .425), (-.085, .368), (.000, .312), (.100, .240), (.215, .158), (.320, .080))
J0 = np.r_[beside(C0, (-.205, .572), (-.150, .605), (-.100, .637), (-.048, .670)), above((.900, -.022), (.826, .050), (.739, .150), (.634, .262), (.545, .368))]
JC = above((.545, .368), (.440, .521), (.300, .782), (.180, .955), (.065, 1.125), (0, 1.180))
J2 = np.r_[above((.545, .368), (.600, .425), (.660, .500), (.740, .580), (.800, .637), (.860, .700), (.915, .790)), beside((.845, .752), (.930, .728), (1.020, .690), (1.100, .650))]
TR = above((0, 1.180), (.180, 1.418), (.360, 1.650), (.470, 1.788))
GC = np.array([(-.40, -.842), (-.15, -.812), (-.03, -.782), (.040, -.710), (.100, -.625), (.160, -.555), (.240, -.470), (.282, -.395), (.318, -.255), (.368, -.190)])          # solid white line between the green pillar and the grey cover
_poly = lambda *p: (lambda O: lambda P: _psd(O, chart(P)))(np.ascontiguousarray(np.concatenate([np.atleast_2d(np.asarray(q, float)) for q in p])))
G_NOSE = _poly((-2.7, L1[0, 1] - .012), (-2.240, L1[0, 1] - .012), L1, (-1.225, 3.), (-2.7, 3.))
G_DOOR = _poly(L2[np.argmin(np.abs(L2[:, 0] + .862)):], J0[1:], GC[::-1], (-.500, -.90), (-.700, -.30), (-.842, -.085))
G_SILL = _poly(XF[::-1], XB[1:], (.36, 3.), (-.82, 3.))
G_TAIL = _poly(TR, (3., TR[-1, 1]), (3., -3.), (TR[0, 0], -3.))
GREY = _poly(GC, JC[1:], (1.18, -3.), (-.40, -3.))
FIELD = _poly((-1.612, -3.), (-1.612, L2[0, 1] + .032), L2[(L2[:, 0] > -1.585) & (L2[:, 0] < -.862)], (-.842, -.085), (-.60, -.30), (-.60, -3.))
_box = lambda P: np.where(Z(P) > 1.775 - .02 * (X(P) > .75), .505 + (.585 - Y(P)) * .925 - X(P), -1.)                  # on the boxes of the tail the line goes on downwards
class Dash:
    """White dashes along a line: 83 mm long every 106 mm, 20 mm wide."""
    def __init__(s, c, a=0., b=0., shift=0., solid=False, w=.0100): s.s = Seam(c); s.a, s.b, s.w, s.solid = a, s.s.len - b, w, solid; n = max(round((s.b - s.a - .083) / .106), 1); s.p = (s.b - s.a) / (n + .78); s.h = shift
    def strip(s, P): d, w = s.s.near(P, .05); return mn(s.w - np.abs(d), (w - s.a), (s.b - w))
    def gap(s, P): w = s.s.near(P, .05)[1] - s.a + s.h * s.p; return .39 * s.p - np.abs(np.mod(w, s.p) - .39 * s.p)
DASH = [Dash(L1, .004), Dash(L2, .05), Dash(L3, .02, .02), Dash(XF, .055, .006), Dash(XB, .055, .006), Dash(J0, .045, .02), Dash(JC, .02, .015), Dash(J2, .03, .012), Dash(TR, .03, .004), Dash(GC, 0, .008, solid=True, w=.0060)]
INLET = lambda P: _outer(P) - X(P)          # depth below the outer skin in the side inlets
def dark(P):
    """Parts of the skin that lie in the black: far inside the inlets, the bay at the tail, the front wall of the outlet on the deck, the steep end of the small sunk inlet."""
    c = SH.CUTS.pts(np.ascontiguousarray(P), TAB); d = -SH.WHOLE.pts(np.ascontiguousarray(P), TAB); q = np.abs(P) * (1, 0, 0) + P * (0, 1, 1); on = np.abs(c) < .004
    a = np.where(Y(P) > .343, INLET(P) - .175, INLET(P) - .112); b = np.where((Z(P) > 1.29) & (X(P) < .522) & (Y(P) < .575) & (Z(P) < 1.90), mn(.5135 - X(P), .5675 - Y(P), np.maximum(d - .004, .010 - np.abs(X(P) - .512) + 0 * d)), -1.)
    f = np.where(on & (Y(P) > .6) & (X(P) > .5), mn(d - .004, .010 - np.abs(Z(P) - .56 - .27 * (X(P) - .58)) * .965), -1.); g = np.where(on & (Y(P) > .6) & (X(P) < .2), mn(d - .004, .008 - np.abs(Z(P) - 1.478)), -1.); return mx(a, b, f, g)
FIELDS = [(_yes(G_NOSE, lambda P: Z(P) < -1.1), 'green'), (_yes(G_DOOR, lambda P: (Z(P) > -1.0) & (Z(P) < .5)), 'green'), (_yes(G_SILL, lambda P: np.abs(Z(P)) < 1.0), 'green'), (_yes(G_TAIL, lambda P: (Z(P) > 1.1) & (Z(P) < 1.79) & (Y(P) > .57)), 'green'), (_box, 'green'),
    (_yes(FIELD, lambda P: (Z(P) < -.55) & (Z(P) > -1.70)), 'field'), (_yes(GREY, lambda P: (Z(P) > -.45) & (Z(P) < 1.25) & (Y(P) > .70)), 'cover')]
def z_skin(m):
    z = CL.zone
    for f, n in FIELDS: m = z(m, f, n, 0)
    for k in DASH: m = dashes(m, k)
    m = dashes(m, BOXDASH); m = z(m, SH.BAND, 'satin', 0); m = z(m, SH.VIEW, 'film2', 0); m = z(m, SH.STRIP, 'film', 0); m = z(m, SH.SIDE, 'satin', 0); m = z(m, dark, 'satin', 0)
    return z(m, lambda P: O_LAMP(P) + .009, 'satin', 0)
class _Box:
    """The dashes on the boxes of the tail, along the line of _box."""
    solid = False
    def strip(s, P): return np.where(Z(P) > 1.74, .0100 - np.abs(_box(P)) * .734, -1.)
    def gap(s, P): w = (.585 - Y(P)) / .734 + .006; p = .1075; return .39 * p - np.abs(np.mod(w, p) - .39 * p)
BOXDASH = _Box()
def dashes(m, k):
    """Cut a strip along the line, then its ends, so that every dash has straight edges and sharp corners."""
    m, p = cut(m, k.strip, 2e-4)
    if not k.solid: m.fa['_d'] = p.astype(np.int64); m, q = cut(m, lambda P: k.gap(P) * np.clip(1 + k.strip(P) / 4e-4, 0, 1), 1e-4); p = (m.fa.pop('_d') > 0) & q
    m.fa['col'][p] = CL.PAL['white']; return m
def look(P):
    """Colour slot at points of the skin (-1: an opening), without a mesh: for the comparison with photos."""
    c = np.full(len(P), CL.PAL['orange']); W = lambda f, n: c.__setitem__(f(P) > 0, CL.PAL[n])
    for f, n in FIELDS: W(f, n)
    for k in DASH + [BOXDASH]: q = k.strip(P) > 0; q &= k.solid or (k.gap(P) > 0); c[q] = CL.PAL['white']
    W(SH.BAND, 'satin'); W(SH.VIEW, 'film2'); W(SH.STRIP, 'film'); W(SH.SIDE, 'satin'); W(dark, 'satin'); W(lambda P: O_LAMP(P) + .009, 'satin')
    for f in [O_FW, O_RW, O_LOW, windows] + [q[1] for q in POCKETS]: c[f(P) > 0] = -1
    for f, mask, _ in LINES: c[(np.abs(f(P)) < .0022) & (mask(P) > 0) & (c >= 0)] = CL.PAL['black']
    return c

# ------------------------------------------------------------------ helpers of the thin panels (as in tools/bike/body.py)
def strip(m, t=.0045):
    """Edge of a thin panel: one row of quads along the open border, t deep (a number or one per vertex)."""
    t = np.broadcast_to(np.asarray(t, float).reshape(-1, 1), (len(m.v), 1))
    k = np.unique(np.round(m.v / 4e-6).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); E = np.r_[m.f[:, [0, 1]], m.f[:, [1, 2]], m.f[:, [2, 0]]]; q = np.sort(k[E], 1); _, i, c = np.unique(q, axis=0, return_index=True, return_counts=True); E = E[i[c == 1]]; E = E[~(np.abs(m.v[E, 0]) < 1e-6).all(1)]; E = E[np.linalg.norm(m.v[E[:, 0]] - m.v[E[:, 1]], axis=1) > 1e-6]
    a, b = E.T; d = m.v[b] - m.v[a]; o = np.cross(d, m.n[a] + m.n[b]); o /= np.maximum(np.linalg.norm(o, axis=1), 1e-12)[:, None]; A = np.zeros((k.max() + 1, 3)); np.add.at(A, k[a], o); np.add.at(A, k[b], o); A /= np.maximum(np.linalg.norm(A, axis=1), 1e-9)[:, None]; own = lambda v: np.where(((A[k[v]] * o).sum(1) > .72)[:, None], A[k[v]], o)
    V = np.r_[m.v[a], m.v[b], m.v[b] - m.n[b] * t[b], m.v[a] - m.n[a] * t[a]]; N = np.r_[own(a), own(b), own(b), own(a)]; n = len(E); i = np.arange(n); F = np.r_[np.stack([i, i + 3 * n, i + 2 * n], 1), np.stack([i, i + 2 * n, i + n], 1)]; fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); w = (fn * N[F[:, 0]]).sum(1) < 0; F[w] = F[w][:, ::-1]; return Mesh(V, F, N)
def lip_radius(P):
    """Radius of the rolled edge at a point of the border: 0 round the glass."""
    r = np.full(len(P), .0030); near = lambda f, e=.0016: np.abs(f(P)) < e
    for f, q in [(O_FW, LIP), (O_RW, LIP)] + [(k[1], dict(lamp=.0035, louv=.0036, slot=.0040, eye=.0036, slit=.0040, port=.0036, duct=.0044, mouth=.0060).get(k[0], .0060)) for k in POCKETS] + [(windows, 0.)]: r[near(f)] = q
    return r
def roll(m, rad):
    """Rolled edge of the panels: a quarter round in the colour of the skin into every opening, then a dark wall: 13 mm deep round the glass, 10 at the slots, else 20 (deeper than the wheel-house lining)."""
    k = np.unique(np.round(m.v / 4e-6).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); E = np.r_[m.f[:, [0, 1]], m.f[:, [1, 2]], m.f[:, [2, 0]]]; q = np.sort(k[E], 1); _, i, c = np.unique(q, axis=0, return_index=True, return_counts=True); E = E[i[c == 1]]; E = E[~(np.abs(m.v[E, 0]) < 1e-6).all(1)]; E = E[np.linalg.norm(m.v[E[:, 0]] - m.v[E[:, 1]], axis=1) > 1e-6]; E = E[~(SH.VIEW(m.v[E.ravel()]).reshape(-1, 2) > .0016).any(1)]; a, b = E.T; n = len(E); K = k.max() + 1          # the film above the glass is on the same pane: no wall between them
    d = m.v[b] - m.v[a]; o = np.cross(d, m.n[a] + m.n[b]); o /= np.maximum(np.linalg.norm(o, axis=1), 1e-12)[:, None]; A = np.zeros((K, 3)); np.add.at(A, k[a], o); np.add.at(A, k[b], o); mid = np.zeros(K, bool); mid[k[E][np.abs(m.v[E, 0]) < 1e-6]] = True; A[mid, 0] = 0; A /= np.maximum(np.linalg.norm(A, axis=1), 1e-9)[:, None]
    C, W = np.zeros(K), np.zeros(K); [(np.add.at(C, k[v], (A[k[v]] * o).sum(1)), np.add.at(W, k[v], 1.)) for v in (a, b)]; C = 1 / np.maximum(C / np.maximum(W, 1), .62); re = rad((m.v[a] + m.v[b]) / 2); R = np.full(K, 1.); np.minimum.at(R, k[a], re); np.minimum.at(R, k[b], re); own = lambda v: np.where(((A[k[v]] * o).sum(1) > .80)[:, None], A[k[v]], o); T = np.where(R <= 0, .013, np.where((R > .0034) & (R < .0050), .010, .020)); zz = np.zeros(K); zz[k[a]] = m.v[a, 2]; zz[k[b]] = m.v[b, 2]; T = np.where(R > .0100, np.where(zz > .5, .018, .0150), T)          # wheel arches: flat, so that the tyres pass inside; the lining lies closer to the skin there
    def row(v, th): r = R[k[v]][:, None]; s, c = math.sin(th), math.cos(th); return m.v[v] + A[k[v]] * C[k[v]][:, None] * r * s - m.n[v] * r * (1 - c), m.n[v] * c + own(v) * s
    V, N, F, I = [], [], [], []; ci = m.at['ci'].reshape(-1); base = 0
    def quads(p, q, sel, col):
        nonlocal base
        (pa, na), (pb, nb), (qb, mb), (qa, ma) = p[0], p[1], q[1], q[0]; j = np.nonzero(sel)[0]; c = len(j); V.append(np.r_[pa[j], pb[j], qb[j], qa[j]]); N.append(np.r_[na[j], nb[j], mb[j], ma[j]]); I.append(np.r_[col[0][j], col[1][j], col[1][j], col[0][j]]); i = np.arange(c) + base; F.append(np.r_[np.stack([i, i + 3 * c, i + 2 * c], 1), np.stack([i, i + 2 * c, i + c], 1)]); base += 4 * c
    L = [(row(a, x), row(b, x)) for x in (0., math.pi / 4, math.pi / 2)]; on = np.minimum(R[k[a]], R[k[b]]) > 0; own_c = (ci[a], ci[b]); dark = (np.full(n, float(CL.PAL['inner'])),) * 2; quads(L[0], L[1], on, own_c); quads(L[1], L[2], on, own_c); e = L[2]; foot = tuple((m.v[v] + A[k[v]] * C[k[v]][:, None] * R[k[v]][:, None] - m.n[v] * T[k[v]][:, None], own(v)) for v in (a, b)); top = tuple((e[i][0], own(v)) for i, v in enumerate((a, b))); quads(top, foot, np.ones(n, bool), dark)
    V, N, F, I = np.concatenate(V), np.concatenate(N), np.concatenate(F), np.concatenate(I); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]; fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); w = (fn * N[F[:, 0]]).sum(1) < 0; F[w] = F[w][:, ::-1]; F = F[np.linalg.norm(fn, axis=1) > 1e-12]
    _, i, j = np.unique(np.c_[np.round(V / 4e-6), np.round(N * 500), I].astype(np.int64), axis=0, return_index=True, return_inverse=True); e = Mesh(V[i], j.ravel()[F], N[i]); e.at = dict(ci=I[i][:, None], pl=np.ones((len(i), 1))); e.fa = dict(part=np.full(len(e.f), 9), col=I[i][e.f[:, 0]].astype(int), ln=np.zeros(len(e.f), np.int64)); print('rolled edge', n, 'edges', len(e.f), 'triangles', flush=True); return e
def dense(F, lo, hi, h, keep=(), drop=(), lip=2.4):
    V, A = mesh_sdf(F, TAB, lo, hi, h, lip=lip); V, A = clip_x0(F, TAB, V, A); G = grad(F, TAB, V, 5e-4); G /= np.maximum(np.linalg.norm(G, axis=1), 1e-9)[:, None]; m = Mesh(V, A, G)
    for k in keep: m, p = cut(m, k, 2e-4); m = m.pick(p)
    for k in drop: m, p = cut(m, k, 2e-4); m = m.pick(~p)
    return m
def islands(m, share=.02):
    """Drop loose splinters."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    k = np.unique(np.round(m.v / 4e-6).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); f = k[m.f]; n = k.max() + 1; c = connected_components(coo_matrix((np.ones(2 * len(f)), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (n, n)), directed=False)[1][f[:, 0]]; q = np.bincount(c); return m.pick(q[c] > share * len(f))
def thin(F, m, err, maxlen=.12):
    V, A = simplify(m.v, m.f, m.n, 0, err, maxlen, 8., sym=True)[:2]; T = V[A]; L = np.linalg.norm(T - np.roll(T, 1, 1), axis=2).max(1); h = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / np.maximum(L, 1e-9)
    return field_normals(F, TAB, V, A[~((L > 2.2 * maxlen) & (h < .012))], True)          # without the long splinters that a ragged border leaves (they cut through the skin)

# ------------------------------------------------------------------ panel gaps: (function that is 0 on the gap, region, distance of the quick-release screws or 0)
def _seam(c, a=0., b=0.): s = Seam(c); f = lambda P: s.dist(P); return f, lambda P: (lambda w: mn(w - a, s.len - b - w))(s.near(P)[1])
_open = lambda P: -mx(windows(P), O_LAMP(P) + .012)
_door = np.r_[above((.560, -.648), (.655, -.742), (.760, -.832), (.812, -.838), (.880, -.785), (.922, -.735)), beside((-.708, .600), (-.703, .540), (-.702, .346))]
_dtop = above((.655, -.742), (.700, -.650), (.742, -.440), (.760, -.180), (.735, .070), (.655, .250))
_rear = np.r_[above((.600, .262), (.709, .264), (.779, .272), (.848, .288), (.912, .308)), beside((.330, .690), (.335, .640))][:-3]
_covr = above((0, .226), (.17, .222), (.262, .202)); _sill = beside((-.984, .3445), (.918, .3445))
LINES = [(*_seam(_door, .004), .15), (*_seam(_dtop, .006), 0), (*_seam(_rear), .11), (*_seam(_covr), .12), (*_seam(_sill, .002, .002), 0)]
LINES = [(f, (lambda k: lambda P: mn(k(P), _open(P)))(k), g) for f, k, g in LINES]
def pictures(m):
    """Words, numbers and stickers on the finished car (both halves). Places as on the real car, all names invented."""
    m.at['uv'] = np.tile([.9999, .0001], (len(m.v), 1)); d = lambda *a, part='skin', **k: CL.decal(m, *a, part=part, **k); s = lambda *a, part='skin', **k: CL.sides(m, *a, part=part, **k); F, B, UP = (-1, 0, 0), (1, 0, 0), (0, .47, .88)
    def one(n, k, y, z, w, h): return CL.decal(m, n, (.95 * k, y, z), (0, 0, -k), (0, 1, 0), w, .16, face=.2, h=h, part='skin')          # k = 1 right side, -1 left side
    m = s('big', (.95, .458, -.342), .915, .30, face=.25, h=.212); m = s('panel', (.97, .518, .521), .446, .10, face=.3, h=.344); m = s('small', (.95, .298, -.895), .165, .12, face=.3, h=.057); m = s('oil', (.94, .612, -1.000), .280, .12, face=.3, h=.049)
    for k, zs, zc in ((-1, -.535, .185), (1, .020, -.550)): m = one('speck', k, .258, zs, .160, .080); m = one('orso', k, .158, zs, .160, .080); m = one('white', k, .264, zc, .350, .080); m = one('ada', k, .176, zc, .330, .055)
    m = d('big', (0, .428, -1.872), F, UP, .880, .12, face=.3, h=.182); m = d('ada', (0, .300, -2.052), F, UP, .560, .10, face=.3, h=.094); m = d('r4', (0, .236, -2.170), F, UP, .300, .10, face=.3, h=.034)
    for k in (1, -1): m = d('white', (.700 * k, .590, -1.645), F, (0, .47, .88), .390, .16, face=.3, h=.090); m = d('yell', (.690 * k, .535, -1.752), F, (0, .55, .83), .270, .12, face=.3, h=.050); m = d('laur', (.760 * k, .785, 1.350), B, (0, .10, -.99), .400, .12, face=.3, h=.220)
    m = d('fend', (-.640, .650, -1.465), (-.94, 0, .34), (.34, .30, .89), .270, .16, face=.3, h=.300); m = d('sign', (0, .560, -1.440), F, (0, .30, .95), .400, .12, face=.3, h=.300); m = d('ada', (0, .940, -.552), F, (0, .42, .91), .380, .10, face=.3, h=.064)
    m = s('disc', (.44, .775, .195), .085, .16, face=.2, h=.085); m = s('names', (.32, .845, .455), .250, .20, dir_=(0, .28, -1), up=(-.6, .8, .22), face=.2, h=.100); m = s('chin', (.92, .150, -1.905), .270, .20, dir_=(.36, 0, -.93), face=.2, h=.072)
    for k in (1, -1): m = d('r4', (.720 * k, .405, 1.81), B, (0, 1, 0), .270, .08, face=.3, h=.031)
    m = d('gp', (0, .815, 2.195), B, (0, .06, -1.), 1.800, .12, face=.4, h=.410, part='wing'); return s('ada', (.985, .742, 2.250), .260, .06, face=.4, h=.044, part='plate')
CL.ATLAS = dict(big=[4, 4, 1500, 330], panel=[1512, 4, 532, 410], gp=[4, 342, 1500, 340], names=[1512, 422, 532, 212], white=[4, 690, 800, 184], ada=[812, 690, 692, 116], yell=[812, 814, 560, 104], fend=[1512, 642, 360, 400], disc=[1880, 642, 160, 160], sign=[4, 882, 480, 360], laur=[492, 926, 600, 330], chin=[1100, 926, 400, 106], r4=[1100, 1040, 400, 46], speck=[1100, 1094, 300, 150], orso=[1408, 1094, 300, 150], small=[1716, 1094, 330, 114], oil=[4, 1264, 600, 106])

BOX = ((-.012, .06, -2.28), (1.03, 1.03, 1.86))
O_EXH = _yes(shape2((.243, .0800, .004), (.968, .0800, .004), (.968, .3340, .004), (.243, .3340, .004)), lambda P: X(P) > .85)          # right: bare metal with the exhaust; left: outlet for warm air
O_WARM = _yes(shape2((.668, .0860, .004), (.905, .0860, .004), (.905, .3260, .004), (.668, .3260, .004)), lambda P: X(P) > .85)
def one_side(m, right): f = O_EXH if right else O_WARM; m, p = cut(m, f, 2e-4); return m.pick(~p)
def skin(fast=False):
    """The painted skin (right half) with an edge of 12 mm along every opening."""
    h = .0115 if fast else .0072; m = CL.start(dense(SH.BODY, *BOX, h, drop=[O_LOW, O_FW, O_RW, O_HUB, windows] + [q[1] for q in POCKETS]), 'orange'); m = z_skin(m)
    for i, (f, k, *_) in enumerate(LINES): m = CL.panel(m, i, f, k)
    m = CL.finish(m, LINES, 5.5e-4, .20, (SH.BODY, TAB), True, np.ones(len(m.f)), bw=8.); e = roll(m, lip_radius); return join([m, e]), CL.fasteners(m, LINES)
def glass(fast=False):
    """Windscreen, side windows and lamp covers, just the outer face, 1 mm inside the paint."""
    h = .016 if fast else .011; G = dense(SH.BODY, (-.012, .60, -1.26), (.60, 1.03, .10), h); out = {}
    for n, f in (('screen', SH.screen), ('side', SH.side_window)): m, p = cut(G, f, 2e-4); out[n] = thin(SH.BODY, m.pick(p), 4e-4, .10)
    m, p = cut(dense(SH.BODY, (.44, .18, -2.27), (.96, .53, -1.72), h), O_LAMP, 2e-4); out['cover'] = thin(SH.BODY, m.pick(p), 4e-4, .08)
    for m in out.values(): m.v = m.v - m.n * .0012
    return out
@njit
def _inner(x, y, z, T): return SH._whole(x, y, z, T) + .0125
INNER = vec(_inner)
def lining(fast=False):
    """Inner side of roof, pillars and window frames, 12 mm inside the skin (seen from the driver's eyes)."""
    m = dense(INNER, (-.012, .55, -1.36), (.66, 1.03, D.WALL + .05), .016 if fast else .011, drop=[lambda P: mx(SH.VIEW(P), SH.side_window(P)), lambda P: Z(P) - D.WALL, lambda P: .575 - Y(P)]); m = m.pick(SH.CANOPY.pts(m.v[m.f].mean(1), TAB) < 0); return thin(INNER, m, 6e-4, .12).flip()

# ------------------------------------------------------------------ wheel houses: what is left when the skin is taken away, seen from inside
@njit
def _house_f(x, y, z, T):
    X = sabs(x, .001); u, v = z + 1.333, y - .326; a = .368 if u < 0 else .366; q = ((abs(u) / a) ** 2.3 + (max(v, 0.) / .385) ** 2.3) ** (1 / 2.3); d = (q - 1) * a if v > 0 else abs(u) - a; d = smax(d, SH._whole(x, y, z, T) + .0150, .012); return smax(d, .497 - X, .03)
@njit
def _house_r(x, y, z, T):
    X = sabs(x, .001); u, v = z - 1.331, y - .359; q = ((abs(u) / .420) ** 2.4 + (max(v, 0.) / .398) ** 2.4) ** (1 / 2.4); d = (q - 1) * .40 if v > 0 else abs(u) - .420; d = smax(d, SH._whole(x, y, z, T) + .0100, .008); return smax(d, .526 - X, .02)
HOUSE_F, HOUSE_R = vec(_house_f), vec(_house_r)
def houses(fast=False):
    h = .018 if fast else .012; out = []
    for F, zc, a, O, r_, w_ in ((HOUSE_F, D.ZF, .375, O_FW, D.RF, .60), (HOUSE_R, D.ZR, .43, O_RW, D.RR, .565)):          # nothing inside the wheel itself
        m = dense(F, (.46, .04, zc - a - .03), (1.02, .84, zc + a + .03), h, drop=[lambda P: (.110 if F is HOUSE_F else np.where(Z(P) > 1.5, .312, .110)) - Y(P), lambda P: np.where(X(P) > .80, O(P) - LIP + .003, -1.), lambda P: np.minimum(r_ + .012 - np.hypot(Y(P) - r_, Z(P) - zc), X(P) - w_)]); out.append(thin(F, islands(m), 1.2e-3, .16).flip())
    return out
