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
    def f(P): u, v = np.abs(Z(P) - zc), Y(P) - yc; r = ((u / a) ** p + (np.maximum(v, 0) / b) ** p) ** (1 / p); return np.where(X(P) > .80, np.where(v > 0, (1 - r) * min(a, b), a - u - low * v * v), -1.)
    return f
O_FW, O_RW = oval(D.ZF, D.RF + .006, .364, .356, 2.45, .25), oval(D.ZR, D.RR + .004, .392, .372, 2.35, .2)
_low = lambda P: np.interp(Z(P), [-2.4, -1.72, -1.70, -.98, -.96, .92, .94, 1.500, 1.502, 2.26], [.098, .098, .156, .156, .156, .156, .20, .20, .462, .500])
def O_LOW(P): return _low(P) - Y(P)
def O_TAIL(P): return Z(P) - 2.2305 + .22 * (.66 - Y(P))
O_MOUTH = (lambda f: lambda P: np.where(Z(P) < -2.0, f(P), -1.))(shape2((-.70, .080, 0), (.70, .080, 0), (.665, .150, .03), (.560, .196, .03), (-.56, .196, .03), (-.665, .150, .03), axes=(0, 1)))
O_LAMP = (lambda f: lambda P: np.where(Z(P) < -1.70, f(P), -1.))(shape2((.532, .358, .035), (.536, .430, .045), (.640, .506, .070), (.795, .548, .070), (.893, .490, .050), (.905, .396, .040), (.820, .338, .040), (.610, .322, .045), axes=(0, 1)))
O_VENT = (lambda f: lambda P: np.where(Y(P) > .40, f(P), -1.))(shape2((-.40, -1.50, .03), (0, -1.60, .30), (.40, -1.50, .03), (.36, -1.300, .03), (0, -1.335, .30), (-.36, -1.300, .03), axes=(0, 2)))
def rect2(xc, zc, a, b, r=.008, axes=(0, 2), skew=0.): return shape2((xc - a - skew, zc - b, r), (xc + a - skew, zc - b, r), (xc + a + skew, zc + b, r), (xc - a + skew, zc + b, r), axes=axes)
_above = lambda f, y: lambda P: np.where(Y(P) > y, f(P), -1.)
_outside = lambda f, x: lambda P: np.where(X(P) > x, f(P), -1.)
LOUV = [_above((lambda k: lambda P: shape2((.640, -1.672 + .080 * k, .013), (.745, -1.690 + .080 * k, .12), (.848, -1.672 + .080 * k, .013), (.848, -1.638 + .080 * k, .013), (.745, -1.656 + .080 * k, .12), (.640, -1.638 + .080 * k, .013), axes=(0, 2))(P))(k), .5) for k in range(5)]
SPINE = [_above(rect2(0, 1.09 + .092 * k, .150 - .0085 * k, .0135), .5) for k in range(8)]
O_OUTLET = _outside(shape2((-.900, .232, .02), (-.832, .232, .02), (-.790, .470, .03), (-.866, .505, .03)), .6)
O_INTAKE = _outside(shape2((.545, .548, .030), (.742, .592, .030), (.785, .694, .030), (.605, .622, .040)), .6)
O_BRAKE = (lambda f: lambda P: np.where(Z(P) < -1.8, f(P), -1.))(shape2((.745, .118, .02), (.905, .132, .02), (.900, .196, .03), (.750, .200, .03), axes=(0, 1)))
# name, outline, box around it, depth, what its floor shows
POCKETS = [('mouth', O_MOUTH, (-.012, .07, -2.32), (.72, .21, -2.05), .110, 'rad'), ('brake', O_BRAKE, (.70, .09, -2.32), (.95, .22, -1.90), .070, 'mesh'), ('vent', O_VENT, (-.012, .40, -1.66), (.44, .62, -1.24), .085, 'mesh'), ('lamp', O_LAMP, (.45, .28, -2.32), (.95, .60, -1.75), .190, 'satin'), ('outlet', O_OUTLET, (.80, .20, -.95), (1.02, .53, -.75), .060, 'interior'), ('intake', O_INTAKE, (.70, .52, .50), (1.02, .72, .82), .060, 'mesh')] + \
    [('louv', f, (.60, .50, -1.72 + .080 * k), (.92, .80, -1.60 + .080 * k), .0145, 'hole') for k, f in enumerate(LOUV)] + [('spine', f, (-.012, .60, 1.06 + .092 * k), (.18, .96, 1.12 + .092 * k), .020, 'hole') for k, f in enumerate(SPINE)]
def windows(P): return mx(SH.screen(P), SH.side_window(P))

