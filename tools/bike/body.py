"""Bodywork of the race bike "Paganella 600" as implicit surfaces: fairing with screen, tank, tail, seat pad, front mudguard, rear hugger.
Bike frame: origin on the ground half way between the axles, -z forward, +x right, y up. Uses the kernel of tools/car."""
import os, sys, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../car'))
import numpy as np
from numba import njit
from geo import *
import livery as CL
from trim import sw, region

ZF, ZR, RF, RR = -.685, .685, .300, .315
ROWS = {}
def row(name, *pts, s=.02): ROWS[name] = curve(*pts, s=s)
# ---- fairing in horizontal slices, tables over the height y: half width, front line in side view, length of the elliptic nose in plan, leading edge behind the front wheel, rear edge
row('fW', (.12, .03), (.15, .075), (.17, .105), (.20, .131), (.25, .155), (.30, .172), (.40, .197), (.50, .216), (.60, .229), (.70, .232), (.78, .227), (.85, .214), (.90, .207), (.95, .198), (1.0, .186), (1.05, .170), (1.10, .152), (1.16, .13), s=.012)
row('fN', (.12, -.50), (.20, -.56), (.30, -.58), (.50, -.60), (.60, -.63), (.68, -.69), (.72, -.738), (.76, -.782), (.79, -.808), (.815, -.818), (.84, -.806), (.87, -.772), (.90, -.728), (.93, -.684), (.96, -.640), (1.0, -.582), (1.05, -.513), (1.08, -.473), (1.10, -.446), (1.12, -.400), (1.16, -.25), s=.012)
row('fL', (.12, .40), (.60, .42), (.70, .45), (.80, .50), (.86, .44), (.90, .34), (.95, .255), (1.0, .205), (1.05, .165), (1.10, .125), (1.16, .12), s=.012)
row('fA', (.12, -.26), (.16, -.315), (.20, -.352), (.25, -.385), (.30, -.408), (.40, -.436), (.50, -.462), (.58, -.500), (.64, -.555), (.68, -.620), (.70, -.680), (.715, -.750), (.73, -.86), (.76, -1.1), s=.012)
row('fC', (.12, .315), (.17, .325), (.22, .310), (.28, .265), (.34, .205), (.40, .135), (.46, .060), (.52, -.010), (.58, -.072), (.64, -.130), (.70, -.195), (.74, -.262), (.77, -.365), (.80, -.478), (.83, -.522), (.88, -.532), (.93, -.516), (.97, -.490), (1.0, -.468), (1.05, -.436), (1.10, -.415), (1.16, -.40), s=.011)
# ---- the same fairing, tables over z: belly line, ridge line, step between the two layers, lower border of the screen
row('fB', (-.60, .24), (-.40, .200), (-.30, .172), (-.20, .156), (0, .150), (.20, .158), (.34, .178), s=.03)
row('fR', (-.82, .835), (-.70, .822), (-.55, .795), (-.40, .755), (-.25, .700), (-.10, .628), (.05, .545), (.30, .40), s=.03)
row('fS', (-.70, .60), (-.50, .560), (-.40, .520), (-.25, .452), (-.10, .390), (.05, .335), (.20, .288), (.34, .25), s=.03)
row('fG', (-.80, .918), (-.70, .922), (-.60, .935), (-.50, .955), (-.40, .98), s=.02)
# ---- tank over z: top line, half width at the shoulder, lower edge, knee pocket
row('tT', (-.40, .835), (-.34, .858), (-.28, .876), (-.20, .885), (-.12, .886), (-.02, .877), (.06, .857), (.12, .836), (.18, .815), s=.022)
row('tW', (-.40, .095), (-.34, .124), (-.28, .150), (-.20, .170), (-.12, .175), (-.02, .164), (.06, .138), (.12, .114), (.18, .098), s=.022)
row('tB', (-.40, .755), (-.25, .728), (-.10, .705), (.05, .700), (.18, .725), s=.03)
row('tK', (-.40, .004), (-.20, .006), (-.08, .014), (.02, .018), (.10, .012), (.18, .006), s=.03)
# ---- tail over z: top, underside, half width at the crease, height of the crease, blend of the upper edge
row('uT', (.12, .812), (.20, .815), (.30, .817), (.400, .822), (.425, .836), (.448, .880), (.470, .920), (.505, .946), (.60, .968), (.75, .987), (.92, .998), s=.010)
row('uB', (.12, .742), (.30, .750), (.42, .782), (.55, .834), (.70, .888), (.82, .926), (.92, .950), s=.03)
row('uW', (.12, .100), (.20, .122), (.30, .137), (.42, .142), (.50, .137), (.60, .121), (.70, .101), (.80, .081), (.92, .060), s=.03)
row('uC', (.12, .786), (.30, .792), (.42, .812), (.50, .856), (.60, .898), (.75, .942), (.92, .974), s=.03)
row('uK', (.12, .020), (.40, .020), (.50, .010), (.92, .008), s=.03)
R = {n: i for i, n in enumerate(ROWS)}; TAB = np.stack([ROWS[n] for n in ROWS])
fW, fN, fL, fA, fC, fB, fR, fS, fG, tT, tW, tB, tK, uT, uB, uW, uC, uK = (R[n] for n in 'fW fN fL fA fC fB fR fS fG tT tW tB tK uT uB uW uC uK'.split())
tab = lambda n: (lambda q: np.interp(q, Z0 + DZ * np.arange(NZ), TAB[R[n]]))

