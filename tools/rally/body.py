"""Skin of the rally car: livery, glass, lamps and openings cut into one surface (shape.py), simplified by regions. Right half; the baker mirrors it."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(HERE, '../car')) if p not in sys.path]
import shape as S
from shape import *
from geo import *
import livery as CL
# paint slots: colour, metalness; > .9 satin black without clear coat, .5 a film that one can look through from inside. Those from 'glass' on leave the paint in the baker.
SLOT = dict(white=('#f0f1f0', 0), green=('#14ad1f', 0), black=('#0b0c0d', 0), film=('#0a0a0c', .5), satin=('#101113', 1), inner=('#0b0b0c', 1), helmsep=('#ffffff', 0), glass=('#000000', 0), lens=('#ffffff', 0), grille=('#000000', 0), intake=('#000000', 0), vent=('#000000', 0), tail=('#ff0000', 0), rev=('#ffffff', 0), edge=('#08080a', 1), refl=('#a50f14', 0))
AWAY = ('glass', 'lens', 'grille', 'intake', 'vent', 'tail', 'rev')
CL.PAL = {k: i for i, k in enumerate(SLOT)}; CL.PART = dict(skin=0, wing=1)
CL.ATLAS = dict(door=[4, 4, 1500, 236], front=[4, 250, 1100, 142], r5=[1120, 250, 384, 142], band=[4, 402, 1500, 130], hood=[4, 540, 1100, 130], oil=[1120, 402 + 138, 460, 130], speck=[4, 680, 460, 230], orso=[474, 680, 460, 230], r5b=[944, 680, 384, 142], wing=[4, 920, 1500, 120])
vec_holes = vec(S.holes); deep = lambda P: -pts(S.WHOLE)(P) - .012                     # inside of the wheel arches
flat3 = lambda a, b: (lambda P: np.stack([a(P), b(P)], 1))
flank, plan, face = flat3(Z, Y), flat3(X, Z), flat3(X, Y)
corner = lambda P: np.stack([X(P) + Z(P) + 1.842, Y(P)], 1)   # unrolls the front corner: lamp, bumper
rear = lambda P: np.stack([X(P) + 1.80 - Z(P), Y(P)], 1)      # the same for the rear corner
def area(at_, p, r, *masks):
    f = inpoly(p, r); return lambda P: mn(f(at_(P)), *[m(P) for m in masks])
up = lambda y: (lambda P: Y(P) - y); front_ = lambda z: (lambda P: z - Z(P)); back_ = lambda z: (lambda P: Z(P) - z); out = lambda x: (lambda P: X(P) - x); under = lambda y: (lambda P: y - Y(P))
# ---- glass
SCREEN = [(0, -1.123), (.207, -1.097), (.408, -1.024), (.554, -.946), (.669, -.858), (.638, -.722), (.609, -.585), (.571, -.430), (.546, -.309), (.520, -.262), (.460, -.266), (.308, -.292), (.061, -.318), (0, -.320)]
_scr = inpoly(SCREEN + [(-x, z) for x, z in SCREEN[-2:0:-1]], .012); screen = lambda P: mn(_scr(plan(P)), Y(P) - .80)
strip = lambda P: mn(screen(P), Z(P) + .497 - .42 * X(P) ** 2)          # dark band along the top
SIDE = [(-.812, .821), (-.646, .918), (-.506, 1.011), (-.355, 1.112), (-.248, 1.173), (-.151, 1.201), (.045, 1.218), (.365, 1.231), (.693, 1.220), (1.024, 1.197), (1.071, 1.140), (1.123, 1.044), (1.168, .962), (.996, .894), (.899, .878), (.199, .848), (-.339, .832)]
window = area(flank, SIDE, .02, out(.40)); post = lambda P: np.abs(Z(P) - (.286 - .105 - .035 * 0) + .005 - .31 * (Y(P) - .856)) - .074; bar = lambda P: np.abs(Z(P) - .814 - .30 * (Y(P) - .888)) - .012
pane = lambda P: mn(window(P) - .017, post(P), bar(P))
BACK = [(0, 1.200), (.455, 1.190), (.500, 1.165), (.560, .960), (.535, .935), (0, .920)]
_bk = inpoly(BACK + [(-x, y) for x, y in BACK[-2:0:-1]], .02); hatchglass = lambda P: mn(_bk(face(P)), Z(P) - 1.25)
# ---- openings
GRILLE = [(0, .549), (.060, .549), (.115, .583), (.20, .590), (.405, .591), (.398, .545), (.362, .487), (.312, .434), (.285, .424), (.12, .419), (0, .418)]
_gr = inpoly(GRILLE + [(-x, y) for x, y in GRILLE[-2:0:-1]], .008); grille = lambda P: mn(_gr(face(P)), -1.6 - Z(P))
INTAKE = [(0, .398), (.350, .394), (.372, .386), (.437, .289), (.424, .165), (.30, .163), (0, .163)]
_in = inpoly(INTAKE + [(-x, y) for x, y in INTAKE[-2:0:-1]], .012); intake = lambda P: mn(_in(face(P)), -1.6 - Z(P))
LENS = [(.424, .584), (.597, .610), (.703, .622), (.976, .644), (1.060, .645), (1.072, .634), (1.006, .548), (.949, .491), (.747, .474), (.589, .466), (.511, .465), (.427, .483), (.376, .497)]
lens = area(corner, LENS, .008, front_(-1.35), out(.3))
VENT = [(.556, -1.535), (.545, -1.440), (.545, -1.250), (.560, -1.205), (.612, -1.110), (.678, -1.044), (.706, -1.125), (.690, -1.300), (.664, -1.450), (.628, -1.550)]; vent = area(plan, VENT, .010, up(.55))
# tail lamp, measured on a photo of the tail: red, and open towards the middle for the clear glass of reversing lamp and indicator
TAIL = [(.735, .800), (.900, .784), (1.050, .757), (.975, .598), (.800, .596), (.620, .598)]; taillamp = area(rear, TAIL, .007, back_(1.2), out(.42)); REV = [(.690, .739), (.944, .727), (.905, .653), (.640, .655)]; clearlamp = area(rear, REV, .005, back_(1.2), out(.42)); lampedge = lambda P: taillamp(P) + .007; REFL = [(.610, .366), (1.000, .385), (.992, .350), (.640, .332)]; reflector = area(rear, REFL, .006, back_(1.2), out(.42))
# ---- livery: white, with green fields and black stripes that the white keeps apart
lin = lambda *p: (lambda z, q=np.array(p, float): np.interp(z, q[:, 0], q[:, 1]))
STRIPE = lin((-1.96, .060), (-1.915, .063), (-1.86, .075), (-1.67, .086), (-1.40, .100), (-1.12, .118), (-.32, .125), (1.5, .125)); MARGIN = lin((-1.79, .156), (-1.46, .190), (-1.10, .222), (-.32, .245), (-.06, .290), (1.5, .290))
hood = lambda P: mn(Y(P) - .55, -.85 - Z(P)); roof = lambda P: mn(Y(P) - 1.17, Z(P) + .45)
g_hood = lambda P: mn(_gh(plan(P)), hood(P), X(P) - MARGIN(Z(P))); _gh = inpoly([(.05, -1.800), (.178, -1.795), (.311, -1.775), (.449, -1.733), (.544, -1.669), (.600, -1.560), (.640, -1.476), (.654, -1.229), (.662, -1.047), (.653, -.868), (.449, -1.005), (.208, -1.097), (.05, -1.12)], .006)
g_roof = lambda P: mn(roof(P), X(P) - MARGIN(Z(P)), .530 - X(P), 1.28 - Z(P)); b_stripe = lambda P: mn(mx(hood(P), roof(P)), STRIPE(Z(P)) - X(P), mx(-Z(P) - .9, 1.28 - Z(P)))
g_door = area(flank, [(-.734, .466), (.024, .592), (.079, .559), (.153, .515), (.266, .448), (.369, .379), (.412, .338), (.401, .391), (.380, .480), (.354, .565), (.320, .620), (.284, .655), (.571, .715), (.714, .761), (.985, .815), (1.295, .842), (1.60, .856), (2.0, .856), (2.0, .262), (.729, .262), (.381, .256), (.109, .251), (-.318, .243), (-.478, .236), (-.530, .246), (-.569, .278)], .004, out(.30))
g_tail = lambda P: mn(Z(P) - 1.45, .856 - Y(P), Y(P) - .30)
SILL = lin((-.9, .46), (-.832, .446), (-.649, .269), (-.58, .222), (-.53, .214), (-.309, .220), (.117, .230), (.743, .251), (2, .29)); b_sill = lambda P: mn(SILL(Z(P)) - Y(P), X(P) - .5, Z(P) + .90, 1.0 - Z(P))
b_bar = area(flank, [(-.900, .497), (-.207, .642), (-.093, .594), (-.900, .466)], .002, out(.5), lambda P: Z(P) + .835)
b_wedge = area(flank, [(.198, .680), (.350, .748), (.608, .829), (.864, .876), (.991, .889), (1.180, .962), (1.285, .990), (1.378, 1.027), (1.70, 1.10), (1.70, .955), (1.370, .907), (1.192, .872), (.854, .833), (.656, .785), (.464, .723), (.253, .661), (.316, .606), (.346, .540), (.368, .461), (.398, .364), (.336, .494), (.299, .585)], .002, out(.30))
b_bump = area(corner, [(.20, .286), (.374, .286), (.800, .292), (.840, .286), (.955, .200), (.354, .156), (.20, .156)], .004, front_(-1.45), out(.30)); g_lip = lambda P: mn(_gl(corner(P)), -1.45 - Z(P)); _gl = inpoly([(-.30, .175), (.329, .158), (.955, .202), (.997, .150), (-.30, .132)], .003)
b_edge = lambda P: mn(.011 - pts(vec_holes)(P), .470 - Y(P), -1.45 - Z(P))      # rubber edge in front of the wheel
low = lambda P: mn(.300 - Y(P), Z(P) - 1.55)
ZONES = [(g_hood, 'green'), (g_roof, 'green'), (g_door, 'green'), (g_tail, 'green'), (g_lip, 'green'), (b_stripe, 'black'), (b_sill, 'black'), (b_bar, 'black'), (b_wedge, 'black'), (b_bump, 'black'), (b_edge, 'black'), (low, 'satin'), (screen, 'black'), (strip, 'film'), (lambda P: mn(screen(P) - .020, -strip(P)), 'glass'),
         (window, 'black'), (pane, 'glass'), (hatchglass, 'black'), (lambda P: hatchglass(P) - .022, 'glass'), (grille, 'grille'), (intake, 'intake'), (lens, 'lens'), (vent, 'vent'), (reflector, 'refl'), (lampedge, 'edge'), (taillamp, 'tail'), (clearlamp, 'rev'), (deep, 'inner')]
# ---- panel gaps: (signed distance to the line, where it exists, distance of the fasteners)
def line(p, flat, where, n=60):
    """Gap along points in the plane that flat(P) -> (a, b) picks out."""
    A = smooth_path(np.array(p, float), n); a, e = A[:-1], np.diff(A, axis=0); L = (e * e).sum(1); lo, hi = A.min(0) - .06, A.max(0) + .06
    def near(P):
        q = flat(P); d, m = np.full(len(q), 1.), np.full(len(q), -1.); I = np.nonzero(((q > lo) & (q < hi)).all(1))[0]
        for s in range(0, len(I), 6000):
            i = I[s:s + 6000]; k = q[i, None] - a; t = (k * e).sum(2) / L; u = np.clip(t, 0, 1); r = k - u[..., None] * e; D = np.sqrt((r * r).sum(2)); j = D.argmin(1); w = np.arange(len(i)); c = e[j, 0] * k[w, j, 1] - e[j, 1] * k[w, j, 0]; d[i] = np.where(c < 0, -1, 1) * D[w, j]; over = np.where(j == 0, -t[w, j], np.where(j == len(e) - 1, t[w, j] - 1, -1.)) * np.sqrt(L[j]); m[i] = .02 - np.maximum(over, 0) * 40
        return d, m
    return (lambda P: near(P)[0]), (lambda P: np.minimum(near(P)[1], where(P)))
skin_ = lambda P: .008 + pts(S.WHOLE)(P); side_ = lambda P: mn(X(P) - .55, skin_(P)); top_ = lambda P: mn(Y(P) - .50, -.80 - Z(P), skin_(P)); tail_ = lambda P: mn(Z(P) - 1.25, skin_(P))
LINES = [(*line([(.672, -.852), (.735, -.960), (.772, -1.080), (.760, -1.238), (.733, -1.405), (.700, -1.553), (.640, -1.680), (.535, -1.780), (.435, -1.842)], plan, top_, 90), 0),
         (*line([(-.800, .822), (-.885, .785), (-.925, .731), (-.935, .690)], flank, side_), 0), (*line([(.190, .848), (.160, .765), (.168, .692), (.166, .558), (.135, .427), (.142, .250)], flank, side_), 0), (*line([(1.168, .962), (1.165, .900), (1.060, .835), (.990, .780), (.930, .650)], flank, side_), 0),
         (*line([(.949, .491), (1.10, .498), (1.238, .507)], corner, lambda P: mn(-1.40 - Z(P), skin_(P))), 0), (*line([(0, .462), (.20, .4625), (.40, .466), (.52, .480), (.590, .528), (.600, .640), (.640, .800), (.640, .900)], face, tail_, 80), 0)]
BOX = (-.012, .09, -2.10), (.98, 1.42, 1.95)
def dense(h):
    V, A = mesh_sdf(S.BODY, TAB, *BOX, h); V, A = clip_x0(S.BODY, TAB, V, A); G = grad(S.BODY, TAB, V, 5e-4); G /= np.maximum(np.linalg.norm(G, axis=1), 1e-9)[:, None]; return Mesh(V, A, G)
def weight(m):
    """How much detail a place deserves: little inside the arches and under the floor."""
    c = m.v[m.f].mean(1); w = np.ones(len(c)); w[deep(c) > .02] = .10; w[deep(c) > .10] = .04; w[c[:, 1] < .130] = .05; return w
def skin(fast=False):
    """(painted skin, {glass, lens, ...}) of the right half."""
    m = CL.start(dense(.011 if fast else .0055), 'white')
    for f, n in ZONES: m = CL.zone(m, f, n, 0)
    for i, (f, k, _) in enumerate(LINES): m = CL.panel(m, i, f, k)
    m = CL.finish(m, [(f, k, g) for f, k, g in LINES], 4.5e-4, .16, (S.BODY, TAB), True, weight(m), bw=10.); c = m.fa['col']; own = {k: m.pick(c == CL.PAL[k]) for k in AWAY}; return m.pick(~np.isin(c, [CL.PAL[k] for k in own])), own
def pictures(m):
    m.at['uv'] = np.tile([.9999, .0001], (len(m.v), 1)); s = lambda *a, **k: CL.sides(m, *a, part='skin', **k); d = lambda *a, **k: CL.decal(m, *a, part='skin', **k); N = lambda a: (-math.cos(a), 0, -math.sin(a))
    m = s('door', (.86, .350, -.175), .74, .16, face=.3, up=(0, 1, -.045)); m = s('r5b', (.86, .290, .560), .150, .16, face=.3); m = s('orso', (.89, .470, .690), .170, .16, face=.3); m = s('oil', (.70, .917, 1.140), .165, .20, face=.2, up=(0, .95, -.30), dir_=(0, -.30, -.95))
    a = math.radians(38); m = s('front', (.632, .352, -1.82), .47, .16, face=.2, dir_=(-math.cos(a), 0, -math.sin(a))); m = s('oil', (.60, .232, -1.86), .215, .16, face=.2, dir_=(-math.cos(a), 0, -math.sin(a))); a = math.radians(52); m = s('speck', (.760, .440, -1.66), .1, .12, face=.2, dir_=(-math.cos(a), 0, -math.sin(a)))
    m = d('band', (0, 1.205, -.392), (-1, 0, 0), (0, .45, 1), .80, .12, face=.3); m = d('front', (0, .700, 1.79), (1, 0, 0), (0, 1, 0), .46, .16, face=.2); m = d('hood', (0, .765, -1.430), (0, .29, 1), (1, 0, 0), .74, .12, face=.3, h=.110); return d('r5', (-.268, .660, -1.842), (-1, 0, 0), (0, .35, 1), .205, .12, face=.3, h=.084)
