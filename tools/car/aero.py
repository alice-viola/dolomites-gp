"""Aerodynamic parts: wings, end plates, floor, diffuser, barge boards, flip-ups, camera pods, gearbox and crash structure."""
import math
import numpy as np
from numba import njit
from scipy.interpolate import PchipInterpolator, CubicSpline
from geo import *
from geo import grad as geo_grad
from trim import sw, region
from livery import PART

rad = math.radians
def tab(*p, s=0.):
    p = np.array(p, float); f = PchipInterpolator(p[:, 0], p[:, 1]); return lambda x: f(np.clip(x, p[0, 0], p[-1, 0]))
def y_ref(z): return .040 + .016 * (z + 1.)      # reference plane (top of the plank), 0.9 degrees of rake
def y_step(z): return y_ref(z) + .050

def wing(xs, zl, yl, ch, an, t, cam, n=17, te=.012, caps=(True, True), pos=.42):
    """Inverted aerofoil lofted along x; zl, yl, ch, an, t, cam are functions of x (leading edge, chord, incidence, thickness, camber)."""
    S = []
    for x in xs:
        s = foil(n, float(t(x)) if callable(t) else t, float(cam(x)) if callable(cam) else cam, pos, te); a = float(an(x)); c = float(ch(x)); u, v = s[:, 0] * c, -s[:, 1] * c; S.append(np.stack([np.full(len(s), x), float(yl(x)) + u * math.sin(a) + v * math.cos(a), float(zl(x)) + u * math.cos(a) - v * math.sin(a)], 1))
    m = loft(S, caps=caps); m.at['uv'] = np.stack([m.v[:, 0], m.v[:, 2] * 1.1 + m.v[:, 1] * .3], 1); return m

def span(a, b, n, p=1.): u = np.linspace(-1, 1, n); return (a + b) / 2 + (b - a) / 2 * np.sign(u) * (1 - (1 - np.abs(u)) ** p)
def sidep(xf):
    """plate surface in the (z, y) plane at x = xf(z, y)"""
    return lambda P: np.stack([xf(P[:, 0], P[:, 1]) * np.ones(len(P)), P[:, 1], P[:, 0]], 1)
def topp(yf):
    """plate surface in the (x, z) plane at y = yf(x, z)"""
    return lambda P: np.stack([P[:, 0], yf(P[:, 0], P[:, 1]) * np.ones(len(P)), P[:, 1]], 1)
def both(m): return [m, m.mirror()]
def tag(m, k): return m.set('part', PART[k])

# ------------------------------------------------------------------ front wing
FW_X = .672
def fw_plate(z, y):
    """Inner face of the front end plate: S-shaped seen from the front, turning outwards ahead of the tyre."""
    k = np.clip((z + 2.26) / .28, 0, 1); u = np.clip((y - .215) / .125, 0, 1); return FW_X - .046 * u * u * (3 - 2 * u) + .016 * k * k * (3 - 2 * k)