@njit
def at(T, r, q): i, f = tix(q); return tv(T, r, i, f)
@njit
def slope(T, r, q): return (at(T, r, q + .004) - at(T, r, q - .004)) / .008

@njit
def _cowl(x, y, z, T):
    """Closed volume of fairing and screen, not yet a distance."""
    i, f = tix(y); W = tv(T, fW, i, f); zn = tv(T, fN, i, f); L = tv(T, fL, i, f); W *= 1 - .20 * sst(-.12, .36, z)
    j, g = tix(z); c = y - tv(T, fR, j, g); s = y - tv(T, fS, j, g); k = sst(-.80, -.62, z)
    W += .0125 * k * math.exp(-sabs(c, .0025) / .030)                               # ridge from the nose to the rear edge
    W -= .0100 * sst(-.52, -.40, z) * (1 - sst(-.0025, .0025, s)) * sst(.17, .24, y)            # lower layer sits further in: a crisp step
    a = max(zn + L - z, 0.) / L; b = sabs(x, .002) / max(W, .01); return math.sqrt(a * a + b * b) - 1.
@njit
def cowl(x, y, z, T):
    e = 1e-3; q = _cowl(x, y, z, T); a = _cowl(x + e, y, z, T) - _cowl(x - e, y, z, T); b = _cowl(x, y + e, z, T) - _cowl(x, y - e, z, T); c = _cowl(x, y, z + e, T) - _cowl(x, y, z - e, T); return q / max(math.sqrt(a * a + b * b + c * c) / (2 * e), 2.)
@njit
def rear(y, z, T): s = slope(T, fC, y); return (z - at(T, fC, y)) / math.sqrt(1 + s * s)
@njit
def lead(y, z, T): s = slope(T, fA, y); return (at(T, fA, y) - z) / math.sqrt(1 + s * s)
@njit
def duct(x, y, o): u, v = sabs(x, .003) / (.066 - o), abs(y - .792 + .10 * abs(x)) / (.0235 - o); return ((u ** 3.4 + v ** 3.4) ** (1 / 3.4) - 1) * (.0235 - o)
@njit
def gills(y, z):
    q = 1.
    for k in range(4):
        cz, cy, h = -.250 + .047 * k, .528 - .0325 * k, .036 - .0040 * k; a, b = z - cz, y - cy; u = a * .40 + b * .916; v = a * .916 - b * .40; u = max(abs(u) - h, 0.); q = min(q, math.sqrt(u * u + v * v) - .0082)
    return q
