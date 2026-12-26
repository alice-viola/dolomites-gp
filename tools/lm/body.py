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
for k, v in dict(satin=('#15161a', .44, .25), bronze=('#b98a3e', .27, 1), chrome=('#eceff2', .06, 1), heat=('#6e5a50', .38, .9), matt=('#0a0a0b', .80, 0)).items(): trim.SW.setdefault(k, v)
trim.NAMES[:] = list(trim.SW)
mx = lambda *a: np.maximum.reduce([np.broadcast_to(q, np.shape(a[0])) for q in a])
tab = SH.tab

# ------------------------------------------------------------------ openings of the skin, positive inside, metres
def oval(zc, yc, a, b, p, low=0.):
    """Wheel opening: superellipse above its middle, straight legs below (closing by `low` towards the ground)."""
    def f(P): u, v = np.abs(Z(P) - zc), Y(P) - yc; r = ((u / a) ** p + (np.maximum(v, 0) / b) ** p) ** (1 / p); return np.where(X(P) > .55, np.where(v > 0, (1 - r) * min(a, b), a - u - low * v * v), -1.)
    return f
O_FW, O_RW = oval(D.ZF, D.RF + .006, .364, .356, 2.45, .25), oval(D.ZR, D.RR + .004, .392, .372, 2.35, .2)
_low = lambda P: np.interp(Z(P), [-2.4, -1.72, -1.70, -.98, -.96, .92, .94, 1.722, 1.724, 2.26], [.098, .098, .150, .150, .150, .150, .20, .20, .215, .468])
def O_LOW(P): return _low(P) - Y(P)
def O_TAIL(P): return Z(P) - 2.2305 + .22 * (.66 - Y(P))
O_MOUTH = (lambda f: lambda P: np.where(Z(P) < -2.0, f(P), -1.))(shape2((-.70, .080, 0), (.70, .080, 0), (.665, .150, .03), (.560, .196, .03), (-.56, .196, .03), (-.665, .150, .03), axes=(0, 1)))
O_LAMP = (lambda f: lambda P: np.where(Z(P) < -1.70, f(P), -1.))(shape2((.500, .372, .035), (.520, .452, .045), (.610, .528, .060), (.790, .556, .070), (.893, .490, .050), (.905, .396, .040), (.820, .338, .040), (.600, .318, .045), axes=(0, 1)))
O_VENT = (lambda f: lambda P: np.where(Y(P) > .40, f(P), -1.))(shape2((-.40, -1.50, .03), (0, -1.60, .30), (.40, -1.50, .03), (.36, -1.300, .03), (0, -1.335, .30), (-.36, -1.300, .03), axes=(0, 2)))
def windows(P): return mx(SH.screen(P), SH.side_window(P))