def front_wing():
    A = lambda f: (lambda x: f(abs(x)))
    zl = A(tab((0, -2.530), (.1, -2.530), (.25, -2.522), (.45, -2.502), (.68, -2.478))); yl = A(tab((0, .154), (.1, .150), (.2, .140), (.30, .135), (.40, .143), (.5, .170), (.6, .201), (.68, .213))); ch = A(tab((0, .318), (.12, .308), (.3, .276), (.45, .256), (.68, .236))); an = A(tab((0, rad(2)), (.2, rad(4)), (.4, rad(8)), (.55, rad(8)), (.68, rad(6))))
    out = dict(paint=[], carbon=[], trim=[]); xs = np.r_[-span(0, FW_X, 29)[::-1], span(0, FW_X, 29)[1:]]
    out['paint'].append(tag(wing(xs, zl, yl, ch, an, .105, .060, n=21), 'fwmain'))
    # two flaps from the flank of the nose to the end plate; their trailing edge follows the measured height
    ty = tab((.06, .258), (.10, .264), (.15, .272), (.25, .300), (.35, .324), (.45, .331), (.52, .328), (.60, .316), (.68, .304)); c1, c2 = tab((.06, .100), (.2, .125), (.4, .134), (.68, .126)), tab((.06, .088), (.2, .112), (.4, .120), (.68, .112))
    z1 = lambda x: zl(x) + ch(x) * np.cos(an(x)) - .030; y1 = lambda x: yl(x) + ch(x) * np.sin(an(x)) + .0145; md = lambda x: np.arcsin(np.clip((ty(x) - y1(x) - .0085) / (c1(x) + c2(x)), .02, .9)); a1, a2 = (lambda x: md(x) * .70), (lambda x: md(x) * 1.32)
    z2 = lambda x: z1(x) + c1(x) * np.cos(a1(x)) - .009; y2 = lambda x: y1(x) + c1(x) * np.sin(a1(x)) + .0085; sp = np.r_[np.linspace(.060, .115, 4)[:-1], span(.115, FW_X - .012, 19, 1.4)]
    f1 = wing(sp, z1, y1, c1, a1, .095, .095, n=15); f2 = wing(sp, z2, y2, c2, a2, .095, .100, n=15); out['paint'] += both(tag(f1, 'fwflap')) + both(tag(f2, 'fwflap'))
    # gurney strip on the last flap
    g = []
    for x in np.linspace(.100, FW_X - .030, 28): a = float(a2(x)); c = float(c2(x)); g.append([x, float(y2(x)) + c * math.sin(a) + .004, float(z2(x)) + c * math.cos(a) + .0005])
    out['carbon'] += both(sweep(g, superring(.0011, .0055, 8, 5), up=(0, .8, -.6)))
    # end plate with a bright rolled front edge, foot plate and outer fin
    fe = [(-2.572, .146), (-2.574, .190), (-2.566, .240), (-2.542, .292), (-2.497, .333), (-2.43, .350)]
    o = outline([(-2.572, .144, .008), (-2.574, .20, .05), (-2.555, .27, .06), (-2.500, .335, .05), (-2.36, .356, .08), (-2.02, .366, .020), (-1.966, .345, .030), (-1.985, .27, .06), (-1.962, .20, .05), (-1.966, .144, .010)], step=.016); out['paint'] += both(tag(plate(o, .0085, sidep(lambda z, y: fw_plate(z, y) + .004), step=.024), 'fwplate'))
    P = smooth_path([[float(fw_plate(z, y)) + .004, y, z] for z, y in fe], 26); e = sweep(P, superring(.0062, .0068, 10, 2.2), up=(1, 0, 0), scale=np.r_[.8, np.ones(22), .85, .6, .35]); e.set('uv', sw('alu')); out['trim'] += both(e)
    o = outline([(.612, -2.520, .02), (.655, -2.572, .02), (.716, -2.545, .03), (.722, -2.40, .05), (.712, -2.02, .03), (.690, -1.972, .02), (.655, -1.972, .02), (.622, -2.08, .06)], step=.016); out['carbon'] += both(plate(o, .0050, topp(lambda x, z: .1455 + .004 * np.clip((x - .69) / .03, 0, 1.2) ** 2 + .012 * np.clip((.640 - x) / .035, 0, 1.2) ** 2 * np.clip((z + 2.3) / .2, 0, 1)), step=.022))
    o = outline([(.632, -2.400, .01), (.700, -2.330, .03), (.716, -2.060, .015), (.640, -2.010, .01)], step=.014); out['carbon'] += both(plate(o, .0035, topp(lambda x, z: .300 + .10 * np.clip((z + 2.40) / .39, 0, 1) ** 2 * .38 + (x - .63) * .05), step=.022))
    # flap hangers, adjusters
    for x in (.262, .468):
        q0, q1, q2 = (float(z1(x)) - .045, float(y1(x)) + .004), (float(z2(x)) - .01, float(y2(x)) + .024), (float(z2(x)) + float(c2(x)) * .80, float(y2(x)) + float(c2(x)) * math.sin(float(a2(x))) * .80 + .012)
        o = outline([q0, (q0[0] + .03, q0[1] + .022), q1, q2, (q2[0] + .004, q2[1] - .022), (q1[0], q1[1] - .036), (q0[0] + .02, q0[1] - .012)], r=.010, step=.012); out['carbon'] += both(plate(o, .003, sidep(lambda z, y: x), step=.02))
    x = .588; z0, y0 = float(z2(x)), float(y2(x)); o = outline([(z0 - .075, y0 - .012, .01), (z0 - .03, y0 + .030, .02), (z0 + .085, y0 + .052, .012), (z0 + .108, y0 + .050, .010), (z0 + .110, y0 + .006, .01), (z0 + .02, y0 - .012, .02)], step=.012); out['carbon'] += both(plate(o, .0045, sidep(lambda z, y: x), step=.02))
    return out

# ------------------------------------------------------------------ rear wing
RW_X = .4925
def end_plate(louvres=True):
    o = outline([(1.612, .70, .06), (1.622, .890, .022), (2.050, .890, .016), (2.050, .47, .05), (2.030, .375, .05), (1.905, .350, .05), (1.790, .385, .08), (1.715, .490, .10), (1.640, .590, .10)], step=.022)
    hol = [outline([(1.662 + i * .004, .858 - i * .026, .004), (1.662 + i * .004 + .110, .858 - i * .026 + .010, .004), (1.662 + i * .004 + .110, .858 - i * .026 + .001, .004), (1.662 + i * .004, .858 - i * .026 - .009, .004)], step=.014) for i in range(4 if louvres else 0)]
    return tag(plate(o, .009, sidep(lambda z, y: RW_X + .0045 - .010 * np.clip((.46 - y) / .12, 0, 1) ** 2), step=.030, holes=hol, edge=4), 'rwplate')