@njit
def _fairing(x, y, z, T): return smax(cowl(x, y, z, T), (at(T, fB, z) - y) * .97, .030)
# borders of the fairing: positive = stays
@njit
def _k1(x, y, z, T): return -lead(y, z, T)
@njit
def _k2(x, y, z, T): return -rear(y, z, T)
@njit
def _k3(x, y, z, T): return at(T, fG, z) + .004 - y
@njit
def _k4(x, y, z, T): return duct(x, y, 0.) if z < -.60 else 1.
@njit
def _k5(x, y, z, T): return gills(y, z) if x > .08 else 1.
FAIR, COWL = vec(_fairing), vec(cowl); K_FAIR = [vec(f) for f in (_k1, _k2, _k3, _k4, _k5)]

@njit
def _tank(x, y, z, T):
    i, f = tix(z); t = tv(T, tT, i, f); w = tv(T, tW, i, f); b = tv(T, tB, i, f); X = sabs(x, .004); v = (y - b) / max(t - b, .03); up = sabs(max(v - .60, 0.), .012); lo = max(.58 - v, 0.)
    wv = w * (1 - .42 * up - .55 * up * up) - tv(T, tK, i, f) * sst(.02, .24, lo) - .010 * sst(.30, .60, lo); ds = (X - wv) * .90; dt = (y - t + .026 * (X / max(w, .03)) ** 2.6) * .95
    d = smax(ds, dt, .026); d = smax(d, b - y, .008); d = smax(d, (-.350 - z - .10 * (y - .80)) * .99, .022); d = smax(d, (z - .172 + .55 * (y - .80)) * .87, .020)
    c = math.sqrt(x * x + (z + .205) ** 2); return smax(d, -smax(abs(c - .0385) - .0014, y * 0 + .80 - y, .001), .001)      # groove around the filler cap
TANK = vec(_tank)

@njit
def _tail0(x, y, z, T):
    i, f = tix(z); X = sabs(x, .003); ds = (X - tv(T, uW, i, f) + .50 * sabs(y - tv(T, uC, i, f), .002)) * .86; dt = (y - tv(T, uT, i, f) + .9 * X * X) * .93; db = (tv(T, uB, i, f) - y + .06 * X) * .97; d = smax(ds, dt, tv(T, uK, i, f)); return smax(d, db, .012)
@njit
def _tail(x, y, z, T):
    d = _tail0(x, y, z, T); d = smax(d, .150 - z, .006); d = smax(d, (z - .905 + .34 * (y - .972)) * .94, .004); q = smax(abs(x) - .034, abs(y - .974) - .0098, .004); return smax(d, -smax(q, .893 - .34 * (y - .972) - z, .001), .0012)
TAIL = vec(_tail)
@njit
def _pad(x, y, z, T):
    """Seat pad of closed foam, 18 mm on the seat and 12 mm against the hump."""
    d = _tail0(x, y - .0180, z + .010 * sst(.40, .45, z), T); d = smax(d, -_tail0(x, y, z, T) - .002, .001); X = abs(x); d = smax(d, X - at(T, uW, z) + .016, .007); d = smax(d, .172 - z, .006); d = smax(d, z - .474 + .10 * X, .005); return smax(d, y - .922, .005)
PAD = vec(_pad)

@njit
def polar(y, z, rear_):
    b, a = (y - (RR if rear_ else RF)), (z - (ZR if rear_ else ZF)); return math.sqrt(a * a + b * b), math.degrees(math.atan2(b, -a))
@njit
def _guard(x, y, z, T):
    """Front mudguard, closed volume: a tyre shaped skin with skirts running down to the fork legs."""
    r, a = polar(y, z, False); u, v = sabs(x, .003) / .0725, max(r - .250, 0.) / .0735; return ((u ** 2.7 + v ** 2.7) ** (1 / 2.7) - 1) * .070 if u + v > .05 else -.06
