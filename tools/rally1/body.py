"""Skin of the two cars: livery, glass, lamps and openings cut into the surface of shape.py. All outlines were read off the photos and carried onto that surface. Right half; the baker mirrors it."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]; sys.path += [os.path.normpath(os.path.join(HERE, p)) for p in ('../rally', '../car')]
import shape as S
from shape import *
from geo import *
import livery as CL
import dims as D
HY = D.HY
# paint slots: colour, metalness; > .9 satin black without clear coat, .5 a film that one can look through from inside. AWAY leaves the paint in the baker
SLOT = dict(navy=('#11164a', 0), sky=('#7ea8e6', 0), red=('#ee2f25', 0), white=('#f1f2f2', 0)) if HY else dict(silver=('#8f9398', .42), red=('#ee2c1f', 0), ink=('#14161c', 0), white=('#f1f2f2', 0), sky=('#2f6fd0', 0))
SLOT.update(black=('#0b0c0d', 0), film=('#0a0a0c', .5), satin=('#121316', 1), inner=('#0b0b0c', 1), edge=('#08080a', 1), refl=('#a50f14', 0), helmsep=('#ffffff', 0), glass=('#000000', 0), lens=('#ffffff', 0), grille=('#000000', 0), intake=('#000000', 0), vent=('#000000', 0), duct=('#000000', 0), tail=('#ff0000', 0), rev=('#ffffff', 0))
AWAY = ('glass', 'lens', 'grille', 'intake', 'vent', 'duct', 'tail', 'rev'); BASE = 'navy' if HY else 'silver'
CL.PAL = {k: i for i, k in enumerate(SLOT)}; CL.PART = dict(skin=0, wing=1)
CL.ATLAS = dict(doorL=[4, 4, 1170, 363], doorR=[4, 371, 1170, 363], fend=[1184, 4, 520, 200], num=[1712, 4, 220, 300], corner=[1184, 212, 400, 300], sun=[1600, 312, 244, 244], plate=[1184, 520, 400, 210], band=[4, 742, 1000, 170], names=[4, 920, 1500, 92], hood=[4, 1020, 800, 560], roof=[812, 1020, 560, 400], crew=[1380, 1020, 560, 200], tail=[4, 1588, 1300, 190], wing=[4, 1786, 1500, 150], post=[4, 1944, 900, 70]) if HY else \
           dict(doorL=[4, 4, 1372, 409], doorR=[4, 421, 1372, 409], hood=[1384, 4, 656, 460], crew=[1384, 472, 560, 200], num=[1384, 680, 400, 124], band=[4, 838, 1040, 190], roof=[4, 1036, 560, 400], plate=[572, 1036, 560, 300], chin=[1140, 1036, 500, 130], quarter=[1140, 1174, 560, 160], tyre=[572, 1344, 400, 110], corner=[980, 1344, 400, 160], tail=[4, 1512, 1300, 190], wing=[4, 1710, 1500, 150], post=[4, 1868, 900, 70], sill=[4, 1946, 1200, 90])
vec_holes = vec(S.holes); deep = lambda P: -pts(S.WHOLE)(P) - .012                     # inside of the wheel arches
flat3 = lambda a, b: (lambda P: np.stack([a(P), b(P)], 1))
flank, plan, face = flat3(Z, Y), flat3(X, Z), flat3(X, Y); rear = lambda P: np.stack([X(P) - Z(P), Y(P)], 1)      # rear unrolls the corner of the tail
def area(at_, p, r, *masks):
    f = inpoly(p, r); return lambda P: mn(f(at_(P)), *[m(P) for m in masks])
def even(p, r, at_, *masks):
    """The same for an outline that crosses the middle: given from the middle outwards and back."""
    return area(at_, list(p) + [(-x, y) for x, y in p[-2:0:-1]], r, *masks)
up = lambda y: (lambda P: Y(P) - y); front_ = lambda z: (lambda P: z - Z(P)); back_ = lambda z: (lambda P: Z(P) - z); out = lambda x: (lambda P: X(P) - x); under = lambda y: (lambda P: y - Y(P)); within = lambda x: (lambda P: x - X(P))
lin = lambda *p: (lambda z, q=np.array(p, float): np.interp(z, q[:, 0], q[:, 1]))
# ---- glass
SCREEN = [(0, -1.168), (.24, -1.150), (.48, -1.090), (.62, -1.020), (.712, -.935), (.680, -.780), (.640, -.560), (.596, -.390), (.545, -.262), (.49, -.248), (.28, -.296), (0, -.330)] if HY else [(0, -1.175), (.24, -1.155), (.48, -1.090), (.62, -1.015), (.708, -.925), (.676, -.770), (.630, -.560), (.590, -.420), (.545, -.318), (.48, -.300), (.28, -.342), (0, -.372)]
screen = even(SCREEN, .014, plan, up(.80)); EDGE = -.590 if HY else -.655; strip = lambda P: mn(screen(P), Z(P) - EDGE - .46 * X(P) ** 2)          # dark band along the top
SIDE = [(-.835, .842), (-.652, 1.000), (-.440, 1.126), (-.27, 1.196), (.036, 1.240), (.372, 1.256), (.939, 1.240), (1.276, 1.210), (1.470, 1.152), (1.545, 1.095), (1.278, .992), (.960, .972), (.213, .926), (-.433, .880)] if HY else [(-.845, .885), (-.66, 1.030), (-.47, 1.140), (-.32, 1.202), (-.15, 1.238), (.10, 1.254), (.38, 1.248), (.62, 1.222), (.82, 1.180), (.915, 1.136), (.945, 1.100), (.90, 1.074), (.66, 1.033), (.20, .958), (-.10, .925), (-.55, .886), (-.76, .873)]
window = area(flank, SIDE, .018, out(.38)); MIDP = (lambda y: .273 + .11 * (y - .93)) if HY else (lambda y: .238 + .28 * (y - .97)); post = lambda P: np.abs(Z(P) - MIDP(Y(P))) - (.064 if HY else .034)
bar = lambda P: np.abs(Z(P) + .560 - .30 * (Y(P) - .9)) - .010                                                         # upright of the small triangle in front
pane = lambda P: mn(window(P) - .017, post(P), bar(P), (.930 if HY else 1.0) - Z(P)); film = lambda P: mn(pane(P), Z(P) - .34) if HY else mn(pane(P), mx(Z(P) - .25, .168 + .28 * (Y(P) - .97) - Z(P) + .0) * 0 + Z(P) - .010)
BACK = [(0, 1.238), (.44, 1.226), (.500, 1.195), (.575, 1.030), (.55, 1.000), (0, .985)] if HY else [(0, 1.245), (.33, 1.236), (.392, 1.205), (.470, 1.085), (.44, 1.060), (0, 1.052)]
hatchglass = even(BACK, .02, face, back_(1.15))
# ---- openings in front
LENS = [(.398, .560), (.516, .604), (.641, .652), (.700, .688), (.722, .690), (.716, .650), (.690, .600), (.612, .538), (.541, .484), (.466, .522)] if HY else [(.424, .604), (.494, .642), (.595, .692), (.694, .742), (.726, .752), (.738, .705), (.716, .632), (.648, .570), (.549, .534), (.484, .540)]
lens = area(face, LENS, .007, front_(-1.50), out(.3))
GRILLE = [(0, .470), (.372, .471), (.366, .360), (.362, .242), (0, .245)] if HY else [(0, .352), (.262, .347), (.262, .152), (0, .150)]
grille = even(GRILLE, .008, face, front_(-1.7))
SLOT_ = [(0, .668), (.092, .667), (.097, .651), (.071, .627), (0, .627)] if HY else [(0, .610), (.262, .612), (.332, .590), (.300, .578), (.105, .574), (0, .572)]; slit = even(SLOT_, .004, face, front_(-1.7))
CHEEK = [(.398, .442), (.436, .400), (.443, .262), (.394, .268)] if HY else [(.520, .345), (.604, .372), (.612, .318), (.566, .262), (.530, .274)]; cheek = area(face, CHEEK, .008, front_(-1.7), out(.2)); intake = lambda P: mx(slit(P), cheek(P))
VENTS = [[(.532, -1.452), (.421, -1.500), (.330, -1.862), (.346, -1.886), (.412, -1.880), (.445, -1.800)], [(.684, -1.045), (.518, -1.092), (.458, -1.336), (.560, -1.398)]] if HY else [[(.436, -1.655), (.470, -1.690), (.598, -1.690), (.645, -1.610), (.668, -1.300), (.610, -1.238), (.515, -1.262)]]
_v = [area(plan, p, .012, up(.5)) for p in VENTS]; vent = lambda P: mx(*[f(P) for f in _v], np.full(len(P), -1.))
# ---- tail
TAIL = [(-.575, .842), (-.66, .868), (-.93, .888), (-1.36, .892), (-1.508, .868), (-1.508, .834), (-1.42, .822), (-1.30, .797), (-1.20, .776), (-1.08, .776), (-.84, .810)] if HY else [(-.500, .952), (-.62, .986), (-.84, 1.004), (-1.175, 1.000), (-1.205, .910), (-1.25, .893), (-1.13, .880), (-.95, .868), (-.80, .870), (-.62, .908)]
lamp = area(rear, TAIL, .006, back_(1.05), out(.30)); lampedge = lambda P: lamp(P) + .007
REDL = lin((-1.51, .846), (-1.28, .838), (-1.262, .838), (-1.16, .848), (-1.15, .880), (-1.06, .880), (-1.04, .845), (-.85, .838), (-.60, .836)); CLEAR = [(-.74, .964), (-1.06, .968), (-1.082, .914), (-.87, .902)]
clearlamp = (lambda P: mn(lamp(P) - .003, Y(P) - REDL(X(P) - Z(P)), np.abs(X(P) - Z(P) + 1.268) - .006, .0 - (X(P) - Z(P)) - .88)) if HY else area(rear, CLEAR, .005, back_(1.1), out(.38)); smoke = (lambda P: mn(lamp(P) - .003, Y(P) - REDL(X(P) - Z(P)), (X(P) - Z(P)) + .88)) if HY else None
LINE_ = lin((0, .851), (.36, .851)) if HY else lin((0, .968), (.27, .966), (.345, .952), (.42, .913), (.50, .892)); ln = lambda P: mn((.0060 if HY else .0085) - np.abs(Y(P) - LINE_(X(P))), (.352 if HY else .505) - X(P), Z(P) - 1.5)
bar2 = (lambda P: np.full(len(P), -1.)) if HY else area(face, [(.36, .986), (.60, .986), (.60, 1.006), (.372, 1.006)], .002, back_(1.35)); redline = lambda P: mx(ln(P), bar2(P))
DUCT = [(.313, .462), (.634, .455), (.638, .346), (.316, .353)] if HY else [(0, .656), (.376, .658), (.480, .666), (.524, .662), (.492, .618), (.382, .553), (.250, .517), (0, .507)]
duct = area(face, DUCT, .014, back_(1.7), out(.2)) if HY else even(DUCT, .010, face, back_(1.7)); HONEY = [(.480, .880), (.452, .815), (.600, .796), (.895, .840), (.968, .878), (.962, .932), (.880, 1.046), (.660, .978)]; honey = None if HY else area(flank, HONEY, .016, out(.4))
hood = lambda P: mn(Y(P) - .55, -.94 - Z(P)); roof = lambda P: mn(Y(P) - 1.20, Z(P) + .42); low = lambda P: mn(.215 - Y(P), Z(P) - 1.50)
b_edge = lambda P: mn(.010 - pts(vec_holes)(P), .440 - Y(P), -1.40 - Z(P))      # rubber edge in front of the wheel
if HY:      # light blue bonnet with dark stripes, red along its edges and round the corner of the bumper, red and dark wedges on the doors
    RIM = lin((-2.04, .372), (-1.98, .453), (-1.86, .561), (-1.749, .631), (-1.60, .659), (-1.457, .655), (-1.21, .655), (-.95, .655))
    z_sky = lambda P: mn(hood(P), RIM(Z(P)) - X(P), Y(P) - .562); z_rim = lambda P: mn(hood(P), .745 - X(P), Y(P) - .562)
    SL, SR = lin((-2.04, .345), (-1.927, .419), (-1.448, .600), (-1.38, .628)), lin((-2.04, .232), (-1.939, .305), (-1.541, .385), (-1.38, .470)); z_stripe = lambda P: mn(z_sky(P), SL(Z(P)) - X(P), X(P) - SR(Z(P)), -1.395 - Z(P)); z_wedge = area(plan, [(.470, -1.400), (.652, -1.400), (.652, -1.200), (.700, -.950), (.560, -.950), (.515, -1.090)], .004, hood)
    z_swoosh = lambda P: mn(_sw(face(P)), -1.47 - Z(P) + .8 * (X(P) - .90)); _sw = inpoly([(.728, .656), (.724, .595), (.725, .483), (.718, .350), (.672, .272), (.572, .238), (.472, .248), (.60, .224), (.758, .214), (.99, .222), (.99, .632)], .004)
    z_lip = lambda P: mn(_li(face(P)), -1.55 - Z(P)); _li = inpoly([(-.1, .192), (.467, .164), (.623, .155), (.736, .154), (.882, .180), (.98, .200), (.98, .142), (.741, .106), (.473, .116), (-.1, .144)], .002)
    _aw = lin((-1.74, .060), (-1.62, .046), (-1.40, .030), (-1.20, .0)); z_lipf = lambda P: mn(_aw(Z(P)) - pts(vec_holes)(P), Y(P) - .55, -1.20 - Z(P), X(P) - .70); z_arch = area(flank, [(-1.06, .10), (-1.06, .50), (-1.00, .600), (-.965, .652), (-.84, .662), (-.84, .10)], .003, out(.60)); z_archsky = area(flank, [(-1.04, .560), (-.84, .530), (-.84, .440), (-1.02, .470)], .002, out(.80))
    z_band = area(flank, [(-.90, .800), (-.60, .770), (.207, .782), (.586, .760), (.778, .818), (1.465, .925), (1.80, .975), (1.9, 1.20), (-1.0, 1.20), (-1.0, .82)], .003, out(.35), under(1.20), back_(-.885)); z_under = area(flank, [(-.885, .800), (-.55, .812), (-.10, .860), (.05, .935), (-.45, .900), (-.885, .860)], .002, out(.5), back_(-.885))
    z_door = area(flank, [(-.91, .08), (-.700, .08), (-.700, .245), (-.625, .517), (-.60, .60), (-.91, .60)], .003, out(.5), back_(-.886)); z_rear = area(flank, [(.367, .441), (.640, .632), (.779, .759), (.873, .796), (1.20, .836), (1.40, .86), (1.24, .775), (1.10, .740), (.980, .600), (.940, .426), (.729, .418)], .003, out(.5))
    z_sill = area(flank, [(-.70, .05), (-.645, .245), (.041, .309), (.227, .356), (.729, .415), (.955, .426), (1.2, .30), (1.2, .05)], .002, out(.5)); z_post = lambda P: mn(-.30 - Z(P) + .0, Y(P) - .86, Z(P) + 1.02, X(P) - .45)
    z_rfront = lambda P: mn(roof(P), mx(.10 - Z(P) - .9 * X(P), X(P) - .455)); z_rside = lambda P: mn(Y(P) - 1.19, X(P) - .455, Z(P) + .40, 1.56 - Z(P)); z_rwhite = lambda P: mn(roof(P), .27 - Z(P) - .9 * X(P)); z_rsky = lambda P: mn(roof(P), 1.56 - Z(P))
    z_gate = even([(0, .846), (.349, .840), (.566, .800), (.540, .718), (.498, .680), (.440, .670), (0, .672)], .006, face, back_(1.5)); z_tail = lambda P: mn(_tl(face(P)), Z(P) - 1.45); _tl = inpoly([(-.3, .86), (.40, .86), (.70, .80), (.99, .80), (.99, .745), (.80, .742), (.690, .704), (.610, .600), (.324, .638), (.230, .585), (-.3, .578)], .003)
    z_top = lambda P: mn(Z(P) - 1.52, Y(P) - .850, .585 - X(P)); z_low = lambda P: mn(Z(P) - 1.45, lin((0, .481), (.62, .474), (.672, .407), (.95, .378))(X(P)) - Y(P)); z_frame = even([(0, .560), (.386, .556), (.414, .501), (.447, .380), (.464, .298), (.464, .218), (0, .232)], .004, face, front_(-1.7)); z_chin = lambda P: mn(.118 - Y(P), -1.55 - Z(P))
    LIV = [(z_band, 'sky'), (z_under, 'red'), (z_door, 'red'), (z_rear, 'red'), (z_sill, 'satin'), (z_rim, 'red'), (z_sky, 'sky'), (z_stripe, 'navy'), (z_wedge, 'red'), (z_post, 'red'), (z_rsky, 'sky'), (z_rwhite, 'white'), (z_rfront, 'red'), (z_rside, 'red'), (z_swoosh, 'red'), (z_arch, 'red'), (z_lipf, 'red'), (z_archsky, 'sky'), (z_lip, 'red'), (z_chin, 'satin'), (z_tail, 'red'), (z_gate, 'sky'), (z_top, 'black'), (z_low, 'satin'), (z_frame, 'satin')]
else:       # silver; the letters come as a picture
    z_mouth = lambda P: mn(_mo(face(P)), -1.55 - Z(P)); _mo = inpoly([(-.4, .426), (.220, .424), (.300, .372), (.600, .392), (.645, .385), (.640, .300), (.735, .150), (.735, .03), (-.4, .03)], .005); z_chin = lambda P: mn(.118 - Y(P), -1.55 - Z(P))
    z_dark = even([(0, 1.06), (.56, 1.06), (.55, .890), (.488, .880), (.484, .800), (.470, .738), (.420, .714), (0, .710)], .02, face, back_(1.48)); z_rear = lambda P: mn(Z(P) - 1.50, lin((0, .497), (.60, .462), (.95, .350))(X(P)) - Y(P))
    z_arrow = area(face, [(.47, .215), (.50, .245), (.488, .256), (.525, .262), (.518, .224), (.508, .236), (.480, .206)], .001, front_(-1.7)); z_fin = lambda P: mn(Y(P) - 1.14, Z(P) - 1.17, .62 - X(P))
    LIV = [(z_mouth, 'black'), (z_chin, 'satin'), (z_dark, 'black'), (z_fin, 'black'), (z_rear, 'satin')]
REFL = [(-.99, .405), (-1.17, .395), (-1.17, .372), (-.985, .382)] if HY else [(-.80, .395), (-.99, .408), (-.99, .386), (-.795, .372)]; reflector = area(rear, REFL, .005, back_(1.5), out(.5))
ZONES = LIV + [(b_edge, 'edge'), (low, 'satin'), (screen, 'black'), (strip, 'film'), (lambda P: mn(screen(P) - .020, -strip(P)), 'glass'), (window, 'black'), (pane, 'glass'), (film, 'film'), (hatchglass, 'black'), (lambda P: hatchglass(P) - .022, 'glass'), (grille, 'grille'), (intake, 'intake'), (lens, 'lens'), (vent, 'vent'), (duct, 'duct'), (reflector, 'refl'), (lampedge, 'edge')] + ([(lambda P: lamp(P) - .003, 'tail'), (smoke, 'black'), (clearlamp, 'rev')] if HY else [(lamp, 'tail'), (clearlamp, 'rev'), (honey, 'duct')]) + [(redline, 'tail'), (deep, 'inner')]
# ---- panel gaps: (signed distance to the line, where it exists, distance of the fasteners)
def line(p, flat, where, n=60):
    """Gap along points in the plane that flat(P) -> (a, b) picks out."""
    A = smooth_path(np.array(p, float), n); a, e = A[:-1], np.diff(A, axis=0); L = (e * e).sum(1); lo, hi = A.min(0) - .06, A.max(0) + .06
    def near(P):
        q = flat(P); d, m = np.full(len(q), 1.), np.full(len(q), -1.); I = np.nonzero(((q > lo) & (q < hi)).all(1))[0]
        for s in range(0, len(I), 6000):
            i = I[s:s + 6000]; k = q[i, None] - a; t = (k * e).sum(2) / L; u = np.clip(t, 0, 1); r = k - u[..., None] * e; D_ = np.sqrt((r * r).sum(2)); j = D_.argmin(1); w = np.arange(len(i)); c = e[j, 0] * k[w, j, 1] - e[j, 1] * k[w, j, 0]; d[i] = np.where(c < 0, -1, 1) * D_[w, j]; over = np.where(j == 0, -t[w, j], np.where(j == len(e) - 1, t[w, j] - 1, -1.)) * np.sqrt(L[j]); m[i] = .02 - np.maximum(over, 0) * 40
        return d, m
    return (lambda P: near(P)[0]), (lambda P: np.minimum(near(P)[1], where(P)))
skin_ = lambda P: .008 + pts(S.WHOLE)(P); side_ = lambda P: mn(X(P) - .55, skin_(P)); top_ = lambda P: mn(Y(P) - .50, -.86 - Z(P), skin_(P)); tail_ = lambda P: mn(Z(P) - 1.25, skin_(P))
LINES = [(*line([(.726, -.94), (.752, -1.06), (.758, -1.25), (.752, -1.45), (.735, -1.62)], plan, top_, 60), 0)]
LINES += [(*line([(.214, .922), (.206, .80), (.206, .60), (.190, .40), (.160, .24)], flank, side_), 0), (*line([(1.10, .985), (1.085, .900), (1.02, .842), (.960, .795), (.905, .700)], flank, side_), 0), (*line([(-.600, .874), (-.600, .874 - .01), (-.868, .842)], flank, side_), 0), (*line([(.935, .655), (.870, .655), (.735, .640)], face, lambda P: mn(-1.20 - Z(P), skin_(P))), 0), (*line([(0, .600), (.20, .600), (.40, .630), (.560, .680), (.600, .760)], face, tail_, 60), 0)] if HY else \
         [(*line([(.246, .952), (.250, .82), (.252, .70), (.285, .52), (.290, .430), (.235, .315), (.120, .235), (-.05, .208), (-.45, .200), (-.80, .196)], flank, side_, 90), 0), (*line([(-.830, .872), (-.850, .800), (-.852, .72)], flank, side_), 0), (*line([(.470, .795), (.520, .700), (.600, .600), (.690, .530)], flank, side_), 0), (*line([(0, .640), (.20, .640), (.30, .626), (.365, .604)], face, lambda P: mn(-1.9 - Z(P), skin_(P))), 0), (*line([(0, .690), (.30, .692), (.44, .704), (.510, .760), (.500, .850)], face, tail_, 60), 0)]
BOX = (-.012, .06, -2.25), (1.0, 1.45, 2.06); SRC = tuple(os.path.join(HERE, p) for p in ('shape.py', 'body.py', 'dims.py', '../car/geo.py', '../car/livery.py'))
def dense(h):
    V, A = mesh_sdf(S.BODY, TAB, *BOX, h); V, A = clip_x0(S.BODY, TAB, V, A); G = grad(S.BODY, TAB, V, 5e-4); G /= np.maximum(np.linalg.norm(G, axis=1), 1e-9)[:, None]; return Mesh(V, A, G)
def weight(m):
    """How much detail a place deserves: little inside the arches and under the floor."""
    c = m.v[m.f].mean(1); w = np.ones(len(c)); w[deep(c) > .02] = .10; w[deep(c) > .10] = .04; w[c[:, 1] < .130] = .05; return w
def skin(fast=False):
    """(painted skin, {glass, lens, ...}) of the right half."""
    m = CL.start(dense(.011 if fast else .0055), BASE)
    for f, n in ZONES: m = CL.zone(m, f, n, 0)
    for i, (f, k, _) in enumerate(LINES): m = CL.panel(m, i, f, k)
    m = CL.finish(m, [(f, k, g) for f, k, g in LINES], 4.5e-4, .16, (S.BODY, TAB), True, weight(m), bw=10.); c = m.fa['col']; own = {k: m.pick(c == CL.PAL[k]) for k in AWAY}; return m.pick(~np.isin(c, [CL.PAL[k] for k in own])), own
def pictures(m):
    m.at['uv'] = np.tile([.9999, .0001], (len(m.v), 1)); s = lambda *a, part='skin', **k: CL.sides(m, *a, part=part, **k); d = lambda *a, part='skin', **k: CL.decal(m, *a, part=part, **k); a = math.radians(35); N = (-math.cos(a), 0, -math.sin(a)); ba = math.radians(40); R_ = (math.cos(ba), 0, -math.sin(ba))
    sill = lambda n, o, w, depth, **k: CL.decal(CL.decal(m, n + 'R', o, (0, 0, -1), (0, 1, 0), w, depth, part='skin', **k), n + 'L', np.array(o) * (-1, 1, 1), (0, 0, 1), (0, 1, 0), w, depth, part='skin', **k)          # a picture of its own for each side
    if HY:
        m = sill('door', (.86, .535, -.055), 1.560, .16, face=.3); m = s('fend', (.850, .790, -1.200), .520, .11, face=.15, up=(-.62, .78, 0), flip=True); m = s('names', (.80, .868, .640), 1.20, .16, face=.2, up=(0, 1, -.0), dir_=(0, -.085, -1)); m = s('crew', (.66, 1.090, .640), .470, .20, face=.2); m = s('num', (.66, 1.082, .290), .100, .20, face=.2, h=.150); m = s('post', (.66, 1.052, -.600), .48, .25, face=.1, up=(0, .9, .55), dir_=(0, -.52, -.85))
        m = d('band', (0, 1.228, -.462), (-1, 0, 0), (0, .47, 1), 1.000, .12, face=.3); m = d('hood', (0, .770, -1.560), (-1, 0, 0), (0, .25, 1), .600, .14, face=.3, h=.700); m = d('roof', (0, 1.37, .840), (-1, 0, 0), (0, 0, 1), .66, .08, face=.5)
        m = s('sun', (.600, .420, -1.94), .115, .12, face=.2, dir_=N); m = d('tail', (0, .757, 1.90), (1, 0, 0), (0, 1, 0), .900, .16, face=.2); m = s('corner', (.915, .570, 1.800), .200, .10, face=.3, dir_=R_)
        m = d('wing', (0, 1.420, 2.115), (1, 0, 0), (0, 1, 0), .90, .048, face=.2, part='wing'); return s('plate', (.772, 1.170, 2.000), .250, .03, part='wing', face=.5)
    m = sill('door', (.86, .635, .300), 2.450, .27, face=.04); m = s('sill', (.89, .181, -.100), .780, .05, face=.4, part='wing'); m = s('crew', (.62, 1.110, .590), .400, .20, face=.2); m = s('num', (.68, 1.130, .100), .170, .20, face=.2, h=.170); m = s('post', (.66, 1.075, -.620), .50, .25, face=.1, up=(0, .9, .55), dir_=(0, -.55, -.83))
    m = d('band', (0, 1.205, -.530), (-1, 0, 0), (0, .47, 1), 1.040, .14, face=.3); m = d('hood', (0, .785, -1.560), (-1, 0, 0), (0, .25, 1), .840, .14, face=.3); m = d('roof', (0, 1.34, .640), (-1, 0, 0), (0, .10, 1), .60, .08, face=.5)
    m = s('chin', (.44, .470, -2.00), .170, .12, face=.2, dir_=(-math.cos(math.radians(15)), 0, -math.sin(math.radians(15)))); m = s('tyre', (.640, .480, -1.93), .190, .12, face=.2, dir_=(-math.cos(a), 0, -math.sin(a))); m = s('corner', (.900, .560, 1.690), .190, .10, face=.3, dir_=R_); m = s('quarter', (.66, 1.140, 1.050), .230, .20, face=.2, up=(0, 1, -.3))
    m = d('tail', (0, .775, 1.80), (1, 0, 0), (0, 1, 0), .780, .16, face=.2); m = d('wing', (0, 1.375, 2.00), (1, 0, 0), (0, 1, 0), .96, .20, face=.2, part='wing'); return s('plate', (.560, 1.180, 1.650), .330, .03, part='wing', face=.5)
# ---- colours of the coarse car (ghost) for the baker: name, colour, roughness, metalness
GHOST = [(k, v[0], .7 if v[1] >= .9 else .34, v[1] if v[1] < .45 else 0) for k, v in SLOT.items() if k not in AWAY] + [('glass', '#0a0d10', .08, 0), ('lens', '#8b9196', .15, .3), ('grille', '#0c0d0e', .6, 0), ('intake', '#08090a', .8, 0), ('vent', '#08090a', .8, 0), ('duct', '#08090a', .8, 0), ('tail', '#9a0a0c', .3, 0), ('rev', '#c9ccce', .2, .2), ('tyre', '#1b1b1d', .85, 0), ('rim', '#25272b' if HY else '#6d7278', .35, .5), ('dark', '#08080a', .8, 0), ('steel', '#a9adb1', .3, .9)]