def rw_dip(x): return .034 * (.5 + .5 * np.cos(math.pi * np.clip(np.asarray(x) / .43, -1, 1)))       # the main plane hangs lower in the middle
def rear_wing():
    out = dict(paint=[], carbon=[], trim=[]); xs = np.linspace(-RW_X, RW_X, 29); k = lambda v: (lambda x: v)
    out['paint'].append(tag(wing(xs, k(1.638), lambda x: .738 - rw_dip(x), k(.262), lambda x: rad(8) + rw_dip(x) * 3.2, .100, .115, n=21), 'rwmain'))
    out['paint'].append(tag(wing(xs, k(1.866), k(.796), k(.194), k(rad(29)), .085, .105, n=19), 'rwflap'))
    a = rad(29); y, z = .796 + .194 * math.sin(a), 1.866 + .194 * math.cos(a); g = sweep([[x, y + .005, z + .002] for x in (-RW_X, 0, RW_X)], superring(.0012, .0085, 8, 5), up=(0, 1, -.35)); out['carbon'].append(g)
    out['paint'] += both(end_plate())
    for i in range(4):  # louvre lips
        z0, y0 = 1.662 + i * .004, .858 - i * .026; q = [[RW_X + .0105, y0 + .001 + .010 * t, z0 + .110 * t] for t in np.linspace(0, 1, 5)]; out['carbon'] += both(sweep(q, superring(.0045, .0014, 8, 4), up=(.35, 1, 0)))
    # two lower wings, the first one sits on the crash structure; small pillars tie them together
    lw = lambda x: .018 * np.exp(-(np.asarray(x) / .11) ** 2)
    out['paint'].append(tag(wing(xs, k(1.745), lambda x: .404 + float(lw(x)), k(.170), k(rad(11)), .10, .12, n=17), 'rwbeam')); out['paint'].append(tag(wing(xs, k(1.850), lambda x: .468 + float(lw(x)), k(.170), k(rad(17)), .10, .12, n=17), 'rwbeam'))
    for x in (.115,): out['carbon'] += both(plate(outline([(1.79, .418, .01), (1.84, .505, .03), (1.955, .520, .01), (1.985, .505, .01), (1.93, .440, .03)], step=.014), .0045, sidep(lambda z, y: x), step=.03))
    return out

# ------------------------------------------------------------------ floor, plank, diffuser
def floor():
    out = dict(carbon=[], trim=[], paint=[]); sym = lambda h: h + [(-p[0], *p[1:]) for p in h[::-1]]
    o = outline(sym([(.10, -.60, .02), (.255, -.505, .03), (.56, -.505, .04), (.665, -.455, .06), (.695, -.33, .06), (.695, .98, .08), (.640, 1.110, .06), (.520, 1.165, .05), (.503, 1.26, .05), (.503, 1.558, .01)]), step=.045)
    out['carbon'].append(plate(o, .008, topp(lambda x, z: y_step(z) + .010 * np.clip((np.abs(x) - .650) / .045, 0, 1) ** 2 * np.clip((z + .4) / .3, 0, 1)), step=.045))
    # reference plane block and bib
    o = outline(sym([(.115, -1.030, .05), (.205, -.965, .06), (.250, -.80, .10), (.250, 1.30, .02)]), step=.05); out['carbon'].append(plate(o, .040, topp(lambda x, z: y_ref(z) + .0215), step=.07))
    o = outline(sym([(.085, -1.005, .05), (.150, -.93, .06), (.150, 1.46, .03)]), step=.06); p = plate(o, .010, topp(lambda x, z: y_ref(z) - .005), step=.08, edge=2); p.set('uv', sw('wood')); out['trim'].append(p)
    for z in (-.86, -.55, .1, .75, 1.32):
        for x in ((-.09, .09) if z != -.86 else (-.05, .05)): d = lathe([(0, .0012), (.024, .0012), (.026, 0)], 16, 'y').xf(T4((x, y_ref(z) - .0100, z), rx=math.pi)); d.set('uv', sw('steel')); out['trim'].append(d)
    # diffuser: central tunnel and side channels
    cy = lambda z: y_ref(1.24) + .012 + .205 * np.clip((z - 1.24) / .70, 0, 1.05) ** 1.45; sy = lambda z: y_step(1.54) + .170 * np.clip((z - 1.535) / .36, 0, 1.05) ** 1.25
    o = outline([(-.150, 1.24, 0), (.150, 1.24, 0), (.150, 1.935, .015), (-.150, 1.935, .015)], step=.035); out['carbon'].append(plate(o, .005, topp(lambda x, z: cy(z) + .012 * (1 - (x / .15) ** 2) * np.clip((z - 1.3) / .5, 0, 1)), step=.04))
    o = outline([(.146, 1.535, 0), (.500, 1.535, 0), (.500, 1.880, .02), (.40, 1.898, .10), (.146, 1.905, .015)], step=.035); out['carbon'] += both(plate(o, .005, topp(lambda x, z: sy(z) + .010 * np.sin(np.clip((x - .15) / .35, 0, 1) * math.pi) * np.clip((z - 1.55) / .3, 0, 1)), step=.04))
    def strake(x, z0, z1, roof, bot, rake=.012, r=.020):
        z = np.linspace(z0, z1, 12); q = [(a, float(roof(a)) + .002, 1e-9) for a in z] + [(z1 - rake, float(bot(z1 - rake)), r), (z0, float(bot(z0)), 1e-9)]; return plate(outline(q, step=.03), .0040, sidep(lambda z, y: x + .0), step=.045)
    out['carbon'] += both(strake(.150, 1.27, 1.925, cy, lambda z: y_ref(z) + .010, .012, .022))
    for x, e, b in ((.318, 1.896, .004), (.498, 1.872, -.006)): out['carbon'] += both(strake(x, 1.55, e, sy, lambda z: y_step(z) - .014 + b))
    # trailing edge lip
    out['carbon'] += both(sweep([[x, float(sy(1.885 if x > .4 else 1.9)) + .012 + .010 * math.sin(min(max((x - .15) / .35, 0), 1) * math.pi), 1.903 - max(0, x - .40) * .21] for x in np.linspace(.155, .497, 9)], superring(.0014, .012, 8, 4), up=(0, 1, .4)))
    return out