@njit
def _g1(x, y, z, T): r, a = polar(y, z, False); a = a + 360 if a < -90 else a; return (r - (.2720 - .050 * math.exp(-((a - 114) / 17) ** 2) - .012 * sst(120, 160, a) + .022 * sst(150, 172, a) + .030 * (1 - sst(50, 78, a)))) * .92
@njit
def _g2(x, y, z, T): r, a = polar(y, z, False); a = a + 360 if a < -90 else a; return min(a - 57 - 160 * abs(x), 172 - 60 * abs(x) - a) / 57.3 * r * .9
@njit
def _hug(x, y, z, T): r, a = polar(y, z, True); u, v = sabs(x, .003) / .1060, max(r - .245, 0.) / .0880; return ((u ** 2.6 + v ** 2.6) ** (1 / 2.6) - 1) * .085 if u + v > .05 else -.06
@njit
def _h1(x, y, z, T): r, a = polar(y, z, True); return min((r - (.302 - .026 * math.exp(-((a - 12) / 20) ** 2))) * .9, min(a + 6., 84 - 160 * abs(x) - a) / 57.3 * r * .9)
GUARD, HUG = vec(_guard), vec(_hug); K_GUARD, K_HUG = [vec(_g1), vec(_g2)], [vec(_h1)]

# ------------------------------------------------------------------ paint: slots, zones, panel gaps, pictures (functions of tools/car/livery.py with the bike's own tables)
SLOT = dict(blue=('#0a379e', .40), deep=('#06225f', .35), white=('#eef0ee', 0), yellow=('#ffd21f', 0), helmsep=('#ffd21f', 0), black=('#0b0b0d', 0), inner=('#0d0d0f', 0), grip=('#101012', 0))
CL.PAL = {k: i for i, k in enumerate(SLOT)}; CL.PART = dict(fair=0, tank=1, tail=2, guard=3)
CL.ATLAS = dict(side=[0, 0, 1500, 210], num=[1500, 0, 540, 420], six=[0, 210, 620, 250], gp=[620, 210, 860, 130], ridge=[0, 470, 760, 260], small=[620, 345, 860, 100], tnum=[800, 470, 540, 420], tank=[1360, 470, 680, 160])
X, Y, Z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2]); mn = lambda *a: np.minimum.reduce([np.broadcast_to(q, np.shape(a[0])) for q in a])
S_, G_, Rr = tab('fS'), tab('fG'), tab('fR')
def z_fair(m):
    z = CL.zone
    m = z(m, lambda P: S_(Z(P)) + .0015 - Y(P), 'white', 0); m = z(m, lambda P: .0085 - np.abs(Y(P) - S_(Z(P)) - .0115), 'yellow', 0)
    m = z(m, lambda P: mn(.232 + .10 * (Z(P) + .30) * (Z(P) < -.30) - Y(P), S_(Z(P)) - .03 - Y(P)), 'deep', 0)
    m = z(m, lambda P: mn(Y(P) - Rr(Z(P)) - .016 - .020 * CLIP((Z(P) + .74) / .3), .040 - (Y(P) - Rr(Z(P)) - .016 - .020 * CLIP((Z(P) + .74) / .3)), (X(P) - .066 - .34 * (Y(P) - .845) - .024) * .9), 'white', 0)
    m = z(m, lambda P: mn(.066 + .34 * (Y(P) - .845) - X(P), Y(P) - .838, .9130 - Y(P)), 'white', .0065)        # number plate
    m = z(m, lambda P: mn(.0060 - DUCT(P), .90 - Y(P), -.70 - Z(P)), 'black', 0)
    return z(m, lambda P: mn(Y(P) - G_(Z(P)) + .013, Y(P) - .88), 'black', 0)