# ------------------------------------------------------------------ colours: green mountains below an orange sky, a double white line between them
SLOT = dict(orange=('#ff5206', 0), green=('#00853a', 0), white=('#f6f7f4', 0), helmsep=('#f6f7f4', 0), black=('#050506', 0), satin=('#101113', 1), inner=('#0b0b0c', 1), silver=('#b9bdc2', .8))
CL.PAL = {k: i for i, k in enumerate(SLOT)}; CL.PART = dict(skin=0, wing=1, plate=2, fin=3, mirror=4)
poly = lambda *p, axes: (lambda O: lambda P: _psd(O, np.ascontiguousarray(np.stack([X(P) if a == 0 else P[:, a] for a in axes], 1))))(outline([(*q, 0) if len(q) == 2 else q for q in p], .004, .01))
G_SIDE = poly((-2.6, -.1), (-2.6, .325), (-2.10, .318), (-1.93, .300), (-1.60, .420), (-1.05, .50), (-.93, .455), (-.735, .592), (-.640, .520), (-.560, .556), (-.375, .420), (-.250, .505), (-.170, .462), (.030, .590), (.125, .528), (.205, .562), (.400, .445), (.545, .560), (.640, .515), (.830, .665), (.960, .560), (1.25, .60), (1.66, .520), (1.86, .640), (1.96, .580), (2.40, .70), (2.40, -.1), axes=(2, 1))
G_NOSE = poly((-.02, -2.6), (-.02, -1.700), (.0, -1.700), (.115, -1.905), (.190, -1.845), (.340, -2.045), (.455, -1.935), (.560, -2.120), (1.2, -2.10), (1.2, -2.6), axes=(0, 2))
G_TAIL = poly((-.02, 2.6), (-.02, 1.300), (0, 1.300), (.135, 1.620), (.215, 1.530), (.370, 1.800), (.500, 1.640), (.640, 1.900), (.760, 1.800), (.93, 1.98), (1.2, 1.98), (1.2, 2.6), axes=(0, 2))
def mountains(P): n = np.where(Y(P) < .62, G_NOSE(P), -1.); return mx(np.where(X(P) > .60, G_SIDE(P), -1.), np.where(Z(P) < -1.2, G_NOSE(P), -1.), np.where(Z(P) > .9, G_TAIL(P), -1.))
def z_skin(m):
    z = CL.zone; m = z(m, lambda P: mountains(P) + .034, 'white', 0); m = z(m, lambda P: mountains(P) + .025, 'orange', 0); m = z(m, lambda P: mountains(P) + .013, 'white', 0); m = z(m, mountains, 'green', 0)
    return z(m, lambda P: windows(P) + .013, 'satin', 0)

# ------------------------------------------------------------------ helpers of the thin panels (as in tools/bike/body.py)
def strip(m, t=.0045):
    """Edge of a thin panel: one row of quads along the open border, t deep."""
    k = np.unique(np.round(m.v / 4e-6).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); E = np.r_[m.f[:, [0, 1]], m.f[:, [1, 2]], m.f[:, [2, 0]]]; q = np.sort(k[E], 1); _, i, c = np.unique(q, axis=0, return_index=True, return_counts=True); E = E[i[c == 1]]; E = E[~(np.abs(m.v[E, 0]) < 1e-6).all(1)]; E = E[np.linalg.norm(m.v[E[:, 0]] - m.v[E[:, 1]], axis=1) > 1e-6]
    a, b = E.T; d = m.v[b] - m.v[a]; o = np.cross(d, m.n[a] + m.n[b]); o /= np.maximum(np.linalg.norm(o, axis=1), 1e-12)[:, None]; A = np.zeros((k.max() + 1, 3)); np.add.at(A, k[a], o); np.add.at(A, k[b], o); A /= np.maximum(np.linalg.norm(A, axis=1), 1e-9)[:, None]; own = lambda v: np.where(((A[k[v]] * o).sum(1) > .72)[:, None], A[k[v]], o)
    V = np.r_[m.v[a], m.v[b], m.v[b] - m.n[b] * t, m.v[a] - m.n[a] * t]; N = np.r_[own(a), own(b), own(b), own(a)]; n = len(E); i = np.arange(n); F = np.r_[np.stack([i, i + 3 * n, i + 2 * n], 1), np.stack([i, i + 2 * n, i + n], 1)]; fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); w = (fn * N[F[:, 0]]).sum(1) < 0; F[w] = F[w][:, ::-1]; return Mesh(V, F, N)
def dense(F, lo, hi, h, keep=(), drop=(), lip=2.4):
    V, A = mesh_sdf(F, TAB, lo, hi, h, lip=lip); V, A = clip_x0(F, TAB, V, A); G = grad(F, TAB, V, 5e-4); G /= np.maximum(np.linalg.norm(G, axis=1), 1e-9)[:, None]; m = Mesh(V, A, G)
    for k in keep: m, p = cut(m, k, 2e-4); m = m.pick(p)
    for k in drop: m, p = cut(m, k, 2e-4); m = m.pick(~p)
    return m