# ------------------------------------------------------------------ barge boards, turning vanes, flip-ups, chimney winglets
def path_plate(path, prof, t=.005, lean=None, step=.028):
    """Vertical panel following a plan path. path: (x, z) points; prof: outline in (s 0..1, y)."""
    P = np.array(path, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; L = s[-1]; c = CubicSpline(s / L, P); lean = lean or (lambda s, y: 0 * s); o = outline([(a * L, *b) for a, *b in prof], step=.018)
    def surf(Q):
        u = Q[:, 0] / L; p = c(np.clip(u, -.05, 1.05)); d = c(np.clip(u, -.05, 1.05), 1); d /= np.linalg.norm(d, axis=1)[:, None]; k = lean(u, Q[:, 1]); return np.stack([p[:, 0] + d[:, 1] * k, Q[:, 1], p[:, 1] - d[:, 0] * k], 1)
    return plate(o, t, surf, step=step)

def boards():
    import body as BD
    out = dict(carbon=[], paint=[], trim=[])
    # main barge board: tall behind the front wheel, falling to the corner of the floor
    pa = [(.248, -1.190), (.282, -1.05), (.350, -.88), (.452, -.700), (.575, -.540), (.682, -.405)]
    b = path_plate(pa, [(.00, .180, .02), (.025, .385, .06), (.090, .462, .08), (.220, .492, .14), (.420, .470, .20), (.620, .345, .24), (.790, .205, .18), (.985, .120, .03), (1.0, .082, .01), (.70, .074, .05), (.30, .086, .10), (.09, .125, .06)], .0048, lambda s, y: .040 * np.clip((y - .27) / .22, -1, 1) * (1 - s) + .020 * np.clip((.14 - y) / .07, 0, 1) ** 2); out['paint'] += both(tag(b, 'board'))
    b = path_plate([(.300, -1.125), (.352, -.99), (.440, -.84), (.545, -.73)], [(.0, .105, .02), (.05, .235, .05), (.30, .262, .10), (.60, .200, .12), (.97, .158, .02), (1., .092, .02), (.5, .080, .08)], .0040, lambda s, y: .02 * np.clip((y - .1) / .1, 0, 1)); out['carbon'] += both(b)
    # shoulder plate at the foot of the board, running into the floor
    o = outline([(.285, -1.06, .02), (.36, -1.01, .05), (.52, -.78, .1), (.694, -.56, .05), (.697, -.32, .02), (.60, -.36, .03), (.45, -.62, .1), (.33, -.88, .1)], step=.02); out['carbon'] += both(plate(o, .0040, topp(lambda x, z: .078 + .016 * np.clip((x - .58) / .11, 0, 1) ** 2), step=.03))
    # vane behind the front wheel, hanging from the keel
    b = path_plate([(.222, -1.47), (.272, -1.37), (.342, -1.28), (.402, -1.23)], [(.0, .118, .02), (.03, .222, .04), (.35, .226, .06), (.97, .196, .03), (1., .104, .02), (.5, .092, .08)], .0042); out['carbon'] += both(b)
    # stays
    for a, c in (([.120, .330, -1.070], [.300, .400, -1.040]), ([.120, .275, -.98], [.312, .160, -.965]), ([.170, .345, -.80], [.402, .300, -.780])): out['carbon'] += both(sweep([a, c], superring(.011, .0032, 10, 2.2), up=(0, 1, 0)))
    # the rear of the side pod sweeps up ahead of the tyre
    yf = lambda x, z: .285 + .245 * np.clip((z - .62) / .55, 0, 1.05) ** 2.0 + .016 * np.clip((x - .55) / .14, 0, 1) ** 2
    o = outline([(.40, .62, .02), (.555, .60, .05), (.688, .72, .10), (.688, 1.158, .012), (.30, 1.158, .012), (.30, .90, .05)], step=.022); out['paint'] += both(tag(plate(o, .0060, topp(yf), step=.028), 'flip'))
    o = outline([(.800, .118, .02), (.870, .215, .10), (.960, .400, .12), (1.030, .585, .05), (1.085, .690, .03), (1.178, .700, .014), (1.186, .560, .06), (1.160, .380, .10), (1.112, .230, .10), (1.060, .118, .03)], step=.02); out['paint'] += both(tag(plate(o, .0052, sidep(lambda z, y: .6900 + .004 * np.clip((z - 1.05) / .1, 0, 1) + .012 * np.clip((y - .5) / .2, 0, 1) ** 2), step=.03), 'flipplate'))
    out['carbon'] += both(sweep([[x, float(yf(x, 1.158)) + .007, 1.1595] for x in np.linspace(.305, .686, 9)], superring(.0010, .0070, 8, 5), up=(0, 1, -.5)))
    # winglet ahead of the rear tyre between two fins; the inner fin stands on the deck
    w = wing(np.linspace(.449, .694, 9), k_(1.028), lambda x: .632 + .008 * (x - .45), k_(.128), k_(rad(16)), .085, .10, n=11); out['paint'] += both(tag(w, 'winglet'))
    o = outline([(.905, .335, .02), (.965, .455, .10), (1.010, .590, .06), (1.050, .690, .03), (1.172, .702, .012), (1.176, .600, .06), (1.140, .450, .10), (1.090, .335, .02)], step=.016); out['paint'] += both(tag(plate(o, .0046, sidep(lambda z, y: .446 - .030 * np.clip((.52 - y) / .18, 0, 1) ** 1.5), step=.026), 'wingletplate'))
    # small wing on a stalk on the shoulder of the side pod
    x0, z0 = .470, .560; dk = _deck(x0, z0); w = wing(np.linspace(.352, .600, 9), lambda x: z0 - .045 + .10 * (x - .47), lambda x: dk + .112 - .06 * (x - .47), lambda x: .092, k_(rad(9)), .10, .07, n=11); out['paint'] += both(tag(w, 'winglet'))
    out['paint'] += both(tag(plate(outline([(z0 - .040, dk + .066, .010), (z0 - .036, dk + .122, .015), (z0 + .064, dk + .134, .010), (z0 + .070, dk + .080, .012), (z0 + .02, dk + .056, .02)], step=.012), .0040, sidep(lambda z, y: .602), step=.02), 'wingletplate'))
    st = blade_([x0 - .012, dk - .025, z0 - .004], [x0, dk + .114, z0 + .004], .052, .011); out['carbon'] += both(st)
    return out
def k_(v): return lambda x: v
def _deck(x, z):
    """Height of the bodywork's upper surface at (x, z)."""
    import body as BD
    y = np.linspace(.30, .75, 200); d = BD.OUT.pts(np.stack([np.full(200, x), y, np.full(200, z)], 1), BD.TAB); return float(y[np.nonzero(d < 0)[0][-1]])

# ------------------------------------------------------------------ rolled lips around thin openings, frames of the cooling gills
def hoop(P, sec, up):
    """Closed bead: a section swept around a loop of points; up: direction of the section's y axis per point."""
    P = np.asarray(P, float); u = lambda a: a / np.linalg.norm(a, axis=1)[:, None]; t = u(np.roll(P, -1, 0) - np.roll(P, 1, 0)); x = u(np.cross(np.broadcast_to(up, P.shape), t)); y = np.cross(t, x); m = grid(P[:, None] + x[:, None] * sec[None, :, :1] + y[:, None] * sec[None, :, 1:], cu=True, cv=True)
    c = m.v[m.f].mean(1); n = np.cross(m.v[m.f[:, 1]] - m.v[m.f[:, 0]], m.v[m.f[:, 2]] - m.v[m.f[:, 0]]); return m if ((c - P[np.linalg.norm(c[:, None] - P[None], axis=2).argmin(1)]) * n).sum() > 0 else m.flip()
def edges():
    import body as BD
    X = frame(BD.EXP, z=BD.EXD, y=(0, 1, 0)); g = np.linspace(0, 2 * math.pi, 36, endpoint=False); e = np.stack([.04925 * np.cos(g), .04925 * np.sin(g), np.full(36, .0712)], 1) @ X[:3, :3].T + X[:3, 3]
    out = dict(paint=both(tag(hoop(e, ring(.0042, 8), BD.EXD), 'bead')), carbon=[], trim=[])
    for k in range(5):   # same slots as in body(): stadium outline dropped onto the deck
        L, r = .062 - .006 * k, .0080; q = np.r_[[[L * (1 - i / 3.5), r] for i in range(8)], [[-L - r * math.sin(t), r * math.cos(t)] for t in np.linspace(0, math.pi, 7)[1:-1]], [[-L * (1 - i / 3.5), -r] for i in range(8)], [[L + r * math.sin(t), -r * math.cos(t)] for t in np.linspace(0, math.pi, 7)[1:-1]]]
        cx, zz = .480 - .030 * k, .515 + .060 * k; lo, hi = np.full(len(q), .34), np.full(len(q), .62); at = lambda y: np.stack([cx + q[:, 0], y, zz + .22 * q[:, 0] - .55 * (y - .45) + q[:, 1]], 1)
        for _ in range(40): y = (lo + hi) / 2; ins = BD.OUT.pts(at(y), BD.TAB) < 0; lo, hi = np.where(ins, y, lo), np.where(ins, hi, y)
        P = at((lo + hi) / 2); n = geo_grad(BD.OUT, BD.TAB, P); w = hoop(P + n * .0004, superring(.0030, .0013, 6, 3), n); w.set('uv', sw('black')); out['trim'] += both(w)
    return out

# ------------------------------------------------------------------ small pods
def pods():
    out = dict(paint=[], carbon=[], trim=[])
    f = foil(15, .44, 0., .4, .02); cy, cz = 1.078, .315      # camera bar: a round bar with a thicker middle, on a slim stalk
    bar = lathe([(0, -.131), (.018, -.1305), (.0205, -.128), (.0212, -.124), (.0212, -.052), (.0212, -.052), (.0236, -.0505), (.0242, -.048), (.0242, .048), (.0236, .0505), (.0212, .052), (.0212, .052), (.0212, .124), (.0205, .128), (.018, .1305), (0, .131)], 26, 'x').xf(T4((0, cy, cz))); bar.set('uv', sw('tcam')); out['trim'].append(bar)
    s = blade_([0, .955, cz + .010], [0, cy - .008, cz + .002], .088, .034); s.set('uv', sw('tcam')); out['trim'].append(s)
    for x in (-.090, .090):
        for k, r in (('hole', [(0, .0010), (.006, .0004), (.0098, -.0012)]), ('black', [(.0098, -.0012), (.0106, .0030), (.0106, .0030), (.0124, .0030), (.0132, .0018), (.0132, .0018), (.0132, -.012)])):
            l = lathe(r, 20, 'z').xf(T4((x, cy, cz - .0200), ry=math.pi)); l.set('uv', sw(k)); out['trim'].append(l)
    # pitot tube and antennas, just in front of the cockpit lip and too low to be seen from inside
    p = sweep(smooth_path([[.052, .590, -.842], [.052, .626, -.842], [.052, .637, -.850], [.052, .641, -.870], [.052, .641, -.930]], 14), ring(.0032, 10), up=(1, 0, 0), scale=np.r_[np.linspace(1.6, 1, 5), np.ones(6), .9, .8, .6]); p.set('uv', sw('steel')); out['trim'].append(p)
    for z, h, y in ((-.858, .040, .603), (-.806, .034, .612)):
        a = plate(outline([(z - .018, y - .01), (z + .004, y + h), (z + .014, y + h), (z + .018, y - .01)], r=.005, step=.01), .0035, sidep(lambda z, y: 0 * z), step=.02, edge=2); a.set('uv', sw('black')); out['trim'].append(a)
    return out

def blade_(a, b, c, t):
    from wheels import blade
    m = blade(a, b, c, t, n=3, taper=(1, 1)); m.at.pop('w'); return m

# ------------------------------------------------------------------ gearbox, crash structure, rain light
@njit
def _gear(x, y, z, T):
    X = sabs(x, .01); u = clamp((z - 1.05) / .70, 0., 1.); hw = .125 - .055 * u; yt = .435 - .035 * u; yb = .125 + .10 * u * u; d = smax(X - hw, smax(y - yt, yb - y, .02), .05); d = smax(d, smax(1.05 - z, z - 1.745, .02), .025)
    # crash structure
    v = clamp((z - 1.70) / .33, 0., 1.); cx = .062 - .016 * v; cy = .352 + .010 * v; ch = .062 - .020 * v; c = smax(X - cx, abs(y - cy) - ch, .034); c = smax(c, smax(1.66 - z, z - 2.035, .02), .022); d = smin(d, c, .035)
    # suspension bosses, ribs, top hatch
    for k in range(3):
        zz = 1.22 + .20 * k; r = smax(abs(z - zz) - .006, smax(X - hw - .010, smax(y - yt - .010, yb - .01 - y, .02), .05), .006); d = smin(d, r, .012)
    b = math.sqrt((y - .30) ** 2 + (z - 1.515) ** 2) - .062; b = smax(b, X - .108, .012); d = smin(d, b, .02)
    h = rbox(x, y - .435, z - 1.32, .050, .035, .090, .015); d = smin(d, h, .02)
    p = math.sqrt((x - .055) ** 2 + (y - .455) ** 2) - .012; p = smax(p, abs(z - 1.45) - .11, .004); return smin(d, p, .008)
GEAR = vec(_gear)

def gearbox():
    out = dict(carbon=[], trim=[]); m = sdf_mesh(GEAR, np.zeros(1), (-.16, .08, 1.03), (.16, .52, 2.06), .0036, err=4e-4, maxlen=.10)
    cr = m.v[m.f].mean(1)[:, 2] > 1.70; a = m.pick(~cr); a.set('uv', sw('darkmetal')); b = m.pick(cr); b.at['uv'] = np.stack([b.v[:, 0] + b.v[:, 1], b.v[:, 2]], 1); out['trim'].append(a); out['carbon'].append(b)
    f = box(.098, .074, .022, .006, 3).xf(T4((0, .362, 2.036))); f.set('uv', sw('black')); out['trim'].append(f); l = box(.084, .060, .010, .004, 3).xf(T4((0, .362, 2.0465))); l.at['uv'] = region('gear', np.stack([(l.v[:, 0] + .042) / .084, (l.v[:, 1] - .332) / .060], 1)); l.set('glow', 5); out['trim'].append(l)
    # radiator cores deep inside the side pods
    P, f = fill(outline([(.285, .230, .001), (.470, .232, .03), (.545, .34, .06), (.600, .47, .06), (.575, .545, .05), (.285, .545, .001)], step=.04), .08); m = Mesh(np.c_[P, -.100 - .10 * (P[:, 1] - .35)], f, np.tile([0, 0, -1.], (len(P), 1))); e = np.cross(m.v[m.f[0, 1]] - m.v[m.f[0, 0]], m.v[m.f[0, 2]] - m.v[m.f[0, 0]]); m.f = m.f if e[2] < 0 else m.f[:, ::-1]; m.at['uv'] = region('rad', np.stack([(P[:, 0] - .28) / .33, (P[:, 1] - .22) / .33], 1)); out['trim'] += both(m)
    # starter hole and jack hook
    s = lathe([(.023, -.004), (.021, .002), (.012, .002)], 20, 'z').xf(T4((0, .205, 1.748))); s.set('uv', sw('alu')); out['trim'].append(s); s = lathe([(0, .001), (.0125, .001)], 16, 'z').xf(T4((0, .205, 1.748))); s.set('uv', sw('hole')); out['trim'].append(s)
    return out

def exhausts():
    """Titanium tail pipes inside the fairings, plus the hydraulics around the gearbox."""
    import body as BD
    F = frame(BD.EXP, z=BD.EXD, y=(0, 1, 0)); t = [(.0412, -.10), (.0412, .02), (.0410, .110), (.0418, .114), (.0418, .1165), (.0405, .1180), (.0388, .1165)]
    p = lathe(t, 32, 'z'); p.at['uv'] = region('heat', np.stack([np.clip((p.v[:, 2] + .06) / .18, 0, 1), np.full(len(p.v), .5)], 1)); i = lathe([(.0388, .1165), (.0380, .05), (.0380, -.12)], 32, 'z'); i.set('uv', sw('soot')); e = lathe([(.0381, -.115), (0, -.115)], 20, 'z'); e.set('uv', sw('hole'))
    out = both(join([p, i, e]).xf(F))
    def hose(P, r, mat, n=14, k=8): h = sweep(smooth_path(P, n), ring(r, k), up=(0, 0, 1) if abs(P[0][0] - P[-1][0]) > .1 else (1, 0, 0)); h.set('uv', sw(mat)); return h
    # accumulator, lines to the actuators, dry-break couplings
    a = lathe([(.0, -.058), (.010, -.057), (.0185, -.050), (.0195, -.040), (.0195, .035), (.0180, .045), (.0110, .050), (.0110, .062), (0, .062)], 20, 'z').xf(T4((.034, .452, 1.600), rx=.05)); a.set('uv', sw('gold')); out.append(a)
    b = lathe([(.0, -.050), (.0125, -.048), (.0150, -.040), (.0150, .030), (.0085, .038), (.0085, .055), (0, .055)], 16, 'z').xf(T4((-.036, .450, 1.590), rx=.05)); b.set('uv', sw('alu')); out.append(b)
    for q in ([[.034, .450, 1.660], [.034, .446, 1.700], [.058, .400, 1.720], [.074, .330, 1.690]], [[-.036, .449, 1.645], [-.038, .440, 1.690], [-.060, .392, 1.712], [-.076, .320, 1.680]], [[.010, .428, 1.560], [.004, .440, 1.640], [-.006, .425, 1.715], [-.012, .410, 1.760]]): out.append(hose(q, .0044, 'braid'))
    for x, y, z in ((.076, .330, 1.690), (-.078, .320, 1.680)): c = lathe([(.0085, -.004), (.0085, .006), (.0060, .009), (0, .009)], 10, 'x').xf(T4((x, y, z), ry=0 if x > 0 else math.pi)); c.set('uv', sw('redmetal' if x > 0 else 'bluemetal')); out.append(c)
    # rocker covers and bolts on the gearbox flanks
    for z in (1.40, 1.62):
        for y in (.24, .30, .36): c = lathe([(.0060, -.004), (.0060, .0035), (.0042, .0050), (0, .0050)], 6, 'x').xf(T4((.125 - .055 * (z - 1.05) / .70 + .010 * (z == 1.62), y, z))); c.set('uv', sw('steel')); out += both(c)
    # jack hook under the crash structure
    h = sweep(smooth_path([[-.022, .318, 1.985], [-.020, .296, 2.000], [0, .288, 2.004], [.020, .296, 2.000], [.022, .318, 1.985]], 12), ring(.0045, 8), up=(0, 0, 1)); h.set('uv', sw('steel')); out.append(h)
    return dict(paint=[], carbon=[], trim=out)

def scoop(rear):
    """Brake cooling duct in the wheel frame (upright bone): opens to the front beside the tyre, then turns outward into the drum."""
    from wheels import WF, WR
    s = -.012 if rear else .012; X = -(WR if rear else WF)[1] - .034; N = 11; C = smooth_path([[X, -.012, -.176], [X, -.012, -.128], [X + .022, -.010, -.098], [X + .080, -.006, -.078], [s - .056, 0, -.070]], N); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    def ring_(k, q, back=0.): a = np.cross([0, 1., 0], T[k]); a /= np.linalg.norm(a); b = np.cross(T[k], a); u = k / (N - 1); r = superring((.0235 + .006 * u) * q, (.044 + .008 * u) * q, 18, 3.4); return C[k] + a * r[:, :1] + b * r[:, 1:]
    out = lambda m, sg: m if sg * sum((np.cross(m.v[m.f[:, 1]] - m.v[m.f[:, 0]], m.v[m.f[:, 2]] - m.v[m.f[:, 0]]) * (m.v[m.f].mean(1) - C[np.linalg.norm(m.v[m.f].mean(1)[:, None] - C[None], axis=2).argmin(1)])).sum(1)) > 0 else m.flip()
    o = out(loft(np.array([ring_(k, 1.) for k in range(N)]), caps=(False, False)), 1); i = out(loft(np.array([ring_(k, .87) for k in range(6)]), caps=(False, False)), -1); lip = grid(np.stack([ring_(0, 1.), ring_(0, .935) - T[0] * .0018, ring_(0, .87)]), cv=True); front = lambda m: m if np.cross(m.v[m.f[:, 1]] - m.v[m.f[:, 0]], m.v[m.f[:, 2]] - m.v[m.f[:, 0]]).sum(0) @ T[0] < 0 else m.flip()
    q = ring_(5, .87); e = Mesh(np.r_[q, q.mean(0)[None]], np.stack([np.arange(18), (np.arange(18) + 1) % 18, np.full(18, 18)], 1), np.tile(-T[5], (19, 1))); e.f = e.f if np.cross(e.v[e.f[:, 1]] - e.v[e.f[:, 0]], e.v[e.f[:, 2]] - e.v[e.f[:, 0]]).sum(0) @ T[5] < 0 else e.f[:, ::-1]
    r = join([o, i, front(lip), e]); r.at['uv'] = r.v[:, 1:]; return r