CLIP = lambda a: np.clip(a, 0, 1)
def DUCT(P): u, v = np.abs(P[:, 0]) / .066, np.abs(P[:, 1] - .792 + .10 * np.abs(P[:, 0])) / .0235; return ((u ** 3.4 + v ** 3.4) ** (1 / 3.4) - 1) * .0235
tv_ = lambda P: (Y(P) - tab('tB')(Z(P))) / np.maximum(tab('tT')(Z(P)) - tab('tB')(Z(P)), .03)
def z_tank(m):
    z = CL.zone; m = z(m, lambda P: mn(.0335 - X(P), Y(P) - .80), 'yellow', 0); m = z(m, lambda P: mn(.0265 - X(P), Y(P) - .80), 'white', 0)
    return z(m, lambda P: mn((.56 - tv_(P)) * .17, Z(P) + .150 - .5 * (Y(P) - .76), .118 - Z(P)), 'grip', 0)
def z_tail(m):
    z = CL.zone; c = tab('uC'); m = z(m, lambda P: mn(.0335 - X(P), Y(P) - .90, .80 - Z(P)), 'yellow', 0); m = z(m, lambda P: mn(.0265 - X(P), Y(P) - .90, .80 - Z(P)), 'white', 0)
    m = z(m, lambda P: mn(Z(P) - .815 + .5 * (Y(P) - c(Z(P))), .5), 'yellow', 0)
    m = z(m, lambda P: mn(Y(P) - c(Z(P)) - .003, tab('uT')(Z(P)) - .010 - Y(P), Z(P) - .515 - .6 * (Y(P) - .90), .770 + .6 * (Y(P) - .95) - Z(P)) * 1., 'white', 0)
    return z(m, lambda P: mn(tab('uB')(Z(P)) + .0075 - Y(P), .90 - Z(P)), 'black', 0)
def ang(P): return np.degrees(np.arctan2(P[:, 1] - RF, -(P[:, 2] - ZF))) % 360
def z_guard(m): z = CL.zone; m = z(m, lambda P: (86 - 90 * X(P) - ang(P)) * .0055, 'yellow', 0); return z(m, lambda P: (80 - 90 * X(P) - ang(P)) * .0055, 'white', 0)
L_FAIR = [(lambda P: Z(P) + .455 + .42 * (Y(P) - .80), lambda P: mn(Y(P) - Rr(Z(P)) * 0 - .62, .93 - Y(P)), .055), (lambda P: Z(P) + .20 - .55 * (Y(P) - .40), lambda P: mn(S_(Z(P)) - .006 - Y(P), Y(P) - .16), .060), (lambda P: X(P) - .0 - .062, lambda P: mn(.20 - Y(P), Z(P) + .2, .22 - Z(P)), 0)]
L_TANK = [(lambda P: Z(P) - .085 + .3 * (Y(P) - .85), lambda P: Y(P) - .76, 0)]
L_TAIL = [(lambda P: Z(P) - .498 - .25 * (Y(P) - .90), lambda P: Y(P) - .80, .050)]

def strip(m, t=.0045):
    """Edge of a thin panel: one row of quads along the open border, t deep."""
    k = np.unique(np.round(m.v / 4e-6).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); E = np.r_[m.f[:, [0, 1]], m.f[:, [1, 2]], m.f[:, [2, 0]]]; q = np.sort(k[E], 1); _, i, c = np.unique(q, axis=0, return_index=True, return_counts=True); E = E[i[c == 1]]; E = E[~(np.abs(m.v[E, 0]) < 1e-6).all(1)]; E = E[np.linalg.norm(m.v[E[:, 0]] - m.v[E[:, 1]], axis=1) > 1e-6]
    a, b = E.T; d = m.v[b] - m.v[a]; o = np.cross(d, m.n[a] + m.n[b]); o /= np.maximum(np.linalg.norm(o, axis=1), 1e-12)[:, None]; A = np.zeros((k.max() + 1, 3)); np.add.at(A, k[a], o); np.add.at(A, k[b], o); A /= np.maximum(np.linalg.norm(A, axis=1), 1e-9)[:, None]; own = lambda v: np.where(((A[k[v]] * o).sum(1) > .72)[:, None], A[k[v]], o)
    V = np.r_[m.v[a], m.v[b], m.v[b] - m.n[b] * t, m.v[a] - m.n[a] * t]; N = np.r_[own(a), own(b), own(b), own(a)]; n = len(E); i = np.arange(n); F = np.r_[np.stack([i, i + 3 * n, i + 2 * n], 1), np.stack([i, i + 2 * n, i + n], 1)]; fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); w = (fn * N[F[:, 0]]).sum(1) < 0; F[w] = F[w][:, ::-1]; return Mesh(V, F, N)