def thin(F, m, err, maxlen=.12): V, A = simplify(m.v, m.f, m.n, 0, err, maxlen, 8., sym=True)[:2]; return field_normals(F, TAB, V, A, True)

BOX = ((-.012, .06, -2.37), (1.03, 1.03, 2.31))
def skin(fast=False):
    """The painted skin (right half) with an edge of 12 mm along every opening."""
    h = .0115 if fast else .0072; m = CL.start(dense(SH.BODY, *BOX, h, drop=[O_LOW, O_TAIL, O_FW, O_RW, O_MOUTH, O_LAMP, O_VENT, windows]), 'orange'); m = z_skin(m)
    m = CL.finish(m, [], 5.5e-4, .20, (SH.BODY, TAB), True, np.ones(len(m.f)), bw=8.); e = strip(m, .012); e.at['ci'] = np.full((len(e.v), 1), float(CL.PAL['inner'])); e.at['pl'] = np.ones((len(e.v), 1)); e.fa = dict(part=np.full(len(e.f), 9), col=np.full(len(e.f), CL.PAL['inner']), ln=np.zeros(len(e.f), np.int64)); return join([m, e])
def glass(fast=False):
    """Windscreen, side windows and lamp covers, just the outer face, 1 mm inside the paint."""
    h = .016 if fast else .011; G = dense(SH.BODY, (-.012, .55, -1.05), (.75, 1.03, .45), h); out = {}
    for n, f in (('screen', SH.screen), ('side', SH.side_window)): m, p = cut(G, f, 2e-4); out[n] = thin(SH.BODY, m.pick(p), 4e-4, .10)
    m, p = cut(dense(SH.BODY, (.45, .28, -2.32), (.95, .60, -1.75), h), O_LAMP, 2e-4); out['cover'] = thin(SH.BODY, m.pick(p), 4e-4, .08)
    for m in out.values(): m.v = m.v - m.n * .0012
    return out
@njit
def _inner(x, y, z, T): return SH._body(x, y, z, T) + .0125
INNER = vec(_inner)
def lining(fast=False):
    """Inner side of roof, pillars and window frames, 12 mm inside the skin (seen from the driver's eyes)."""
    m = dense(INNER, (-.012, .55, -1.05), (.75, 1.03, .40), .016 if fast else .011, drop=[lambda P: windows(P) + .0, lambda P: Z(P) - D.WALL, lambda P: .585 - Y(P), lambda P: .02 + SH.top(1, 1, TAB) * 0 - 1 + 0 * Y(P)]); m = m.pick(SH.CANOPY.pts(m.v[m.f].mean(1), TAB) < 0); return thin(INNER, m, 6e-4, .12).flip()

# ------------------------------------------------------------------ wheel houses: what is left when the skin is taken away, seen from inside
@njit
def _house_f(x, y, z, T):
    X = sabs(x, .001); u, v = abs(z + 1.331), y - .326; q = ((u / .392) ** 2.6 + (max(v, 0.) / .392) ** 2.6) ** (1 / 2.6); d = (q - 1) * .39 if v > 0 else u - .392; d = smax(d, SH._body(x, y, z, T) + .0125, .012); return smax(d, .505 - X, .03)
@njit
def _house_r(x, y, z, T):
    X = sabs(x, .001); u, v = (1.331 - z if z < 1.331 else 0.), y - .359; q = ((max(u, 0.) / .424) ** 2.6 + (max(v, 0.) / .400) ** 2.6) ** (1 / 2.6); d = (q - 1) * .40 if v > 0 else u - .424; d = smax(d, SH._body(x, y, z, T) + .0125, .012); return smax(d, .520 - X, .03)