# ------------------------------------------------------------------ colours: green mountains below an orange sky, a double white line between them
SLOT = dict(orange=('#ed5500', 0), green=('#007a30', 0), white=('#f6f7f4', 0), helmsep=('#f6f7f4', 0), black=('#050506', 0), satin=('#101113', 1), inner=('#0b0b0c', 1), silver=('#b9bdc2', .8))
CL.PAL = {k: i for i, k in enumerate(SLOT)}; CL.PART = dict(skin=0, wing=1, plate=2, fin=3, mirror=4)
poly = lambda *p, axes: (lambda O: lambda P: _psd(O, np.ascontiguousarray(np.stack([X(P) if a == 0 else P[:, a] for a in axes], 1))))(outline([(*q, 0) if len(q) == 2 else q for q in p], .004, .01))
G_SIDE = poly((-2.6, -.1), (-2.6, .325), (-2.10, .318), (-1.93, .300), (-1.60, .420), (-1.05, .50), (-.93, .440), (-.735, .566), (-.640, .496), (-.560, .536), (-.375, .410), (-.250, .490), (-.170, .448), (.030, .558), (.125, .498), (.205, .534), (.400, .432), (.545, .545), (.640, .505), (.830, .665), (.960, .560), (1.25, .60), (1.66, .520), (1.86, .640), (1.96, .580), (2.40, .70), (2.40, -.1), axes=(2, 1))
G_NOSE = poly((-.02, -2.6), (-.02, -1.700), (.0, -1.700), (.115, -1.905), (.190, -1.845), (.340, -2.045), (.455, -1.935), (.560, -2.120), (1.2, -2.10), (1.2, -2.6), axes=(0, 2))
G_TAIL = poly((-.02, 2.6), (-.02, 1.300), (0, 1.300), (.135, 1.620), (.215, 1.530), (.370, 1.800), (.500, 1.640), (.640, 1.900), (.760, 1.800), (.93, 1.98), (1.2, 1.98), (1.2, 2.6), axes=(0, 2))
def mountains(P): n = np.where(Y(P) < .62, G_NOSE(P), -1.); return mx(np.where(X(P) > .60, G_SIDE(P), -1.), np.where(Z(P) < -1.2, G_NOSE(P), -1.), np.where(Z(P) > .9, G_TAIL(P), -1.))
def z_skin(m):
    z = CL.zone; m = z(m, lambda P: mountains(P) + .034, 'white', 0); m = z(m, lambda P: mountains(P) + .025, 'orange', 0); m = z(m, lambda P: mountains(P) + .013, 'white', 0); m = z(m, mountains, 'green', 0)
    return z(m, lambda P: mx(windows(P) + .013, O_LAMP(P) + .010, O_TAIL(P) + .014), 'satin', 0)

# ------------------------------------------------------------------ helpers of the thin panels (as in tools/bike/body.py)
def strip(m, t=.0045):
    """Edge of a thin panel: one row of quads along the open border, t deep."""
    k = np.unique(np.round(m.v / 4e-6).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); E = np.r_[m.f[:, [0, 1]], m.f[:, [1, 2]], m.f[:, [2, 0]]]; q = np.sort(k[E], 1); _, i, c = np.unique(q, axis=0, return_index=True, return_counts=True); E = E[i[c == 1]]; E = E[~(np.abs(m.v[E, 0]) < 1e-6).all(1)]; E = E[np.linalg.norm(m.v[E[:, 0]] - m.v[E[:, 1]], axis=1) > 1e-6]
    a, b = E.T; d = m.v[b] - m.v[a]; o = np.cross(d, m.n[a] + m.n[b]); o /= np.maximum(np.linalg.norm(o, axis=1), 1e-12)[:, None]; A = np.zeros((k.max() + 1, 3)); np.add.at(A, k[a], o); np.add.at(A, k[b], o); A /= np.maximum(np.linalg.norm(A, axis=1), 1e-9)[:, None]; own = lambda v: np.where(((A[k[v]] * o).sum(1) > .72)[:, None], A[k[v]], o)
    V = np.r_[m.v[a], m.v[b], m.v[b] - m.n[b] * t, m.v[a] - m.n[a] * t]; N = np.r_[own(a), own(b), own(b), own(a)]; n = len(E); i = np.arange(n); F = np.r_[np.stack([i, i + 3 * n, i + 2 * n], 1), np.stack([i, i + 2 * n, i + n], 1)]; fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); w = (fn * N[F[:, 0]]).sum(1) < 0; F[w] = F[w][:, ::-1]; return Mesh(V, F, N)