def skin(F, lo, hi, h, zones, L=(), err=3.5e-4, part='fair', base='blue', keep=(), imp=None, maxlen=.14, bw=12.):
    """Right half of a painted part: dense iso-surface, borders, zones and gaps cut into it, simplified, exact normals."""
    V, A = mesh_sdf(F, TAB, lo, hi, h, lip=2.4); V, A = clip_x0(F, TAB, V, A); G = grad(F, TAB, V, 5e-4); G /= np.maximum(np.linalg.norm(G, axis=1), 1e-9)[:, None]; m = Mesh(V, A, G)
    for k in keep: m, p = cut(m, lambda P: k.pts(P, TAB), 2e-4); m = m.pick(p)
    m = CL.start(m, base); m.fa['part'][:] = CL.PART[part]; m = zones(m)
    for i, (f, k, *_) in enumerate(L): m = CL.panel(m, i, f, k)
    m = CL.finish(m, L, err, maxlen, (F, TAB), True, imp(m) if imp else np.ones(len(m.f)), bw=bw); r = CL.fasteners(m, L) if any(g for *_, g in L) else None
    if len(keep): e = strip(m); e.at['ci'] = np.full((len(e.v), 1), float(CL.PAL['inner'])); e.at['pl'] = np.ones((len(e.v), 1)); e.fa = dict(part=np.full(len(e.f), 9), col=np.full(len(e.f), CL.PAL['inner']), ln=np.zeros(len(e.f), np.int64)); m = join([m, e])
    return m, r
def shell(F, lo, hi, h, keep, err, maxlen=.10):
    """Thin unpainted panel (right half)."""
    V, A = mesh_sdf(F, TAB, lo, hi, h, lip=2.4); V, A = clip_x0(F, TAB, V, A); m = Mesh(V, A)
    for k in keep: m, p = cut(m, lambda P: k.pts(P, TAB), 2e-4); m = m.pick(p)
    V, A = simplify(m.v, m.f, m.n, 0, err, maxlen, 12., sym=True)[:2]; m = field_normals(F, TAB, V, A, True); return join([m, strip(m, .0036)])
def intake():
    """Walls of the ram air intake from the lip in the nose back to a dark plate."""
    t = np.linspace(0, 2 * math.pi, 44, endpoint=False); c, s = np.cos(t), np.sin(t); f = lambda q, e: np.sign(q) * np.abs(q) ** (2 / e); x = .066 * f(c, 3.4); y = .792 - .10 * np.abs(x) + .0235 * f(s, 3.4); z0, z1 = np.full(44, -.90), np.full(44, -.62)
    for _ in range(26): z = (z0 + z1) / 2; o = COWL.pts(np.stack([x, y, z], 1), TAB) > 0; z0 = np.where(o, z, z0); z1 = np.where(o, z1, z)
    R = [np.stack([x, y, z0 - .0008], 1)] + [np.stack([x * k, (y - .792) * k + .792, z0 * (1 - q) - .668 * q], 1) for k, q in ((.97, .03), (.93, .3), (.90, 1.))]; m = grid(np.array(R), cv=True); c = m.v[m.f].mean(1); n = np.cross(m.v[m.f[:, 1]] - m.v[m.f[:, 0]], m.v[m.f[:, 2]] - m.v[m.f[:, 0]]); m = m if (n * ((0, .792, 0) - c) * (1, 1, 0)).sum() > 0 else m.flip(); lip = sweep(np.r_[R[0], R[0][:1]], ring(.0026, 6), up=(0, 0, 1), caps=False); return m, lip

