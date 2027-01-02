"""Skin of the Marmolada 4: an invented livery, glass, lamps and openings cut into the surface of shape.py. The outlines of glass, lamps and openings were measured on the photos; the paint is our own. Right half; the baker mirrors it."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]; sys.path += [os.path.normpath(os.path.join(HERE, p)) for p in ('../rally', '../car')]
import shape as S
from shape import *
from geo import *
import livery as CL
import dims as D
# paint slots: colour, metalness; > .9 satin black without clear coat, .5 a film that one can look through from inside. AWAY leaves the paint in the baker. The first five are the livery, the colours of the glacier; js/car/marmolada.js writes in the same ones
SLOT = dict(snow=('#dfe9ee', 0), rock=('#0a4f78', 0), dusk=('#1590c4', 0), rose=('#62c6e6', 0), sun=('#e5432c', 0))
SLOT.update(black=('#0b0c0d', 0), film=('#0a0a0c', .5), satin=('#121316', 1), strip=('#17181b', 1), inner=('#0b0b0c', 1), edge=('#08080a', 1), mesh=('#b9bcbe', 0), helmsep=('#ffffff', 0), glass=('#000000', 0), lens=('#ffffff', 0), grille=('#000000', 0), intake=('#000000', 0), blink=('#d9822b', 0), vent=('#000000', 0), side=('#000000', 0), louvre=('#000000', 0), corner=('#000000', 0), tail=('#ff0000', 0))
AWAY = ('glass', 'lens', 'grille', 'intake', 'blink', 'vent', 'side', 'louvre', 'corner', 'tail'); BASE = 'snow'
CL.PAL = {k: i for i, k in enumerate(SLOT)}; CL.PART = dict(skin=0, wing=1)
CL.ATLAS = dict(doorL=[4, 4, 1000, 440], doorR=[4, 452, 1000, 440], hood=[1012, 4, 1000, 420], band=[1012, 432, 1000, 120], fend=[1012, 560, 640, 110], quarter=[1012, 678, 640, 110], tail=[1012, 796, 1000, 96], wing=[4, 900, 1500, 170], sill=[4, 1078, 1300, 84], lip=[4, 1170, 800, 130], stack=[812, 1170, 400, 420], crew=[1220, 1170, 560, 150], fin=[1660, 560, 340, 228], roof=[1512, 900, 500, 260], plate=[1220, 1328, 520, 130], perf=[4, 1600, 2040, 120], deck=[4, 1310, 800, 180], sun=[1220, 1466, 128, 128], skirt=[1360, 1466, 380, 128])
vec_holes = vec(S.holes); deep = lambda P: -pts(S.WHOLE)(P) - .012                     # inside of the wheel arches
flat3 = lambda a, b: (lambda P: np.stack([a(P), b(P)], 1))
flank, plan, face = flat3(Z, Y), flat3(X, Z), flat3(X, Y)
def area(at_, p, r, *masks):
    f = inpoly(p, r); return lambda P: mn(f(at_(P)), *[m(P) for m in masks])
def even(p, r, at_, *masks):
    """The same for an outline that crosses the middle: given from the middle outwards and back."""
    return area(at_, list(p) + [(-x, y) for x, y in p[-2:0:-1]], r, *masks)
up = lambda y: (lambda P: Y(P) - y); front_ = lambda z: (lambda P: z - Z(P)); back_ = lambda z: (lambda P: Z(P) - z); out = lambda x: (lambda P: X(P) - x); below = lambda y: (lambda P: y - Y(P)); within = lambda x: (lambda P: x - X(P))
lin = lambda *p: (lambda z, q=np.array(p, float): np.interp(z, q[:, 0], q[:, 1]))
# ---- glass
SCREEN = [(0, -.652), (.35, -.628), (.680, -.548), (.540, -.100), (.50, -.086), (.25, -.108), (0, -.118)]
screen = even(SCREEN, .016, plan, up(.86), front_(.05)); strip = lambda P: mn(screen(P), Z(P) + .222 - .10 * X(P) ** 2)          # dark band along the top
w1, w2 = area(flank, DOORW, .016, out(.38)), area(flank, QUARTW, .016, out(.38)); post = lambda P: mn(.606 + .008 - Z(P), Z(P) - .532, Y(P) - .886, 1.283 - Y(P), X(P) - .38); window = lambda P: mx(w1(P), w2(P), post(P)); pane = lambda P: mx(w1(P) - .020, w2(P) - .020)
BACK = [(0, 1.085), (.475, 1.098), (.500, 1.115), (.592, 1.545), (.565, 1.580), (0, 1.604)]; hatchglass = even(BACK, .018, plan, up(.95), back_(1.0))
# ---- front
housing = lambda P: mn(Y(P) - .566, .752 - Y(P), -1.800 - Z(P), .730 - X(P))
GRILLE = [(0, .735), (.440, .730), (.440, .588), (0, .588)]; grille = even(GRILLE, .006, face, front_(-1.88)); LENS = [(.492, .604), (.657, .604), (.663, .706), (.498, .702)]; lens = area(face, LENS, .010, front_(-1.84), out(.3))
MOUTH = [(0, .530), (.395, .528), (.395, .462), (0, .462)]; intake = even(MOUTH, .008, face, front_(-1.95)); BLINK = [(.616, .532), (.736, .534), (.727, .451), (.624, .452)]; blink = area(face, BLINK, .007, front_(-1.84), out(.4)); hole = lambda P: mn(.021 - np.hypot(X(P) - .545, Y(P) - .492), -1.9 - Z(P))
_lo = lin((-2.075, .262), (-2.00, .298), (-1.913, .347), (-1.805, .427), (-1.695, .504), (-1.588, .579), (-1.484, .641), (-1.354, .689), (-1.204, .711), (-.994, .716), (-.836, .733)); _w = lambda P: at_side(Y(P), Z(P)); at_side = lambda y, z: vec_side.pts(np.stack([0 * z, y, z], 1), TAB)
@njit
def side_(x, y, z, T): return S.side(y, z, T)
vec_side = vec(side_); belt = lambda P: mn(Y(P) - _lo(Z(P)), X(P) - _w(P) + .016, -.842 - Z(P) + .35 * (Y(P) - .73), Z(P) + 2.085, Y(P) - .262)      # black band of carbon on the edge of the wing
VENTS = [[(.175, -.935), (.345, -.945), (.345, -.800), (.175, -.790)], [(.360, -1.790), (.500, -1.785), (.500, -1.670), (.360, -1.675)], [(.040, -1.655), (.215, -1.560), (.215, -1.410), (.170, -1.410)]]
_v = [area(plan, p, .007, up(.6)) for p in VENTS]; vent = lambda P: mx(*[f(P) for f in _v], np.full(len(P), -1.))
# ---- side: opening behind the door, strip of louvres on the shelf
SIDE = [(.590, .767), (.668, .731), (.650, .288), (.540, .333)]; _sd = inpoly(SIDE, .012); _rw = lambda P: np.interp(Z(P), Z0 + DZ * np.arange(NZ), ROWS['rW']); side = lambda P: mn(_sd(flank(P)), X(P) - .79, _rw(P) - .008 - X(P))
LOUVRE = [(1.345, .890), (1.345, .916), (1.888, .901), (1.888, .874)]; louvre = area(flank, LOUVRE, .005, out(.62))
# ---- tail
LAMP = [(.598, .622), (.786, .620), (.744, .834), (.614, .840)]; lamp = area(face, LAMP, .008, back_(1.90), out(.4)); DUCT = [(.014, .617), (.556, .617), (.556, .836), (.014, .836)]; duct = area(face, DUCT, .034, back_(1.90)); PERF = [(0, .500), (.674, .500), (.674, .428), (0, .428)]; perf = even(PERF, .008, face, back_(1.90))
CORNER = [(.794, .374), (.846, .374), (.849, .745), (.826, .772), (.792, .790)]; corner = area(face, CORNER, .006, back_(1.885), out(.7)); low = lambda P: mn(under_(P) + .010 - Y(P), .0 + Z(P) - 1.3); under_ = lambda P: vec_under.pts(np.ascontiguousarray(P), TAB)
@njit
def und_(x, y, z, T): return S.under(abs(x), z)
vec_under = vec(und_)
# ---- livery: the ridge of the Marmolada along the flanks, with three lines above it
def ridge(p, pad=.16):
    """Signed distance to the ridge, positive in the rock; the points close to it only."""
    p = np.array(p, float); A, B = p[:-1], p[1:]
    def f(q):
        out_ = np.full(len(q), -pad); y = np.interp(q[:, 0], p[:, 0], p[:, 1]); I = np.nonzero(q[:, 1] < y + pad * 2.2)[0]
        for s in range(0, len(I), 6000):
            i = I[s:s + 6000]; k = q[i, None]; e = B - A; t = np.clip(((k - A) * e).sum(2) / (e * e).sum(1), 0, 1); d = np.sqrt((((k - A) - t[..., None] * e) ** 2).sum(2).min(1)); out_[i] = np.where(q[i, 1] < y[i], d, -np.minimum(d, pad))
        return out_
    return f
SKY = [(-2.5, .2625), (-2.04, .2625), (-1.86, .352), (-1.76, .318), (-1.56, .452), (-1.47, .405), (-.74, .345), (-.60, .352), (-.44, .452), (-.37, .430), (-.14, .560), (-.06, .532), (.145, .712), (.20, .680), (.300, .768), (.385, .672), (.44, .690), (.60, .560), (.76, .520), (.90, .640), (1.02, .700), (1.09, .668), (1.20, .726), (1.335, .610), (1.45, .565), (1.56, .600), (1.72, .470), (1.84, .416), (2.5, .416)]
_sk = ridge(SKY); sky = lambda P: _sk(flank(P)); notop = lambda P: mn(.80 - Y(P) + 0 * X(P))
TOP = [(-.1, 1.46), (.0, 1.46), (.075, 1.385), (.125, 1.405), (.275, 1.190), (.330, 1.215), (.455, 1.060), (.520, 1.075), (.680, .930), (.80, .915)]; _tp = ridge(TOP); hoodpt = lambda P: np.stack([X(P), -Z(P)], 1); hood = lambda P: mn(Y(P) - .62, -.552 - .57 * (.884 - Y(P)) - Z(P), .790 - X(P), Y(P) - .775)      # on the bonnet the peak points forward
outside = lambda P: np.where((Z(P) < -1.42) & (Y(P) > .2625), X(P) - _w(P) + .014, 1.)          # not in the valley beside the nose
POST = [(.5, 1.168), (.97, 1.168), (1.055, 1.138), (1.150, 1.212), (1.195, 1.178), (1.300, 1.205), (1.390, 1.110), (1.450, 1.128), (1.600, .925), (2.5, .30)]; _ps = ridge(POST); post_ = lambda P: mn(Y(P) - .9215, X(P) - .40, Z(P) - .84, 1.72 - Z(P))      # and a third time on the rear post
rocks = lambda P: mx(mn(_ps(flank(P)), post_(P)), mn(sky(P), notop(P), outside(P)), mn(_tp(hoodpt(P)), hood(P))); BANDS = ((.012, .038, 'dusk'), (.048, .070, 'rose'), (.080, .098, 'sun'))
glow = lambda a, b: (lambda P: mx(mn((lambda d: mn(-d - a, b + d))(_ps(flank(P))), post_(P)), mn((lambda d: mn(-d - a, b + d))(sky(P)), notop(P), X(P) - .30, 1.90 - Z(P), Z(P) + 2.02, outside(P)), mn((lambda d: mn(-d - a, b + d))(_tp(hoodpt(P))), hood(P))))
b_edge = lambda P: mn(.007 - pts(vec_holes)(P), X(P) - .80)          # rubber edge of the wheel arches
LIV = [(rocks, 'rock')] + [(glow(a, b), n) for a, b, n in BANDS]
ZONES = LIV + [(belt, 'strip'), (low, 'satin'), (screen, 'black'), (strip, 'film'), (lambda P: mn(screen(P) - .016, -strip(P)), 'glass'), (window, 'black'), (pane, 'glass'), (hatchglass, 'black'), (lambda P: hatchglass(P) - .018, 'glass'), (housing, 'black'), (grille, 'grille'), (lens, 'lens'), (intake, 'intake'), (blink, 'blink'), (hole, 'black'), (vent, 'vent'), (side, 'side'), (louvre, 'louvre'), (lambda P: lamp(P) + .007, 'black'), (lamp, 'tail'), (lambda P: duct(P) + .006, 'black'), (duct, 'grille'), (perf, 'mesh'), (corner, 'corner'), (deep, 'inner')]
# ---- panel gaps: (signed distance to the line, where it exists, distance of the fasteners)
def line(p, flat, where, n=60, smooth=True):
    """Gap along points in the plane that flat(P) -> (a, b) picks out."""
    A = smooth_path(np.array(p, float), n) if smooth else np.array(p, float); a, e = A[:-1], np.diff(A, axis=0); L = (e * e).sum(1); lo, hi = A.min(0) - .06, A.max(0) + .06
    def near(P):
        q = flat(P); d, m = np.full(len(q), 1.), np.full(len(q), -1.); I = np.nonzero(((q > lo) & (q < hi)).all(1))[0]
        for s in range(0, len(I), 6000):
            i = I[s:s + 6000]; k = q[i, None] - a; t = (k * e).sum(2) / L; u = np.clip(t, 0, 1); r = k - u[..., None] * e; D_ = np.sqrt((r * r).sum(2)); j = D_.argmin(1); w = np.arange(len(i)); c = e[j, 0] * k[w, j, 1] - e[j, 1] * k[w, j, 0]; d[i] = np.where(c < 0, -1, 1) * D_[w, j]; over = np.where(j == 0, -t[w, j], np.where(j == len(e) - 1, t[w, j] - 1, -1.)) * np.sqrt(L[j]); m[i] = .02 - np.maximum(over, 0) * 40
        return d, m
    return (lambda P: near(P)[0]), (lambda P: np.minimum(near(P)[1], where(P)))
skin_ = lambda P: .008 + pts(S.WHOLE)(P); side2 = lambda P: mn(X(P) - .55, skin_(P)); top_ = lambda P: mn(Y(P) - .60, -.50 - Z(P), skin_(P)); tail_ = lambda P: mn(Z(P) - 1.80, skin_(P))
LINES = [(*line([(-.552, .884), (-.600, .800), (-.618, .735), (-.619, .570), (-.616, .420), (-.606, .368), (-.580, .343), (-.30, .341), (.20, .339), (.480, .338), (.508, .350), (.530, .400), (.549, .562), (.566, .735), (.569, .884)], flank, side2, 120), 0),          # door
         (*line([(.612, -1.874), (.617, -1.60), (.622, -1.20), (.632, -.80), (.640, -.66)], plan, top_), 0), (*line([(0, -.690), (.30, -.672), (.55, -.630), (.640, -.600)], plan, top_), 0),          # bonnet
         (*line([(-.600, .570), (0, .570), (.540, .570)], flank, side2), 0), (*line([(0, .558), (.30, .558), (.560, .558), (.592, .572), (.601, .62), (.606, .75), (.612, .914)], face, tail_, 90), 0), (*line([(0, .916), (.30, .916), (.66, .916)], face, tail_), 0),          # crease of the door, boot lid
         (*line([(-.415, .20), (-.415, .33)], flank, lambda P: mn(X(P) - .80, skin_(P)), 8), 0), (*line([(-2.06, .2625), (-1.80, .2625), (-1.48, .2625)], flank, side2), 0), (*line([(.985, .735), (1.02, .80), (1.10, .865), (1.30, .892)], flank, side2), 0)]
BOX = (-.012, .06, -2.30), (1.0, 1.45, 2.10); SRC = tuple(os.path.join(HERE, p) for p in ('shape.py', 'body.py', 'dims.py', '../car/geo.py', '../car/livery.py'))
def dense(h):
    V, A = mesh_sdf(S.BODY, TAB, *BOX, h); V, A = clip_x0(S.BODY, TAB, V, A); G = grad(S.BODY, TAB, V, 5e-4); G /= np.maximum(np.linalg.norm(G, axis=1), 1e-9)[:, None]; return Mesh(V, A, G)
def weight(m):
    """How much detail a place deserves: little inside the arches and under the floor."""
    c = m.v[m.f].mean(1); w = np.ones(len(c)); w[deep(c) > .02] = .10; w[deep(c) > .10] = .04; w[(c[:, 1] < .182) | (np.abs(m.n[m.f[:, 0], 1] + 1) < .1)] = .06; return w
def skin(fast=False):
    """(painted skin, {glass, lens, ...}) of the right half."""
    m = CL.start(dense(.011 if fast else .0055), BASE)
    for f, n in ZONES: m = CL.zone(m, f, n, 0)
    for i, (f, k, _) in enumerate(LINES): m = CL.panel(m, i, f, k)
    m = CL.finish(m, [(f, k, g) for f, k, g in LINES], 4.5e-4, .16, (S.BODY, TAB), True, weight(m), bw=10.); c = m.fa['col']; own = {k: m.pick(c == CL.PAL[k]) for k in AWAY}; return m.pick(~np.isin(c, [CL.PAL[k] for k in own])), own
def pictures(m):
    m.at['uv'] = np.tile([.9999, .0001], (len(m.v), 1)); s = lambda *a, part='skin', **k: CL.sides(m, *a, part=part, **k); d = lambda *a, part='skin', **k: CL.decal(m, *a, part=part, **k)
    m = CL.decal(CL.decal(m, 'doorR', (.81, .600, -.225), (0, 0, -1), (0, 1, 0), .680, .12, part='skin', face=.3), 'doorL', (-.81, .600, -.225), (0, 0, 1), (0, 1, 0), .680, .12, part='skin', face=.3)          # number and plate: a picture of its own for each side
    m = s('fend', (.74, .800, -1.360), .440, .09, face=.2, up=(0, 1, -.20), dir_=(0, -.10, -1)); m = s('quarter', (.78, .815, .860), .420, .14, face=.2); m = s('sill', (.90, .262, .060), .900, .06, face=.4)
    m = s('crew', (.630, .900, -.790), .300, .09, face=.3, up=(-1, .35, 0)); m = s('stack', (.89, .668, 1.685), .175, .12, face=.3); m = s('skirt', (.92, .228, -1.700), .230, .12, face=.3)
    m = d('band', (0, 1.255, -.170), (-1, 0, 0), (0, .69, 1), .960, .10, face=.2); m = d('hood', (0, .80, -1.690), (-1, 0, 0), (0, .2, 1), .560, .12, face=.3, h=.235); m = d('roof', (0, 1.34, .360), (-1, 0, 0), (0, 0, 1), .62, .08, face=.5)
    m = d('lip', (0, .345, -2.120), (-1, 0, 0), (0, .82, .57), .620, .09, face=.3); m = d('tail', (0, .873, 1.985), (1, 0, 0), (0, 1, 0), .980, .05, face=.4, h=.070); m = d('perf', (0, .464, 1.955), (1, 0, 0), (0, 1, 0), 1.348, .05, face=.4, h=.072)
    m = d('plate', (-.230, 1.030, 1.935), (1, 0, 0), (0, 1, -.26), .480, .05, face=.5, h=.104, part='wing'); m = d('deck', (.330, 1.030, 1.922), (1, 0, 0), (0, 1, -.26), .470, .05, face=.5, part='wing'); m = d('wing', (0, 1.203, 1.800), (-1, 0, 0), (0, .03, 1), 1.10, .05, face=.5, part='wing'); return s('fin', (.655, 1.070, 1.800), .200, .06, face=.5, part='wing')
# ---- colours of the coarse car (ghost) for the baker: name, colour, roughness, metalness
GHOST = [(k, v[0], .7 if v[1] >= .9 else .34, v[1] if v[1] < .45 else 0) for k, v in SLOT.items() if k not in AWAY] + [('glass', '#0a0d10', .08, 0), ('lens', '#9aa0a5', .15, .3), ('grille', '#0c0d0e', .6, 0), ('intake', '#08090a', .8, 0), ('blink', '#c9731f', .3, 0), ('vent', '#101112', .8, 0), ('side', '#08090a', .8, 0), ('louvre', '#08090a', .8, 0), ('corner', '#08090a', .8, 0), ('tail', '#1e0607', .3, 0), ('tyre', '#1b1b1d', .85, 0), ('rim', '#eceae4', .35, 0), ('dark', '#08080a', .8, 0), ('steel', '#a9adb1', .3, .9)]