def lip_radius(P):
    """Radius of the rolled edge at a point of the border: 0 round the glass."""
    r = np.full(len(P), .0030); near = lambda f, e=.0016: np.abs(f(P)) < e
    for f, q in [(O_FW, .0070), (O_RW, .0070)] + [(k[1], dict(lamp=.0035, louv=.0042, spine=.0036).get(k[0], .0060)) for k in POCKETS] + [(windows, 0.)]: r[near(f)] = q
    return r
def roll(m, rad):
    """Rolled edge of the panels: a quarter round in the colour of the skin into every opening, then a dark wall: 13 mm deep round the glass, 10 at the slots, else 20 (deeper than the wheel-house lining)."""
    k = np.unique(np.round(m.v / 4e-6).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); E = np.r_[m.f[:, [0, 1]], m.f[:, [1, 2]], m.f[:, [2, 0]]]; q = np.sort(k[E], 1); _, i, c = np.unique(q, axis=0, return_index=True, return_counts=True); E = E[i[c == 1]]; E = E[~(np.abs(m.v[E, 0]) < 1e-6).all(1)]; E = E[np.linalg.norm(m.v[E[:, 0]] - m.v[E[:, 1]], axis=1) > 1e-6]; a, b = E.T; n = len(E); K = k.max() + 1
    d = m.v[b] - m.v[a]; o = np.cross(d, m.n[a] + m.n[b]); o /= np.maximum(np.linalg.norm(o, axis=1), 1e-12)[:, None]; A = np.zeros((K, 3)); np.add.at(A, k[a], o); np.add.at(A, k[b], o); mid = np.zeros(K, bool); mid[k[E][np.abs(m.v[E, 0]) < 1e-6]] = True; A[mid, 0] = 0; A /= np.maximum(np.linalg.norm(A, axis=1), 1e-9)[:, None]
    C, W = np.zeros(K), np.zeros(K); [(np.add.at(C, k[v], (A[k[v]] * o).sum(1)), np.add.at(W, k[v], 1.)) for v in (a, b)]; C = 1 / np.maximum(C / np.maximum(W, 1), .62); re = rad((m.v[a] + m.v[b]) / 2); R = np.full(K, 1.); np.minimum.at(R, k[a], re); np.minimum.at(R, k[b], re); own = lambda v: np.where(((A[k[v]] * o).sum(1) > .80)[:, None], A[k[v]], o); T = np.where(R <= 0, .013, np.where((R > .0034) & (R < .0050), .010, .020)); zz = np.zeros(K); zz[k[a]] = m.v[a, 2]; zz[k[b]] = m.v[b, 2]; T = np.where((R > .0065) & (zz > .5), .014, T)          # rear wheel arch: the lining lies closer to the skin there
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
_ln = lambda *p: (lambda q, a=np.array(p, float): np.interp(q, a[:, 0], a[:, 1]))
_nose, _rear = _ln((0, -.830), (.43, -.828), (.50, -.822), (.60, -.812), (.72, -.795), (1.1, -.755)), _ln((0, .455), (.36, .455), (.55, .475), (.70, .500), (1.1, .520))
_door = shape2((-.612, .05, 0), (-.602, .640, .03), (-.478, .660, .05), (-.200, 1.20, 0), (.366, 1.20, 0), (.392, .640, .08), (.440, .560, .06), (.440, .05, 0))
O_DOOR = lambda P: -_smx(-_door(P), .335 - X(P), .05)                  # on the roof the door ends at x = .335
def _smx(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.maximum(a, b) + h * h * k / 4
O_DECK = shape2((-.232, .640, .04), (.232, .640, .04), (.142, 1.880, .04), (-.142, 1.880, .04), axes=(0, 2))
O_CAP = lambda P: .0735 - np.hypot(X(P) - .800, Z(P) - .300)
_open = lambda P: -mx(windows(P), O_LAMP(P))
LINES = [(lambda P: Z(P) - _nose(X(P)), lambda P: mn(Y(P) - .16, _open(P), X(P) - .428), .115)          # in the middle the front section ends under the rubber lip of the windscreen
        , (lambda P: Z(P) - _rear(X(P)), lambda P: mn(Y(P) - .16, _open(P)), .125), (O_DOOR, lambda P: mn(X(P) - .20, _open(P) - .004, 1.2 - 0 * X(P)), 0),
         (O_DECK, lambda P: mn(Y(P) - .55, .40 - X(P)), .16), (O_CAP, lambda P: mn(Y(P) - .55, .10 - np.hypot(X(P) - .8, Z(P) - .3)), 0)]
def pictures(m):
    """Words, number and stickers on the finished car (both halves)."""
    m.at['uv'] = np.tile([.9999, .0001], (len(m.v), 1)); d = lambda *a, part='skin', **k: CL.decal(m, *a, part=part, **k); s = lambda *a, part='skin', **k: CL.sides(m, *a, part=part, **k); F, R = (-1, 0, 0), (1, 0, 0)
    m = s('num', (.97, .372, -.175), .392, .14, face=.3, h=.392); m = s('ada', (.97, .345, .490), .745, .14, face=.3, h=.0932); m = s('vigo', (.97, .212, .490), .520, .14, face=.3, h=.0520)
    for n, y in (('malga', .452), ('caned', .356), ('speck', .260)): m = s(n, (.97, y, -.560), .172, .14, face=.3, h=.0860)
    m = d('nose', (0, .335, -2.115), F, (0, .47, .88), .900, .10, h=.0900); m = d('num', (-.232, .430, -1.868), F, (0, .23, .97), .300, .14, face=.3, h=.300); m = d('orso', (.332, .455, -1.800), F, (0, .23, .97), .190, .14, face=.3, h=.0950)
    m = d('roof', (0, .975, -.232), F, (0, .33, .94), .470, .08, h=.0588); m = d('num', (0, .945, .800), R, (0, .17, -.98), .300, .14, face=.3, h=.300)
    m = d('gp', (0, .863, 2.392), R, (0, math.sin(math.radians(36)), math.cos(math.radians(36))), 1.840, .030, face=.6, h=.150, part='wing'); return s('funghi', (.98, .800, 2.270), .250, .03, face=.6, h=.125, part='plate')
CL.ATLAS = dict(gp=[4, 4, 2040, 166], ada=[4, 178, 1500, 188], nose=[4, 374, 1500, 150], num=[1512, 178, 532, 532], vigo=[4, 532, 1200, 120], roof=[4, 660, 1000, 125], speck=[4, 794, 400, 200], malga=[412, 794, 400, 200], caned=[820, 794, 400, 200], orso=[1228, 794, 400, 200], funghi=[1636, 794, 400, 200])

BOX = ((-.012, .06, -2.37), (1.03, 1.03, 2.31))
def skin(fast=False):
    """The painted skin (right half) with an edge of 12 mm along every opening."""
    h = .0115 if fast else .0072; m = CL.start(dense(SH.BODY, *BOX, h, drop=[O_LOW, O_TAIL, O_FW, O_RW, windows] + [q[1] for q in POCKETS]), 'orange'); m = z_skin(m)
    for i, (f, k, *_) in enumerate(LINES): m = CL.panel(m, i, f, k)
    m = CL.finish(m, LINES, 5.5e-4, .20, (SH.BODY, TAB), True, np.ones(len(m.f)), bw=8.); e = roll(m, lip_radius); return join([m, e]), CL.fasteners(m, LINES)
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
    X = sabs(x, .001); u, v = abs(z + 1.331), y - .326; q = ((u / .392) ** 2.6 + (max(v, 0.) / .392) ** 2.6) ** (1 / 2.6); d = (q - 1) * .39 if v > 0 else u - .392; d = smax(d, SH._body(x, y, z, T) + .0180, .012); return smax(d, .505 - X, .03)
@njit
def _house_r(x, y, z, T):
    X = sabs(x, .001); u, v = (1.331 - z if z < 1.331 else 0.), y - .359; q = ((max(u, 0.) / .424) ** 2.6 + (max(v, 0.) / .400) ** 2.6) ** (1 / 2.6); d = (q - 1) * .40 if v > 0 else u - .424; d = smax(d, SH._body(x, y, z, T) + .0100, .008); return smax(d, .520 - X, .03)
HOUSE_F, HOUSE_R = vec(_house_f), vec(_house_r)
def houses(fast=False):
    h = .018 if fast else .012; out = []
    for F, zc, a, O in ((HOUSE_F, D.ZF, .40, O_FW), (HOUSE_R, D.ZR, .43, O_RW)):
        r = F is HOUSE_R; m = dense(F, (.46, .04, zc - a - .03), (1.02, .84, 2.28 if r else zc + a + .03), h, drop=[lambda P: .110 - Y(P), lambda P: np.where(X(P) > .80, O(P) + .001, -1.)] + ([lambda P: O_TAIL(P) + .036, lambda P: np.where((X(P) > .80) & (Z(P) > 1.45), np.interp(Z(P), [1.45, 1.502, 2.26], [.462, .462, .500]) + .002 - Y(P), -1.)] if r else [])); out.append(thin(F, islands(m), 1.2e-3, .16).flip())
    return out