def build(fast=False):
    q = 1.35 if fast else 1.; out = {}
    out['fair'] = skin(FAIR, (-.012, .12, -.84), (.27, 1.14, .36), .0027 * q, z_fair, L_FAIR, 5.6e-4, 'fair', keep=K_FAIR, imp=lambda m: (lambda c: 1 + 2.5 * (c[:, 2] < -.62) * (c[:, 1] > .74) + 8. * (np.abs(c[:, 1] - S_(c[:, 2])) < .006))(m.v[m.f].mean(1)))
    out['tank'] = skin(TANK, (-.012, .69, -.39), (.20, .91, .20), .0027 * q, z_tank, L_TANK, 5.5e-4, 'tank'); out['tail'] = skin(TAIL, (-.012, .72, .13), (.17, 1.02, .93), .0026 * q, z_tail, L_TAIL, 4.4e-4, 'tail'); out['guard'] = skin(GUARD, (-.012, .20, -1.0), (.09, .64, -.36), .0025 * q, z_guard, (), 4.0e-4, 'guard', keep=K_GUARD)
    return out
def screen():
    """One sided skin of the bubble, a little larger than the opening, and the rubber bead along its rear edge."""
    V, A = mesh_sdf(COWL, TAB, (-.012, .90, -.76), (.22, 1.13, -.38), .0040, lip=2.4); V, A = clip_x0(COWL, TAB, V, A); G = grad(COWL, TAB, V, 5e-4); G /= np.linalg.norm(G, axis=1)[:, None]; m = Mesh(V, A, G)
    for fn in (lambda P: Y(P) - G_(Z(P)) + .0065, lambda P: tab('fC')(Y(P)) - Z(P)): m, p = cut(m, fn, 2e-4); m = m.pick(p)
    V, F = simplify(m.v, m.f, m.n, 0, 1.6e-4, .05, 100., sym=True)[:2]; N = grad(COWL, TAB, V, 5e-4); N[np.abs(V[:, 0]) < 1e-7, 0] = 0; N /= np.linalg.norm(N, axis=1)[:, None]; m = Mesh(V + N * .0010, F, N); y = np.linspace(.944, 1.1085, 22)[::-1]; W, zn, L, zc = (tab(k)(y) for k in ('fW', 'fN', 'fL', 'fC')); a = np.clip((zn + L - zc) / L, 0, 1); x = W * np.sqrt(np.maximum(1 - a * a, 0)); i = np.nonzero(x > .012)[0]; P = np.stack([x, y, zc], 1)[i]; P = np.r_[P[::-1], P * [-1, 1, 1]]; return join([m, m.mirror()]), smooth_path(P, 46)
def pictures(m):
    """Words and numbers on the finished bike (both halves): number plate, sides, tail, tank."""
    m.at['uv'] = np.tile([.9999, .0001], (len(m.v), 1)); d, s = CL.decal, CL.sides; t = math.radians(16)
    m = d(m, 'num', (0, .8790, -.770), (-1, 0, 0), (0, .55, 1), .118, .10, h=.128, part='fair'); m = s(m, 'side', (.225, .652, -.302), .330, .10, dir_=(0, .36, -1), up=(0, 1, .36), face=.3, part='fair')
    m = s(m, 'six', (.200, .330, -.255), .170, .10, dir_=(0, .30, -1), up=(0, 1, .30), face=.3, part='fair'); m = s(m, 'tnum', (.110, .938, .640), .128, .06, dir_=(0, -.30, -1), up=(0, 1, -.30), face=.2, h=.050, part='tail'); return s(m, 'tank', (.165, .815, -.160), .150, .06, dir_=(0, .02, -1), up=(-.4, 1, 0), face=.2, part='tank')