HOUSE_F, HOUSE_R = vec(_house_f), vec(_house_r)
def houses(fast=False):
    h = .018 if fast else .012; out = []
    for F, zc, a, O in ((HOUSE_F, D.ZF, .40, O_FW), (HOUSE_R, D.ZR, .43, O_RW)):
        r = F is HOUSE_R; m = dense(F, (.46, .04, zc - a - .03), (1.02, .84, 2.28 if r else zc + a + .03), h, drop=[lambda P: .075 - Y(P), lambda P: np.where(X(P) > .80, O(P) + .001, -1.)] + ([lambda P: O_TAIL(P) + .012, lambda P: np.where((X(P) > .86) & (Z(P) > 1.60), _low(P) + .001 - Y(P), -1.)] if r else [])); out.append(thin(F, m, 1.2e-3, .16).flip())
    return out
def dye(m, n): m.set('uv', sw(n)); return m
def flat(pts, y, t, r=.02, step=.25, edge=2):
    """Horizontal plate over the outline (x, z[, radius])."""
    return plate(outline(pts, r, .06), t, lambda Q: np.stack([Q[:, 0], np.full(len(Q), y), Q[:, 1]], 1), step, edge)
def floor():
    """Flat floor with the splitter in front, the openings of the wheels at its sides (right half)."""
    a = [(0, -2.311, 0), (.30, -2.306, .3), (.62, -2.278, .3), (.86, -2.205, .2), (.955, -2.09, .12), (.985, -1.90, .1), (.992, -1.700, .01), (.500, -1.700, .02), (.500, -.955, .02), (.965, -.955, .02), (.958, 0, .3), (.985, .925, .02), (.512, .925, .02), (.512, 1.30, .02), (0, 1.30, 0)]; return [('carbon', flat(a, .069, .018), 0, True)]
def wing():
    """Rear wing: main plane and flap over the whole width, end plates, two fins."""
    out = []; sec = lambda c, y, z, a, t, cam: (lambda q: np.stack([(-(q[:, 1]) * math.cos(a) - (q[:, 0] - .5) * -math.sin(a)) * c + y, (q[:, 0] - .5) * math.cos(a) * c - q[:, 1] * math.sin(a) * c * -1 + z], 1))(foil(16, t, cam))
    for c, y, z, a, t, cam, g in ((.300, .815, 2.225, math.radians(7), .105, .07, 'wing'), (.130, .862, 2.405, math.radians(24), .10, .05, 'wing')):
        s = sec(c, y, z, a, t, cam); x = np.linspace(-.975, .975, 9); m = loft(np.stack([np.c_[np.full(len(s), q), s] for q in x]), caps=(False, False)); out.append((g, m, 0, False))
    ep = outline([(2.045, .700, .05), (2.471, .660, .03), (2.471, .930, .03), (2.200, .925, .10), (2.050, .800, .06)], .02, .05); out.append(('plate', plate(ep, .010, lambda Q: np.stack([np.full(len(Q), .980), Q[:, 1], Q[:, 0]], 1), .15, 2), 0, True))
    fn = outline([(1.72, .60, 0), (2.20, .60, 0), (2.330, .800, .03), (2.13, .800, .03)], .02, .05); out.append(('fin', plate(fn, .014, lambda Q: np.stack([np.full(len(Q), .40), Q[:, 1], Q[:, 0]], 1), .15, 2), 0, True)); return out
def rear():
    """Dark wall and gearbox behind the open tail."""
    out = []; w = outline([(0, .10), (.505, .10), (.505, .66), (0, .66)], 0, .1); out.append(('trim', dye(plate(w, .01, lambda Q: np.stack([Q[:, 0], Q[:, 1], np.full(len(Q), 1.62)], 1), .2, 1), 'interior'), 0, True)); out.append(('trim', dye(box(.26, .26, .60, .04).xf(T4((0, .33, 1.90))), 'magnesium'), 0, False)); return out
def parts(fast=False):
    out = floor() + rear()
    for g, m, gl, two in wing():
        c = dict(wing='orange', plate='green', fin='black')[g]; m.at = {}; m.set('ci', float(CL.PAL[c])); m.set('pl', 1.); m.set('uv', [.9999, .0001]); out.append(('paint', m, gl, two))
    return out
