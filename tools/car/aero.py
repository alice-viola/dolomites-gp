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
FW_X = .676
def front_wing():
    A = lambda f: (lambda x: f(abs(x)))
    zl = A(tab((0, -2.492), (.1, -2.492), (.25, -2.482), (.45, -2.458), (.68, -2.425))); yl = A(tab((0, .080), (.09, .081), (.2, .104), (.30, .128), (.45, .134), (.68, .131))); ch = A(tab((0, .315), (.12, .305), (.3, .262), (.45, .238), (.68, .222))); an = A(tab((0, rad(3)), (.2, rad(5)), (.4, rad(8)), (.68, rad(8))))
    out = dict(paint=[], carbon=[], trim=[]); xs = np.r_[-span(0, FW_X, 27)[::-1], span(0, FW_X, 27)[1:]]
    main = wing(xs, zl, yl, ch, an, .085, .070, n=20); out['paint'].append(tag(main, 'fwmain'))
    z1 = tab((.112, -2.225), (.2, -2.243), (.38, -2.252), (.68, -2.238)); y1 = tab((.112, .105), (.2, .140), (.36, .181), (.68, .184)); c1 = tab((.112, .080), (.2, .112), (.38, .138), (.68, .138)); a1 = tab((.112, rad(12)), (.2, rad(20)), (.4, rad(27)), (.68, rad(27)))
    z2 = lambda x: z1(x) + c1(x) * np.cos(a1(x)) - .009; y2 = lambda x: y1(x) + c1(x) * np.sin(a1(x)) + .0085; c2 = tab((.150, .062), (.25, .092), (.42, .116), (.68, .116)); a2 = tab((.150, rad(20)), (.25, rad(33)), (.42, rad(42)), (.68, rad(42)))
    f1 = wing(span(.112, FW_X, 20, 1.5), z1, y1, c1, a1, .095, .095, n=15); f2 = wing(span(.150, FW_X, 20, 1.5), z2, y2, c2, a2, .095, .095, n=15); out['paint'] += both(tag(f1, 'fwflap')); out['carbon'] += both(f2)
    # gurney strip on the last flap
    g = []
    for x in np.linspace(.19, FW_X - .004, 26):
        a = float(a2(x)); c = float(c2(x)); g.append([x, float(y2(x)) + c * math.sin(a) + .004, float(z2(x)) + c * math.cos(a) + .0005])
    out['carbon'] += both(sweep(g, superring(.0011, .0055, 8, 5), up=(0, .8, -.6)))
    # end plate with foot plate and outer vane
    xf = lambda z, y: FW_X + .017 * np.clip((z + 2.24) / .26, 0, 1) ** 2 * (3 - 2 * np.clip((z + 2.24) / .26, 0, 1)) - .010 * np.clip((.13 - y) / .08, 0, 1) ** 2
    o = outline([(-2.500, .050, .010), (-2.498, .128, .03), (-2.42, .205, .10), (-2.26, .292, .16), (-2.09, .352, .05), (-1.992, .352, .022), (-1.965, .285, .05), (-1.984, .19, .06), (-1.962, .100, .04), (-1.968, .050, .010)], step=.016); out['paint'] += both(tag(plate(o, .0085, sidep(xf), step=.024), 'fwplate'))
    o = outline([(.585, -2.465, .02), (.655, -2.492, .02), (.699, -2.40, .05), (.699, -2.02, .03), (.675, -1.968, .02), (.640, -1.968, .02), (.600, -2.08, .06)], step=.016); out['carbon'] += both(plate(o, .0045, topp(lambda x, z: .0645 + .003 * np.clip((x - .672) / .027, 0, 1.2) ** 2 + .012 * np.clip((.62 - x) / .035, 0, 1.2) ** 2 * np.clip((z + 2.3) / .2, 0, 1)), step=.022))
    o = outline([(-2.33, .150, .02), (-2.20, .200, .05), (-2.03, .262, .02), (-2.02, .240, .01), (-2.18, .170, .05), (-2.32, .138, .01)], step=.014); out['carbon'] += both(plate(o, .0035, lambda P: np.stack([.684 + .010 * np.clip((P[:, 0] + 2.33) / .3, 0, 1) + (P[:, 1] - .15) * .06, P[:, 1], P[:, 0]], 1), step=.02))
    # flap hangers, adjusters
    for x in (.30, .505):
        o = outline([(-2.262, .150), (-2.262, .195), (-2.168, .262), (-2.120, .285), (-2.095, .275), (-2.13, .225), (-2.20, .165)], r=.012, step=.012); out['carbon'] += both(plate(o, .003, sidep(lambda z, y: x), step=.02))
    for x in (.655,): b = box(.016, .012, .030, .003).xf(T4((x, .305, -2.075), rx=-.6)); b.set('uv', sw('alu')); out['trim'] += both(b)
    return out

# ------------------------------------------------------------------ rear wing
RW_X = .4925
def end_plate(louvres=True):
    o = outline([(1.612, .70, .06), (1.628, .885, .022), (2.100, .885, .016), (2.100, .455, .05), (2.062, .285, .05), (1.905, .262, .05), (1.790, .330, .08), (1.715, .455, .10), (1.640, .570, .10)], step=.022)
    hol = [outline([(1.668 + i * .004, .853 - i * .026, .004), (1.668 + i * .004 + .110, .853 - i * .026 + .010, .004), (1.668 + i * .004 + .110, .853 - i * .026 + .001, .004), (1.668 + i * .004, .853 - i * .026 - .009, .004)], step=.014) for i in range(4 if louvres else 0)]
    return tag(plate(o, .009, sidep(lambda z, y: RW_X + .0045 - .016 * np.clip((.46 - y) / .2, 0, 1) ** 2), step=.030, holes=hol, edge=4), 'rwplate')
def rear_wing():
    out = dict(paint=[], carbon=[], trim=[]); xs = np.linspace(-RW_X, RW_X, 25); k = lambda v: (lambda x: v)
    out['paint'].append(tag(wing(xs, k(1.655), lambda x: .742 - .010 * (1 - (x / .49) ** 2), k(.262), k(rad(8)), .095, .115, n=21), 'rwmain'))
    out['paint'].append(tag(wing(xs, k(1.888), k(.788), k(.198), k(rad(30)), .085, .105, n=19), 'rwflap'))
    a = rad(30); y, z = .788 + .198 * math.sin(a), 1.888 + .198 * math.cos(a); g = sweep([[x, y + .005, z + .002] for x in (-RW_X, 0, RW_X)], superring(.0012, .0085, 8, 5), up=(0, 1, -.35)); out['carbon'].append(g)
    out['paint'] += both(end_plate())
    for i in range(4):  # louvre lips
        z0, y0 = 1.668 + i * .004, .853 - i * .026; q = [[RW_X + .0105, y0 + .001 + .010 * t, z0 + .110 * t] for t in np.linspace(0, 1, 5)]; out['carbon'] += both(sweep(q, superring(.0045, .0014, 8, 4), up=(.35, 1, 0)))
    # lower beam wing and saddle on the crash structure
    out['carbon'].append(wing(xs, k(1.752), lambda x: .402 + .018 * math.exp(-(x / .11) ** 2), k(.232), k(rad(13)), .10, .12, n=17))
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
    out = dict(carbon=[], paint=[], trim=[])
    pa = [(.262, -1.205), (.292, -1.05), (.352, -.86), (.452, -.690), (.575, -.565), (.660, -.490)]
    b = path_plate(pa, [(.00, .165, .02), (.045, .335, .06), (.150, .408, .09), (.300, .392, .14), (.480, .300, .16), (.700, .226, .14), (.985, .205, .02), (1.0, .088, .02), (.70, .074, .05), (.30, .086, .10), (.09, .118, .06)], .0046, lambda s, y: .034 * np.clip((y - .25) / .2, -1, 1) * (1 - s) + .020 * np.clip((.14 - y) / .07, 0, 1) ** 2); out['paint'] += both(tag(b, 'board'))
    b = path_plate([(.300, -1.115), (.352, -.98), (.440, -.83), (.545, -.72)], [(.0, .105, .02), (.05, .235, .05), (.30, .262, .10), (.60, .200, .12), (.97, .158, .02), (1., .092, .02), (.5, .080, .08)], .0040, lambda s, y: .02 * np.clip((y - .1) / .1, 0, 1)); out['carbon'] += both(b)
    # foot plate of the main board, with a small outer strake
    o = outline([(.30, -1.02, .02), (.37, -.99, .05), (.52, -.76, .1), (.682, -.60, .05), (.690, -.50, .02), (.60, -.52, .03), (.47, -.68, .1), (.35, -.88, .1)], step=.02); out['carbon'] += both(plate(o, .0038, topp(lambda x, z: .078 + .016 * np.clip((x - .55) / .12, 0, 1) ** 2), step=.03))
    # vane behind the front wheel, hanging from the tub
    b = path_plate([(.215, -1.46), (.268, -1.36), (.340, -1.27), (.400, -1.22)], [(.0, .118, .02), (.03, .196, .04), (.35, .206, .06), (.97, .188, .03), (1., .104, .02), (.5, .092, .08)], .0042); out['carbon'] += both(b)
    # stays
    for a, c in (([.093, .328, -1.435], [.228, .185, -1.432]), ([.141, .300, -1.06], [.3026, .340, -1.06]), ([.155, .285, -.97], [.3056, .155, -.955]), ([.202, .325, -.76], [.403, .250, -.76])): out['carbon'] += both(sweep([a, c], superring(.011, .0032, 10, 2.2), up=(0, 1, 0)))
    # flip-up ahead of the rear wheel
    yf = lambda x, z: .272 + .235 * np.clip((z - .60) / .56, 0, 1.05) ** 2.1 + .016 * np.clip((x - .55) / .14, 0, 1) ** 2
    o = outline([(.40, .62, .02), (.560, .60, .05), (.688, .72, .10), (.688, 1.150, .012), (.30, 1.150, .012), (.30, .90, .05)], step=.022); out['paint'] += both(tag(plate(o, .0060, topp(yf), step=.028), 'flip'))
    o = outline([(.800, .118, .02), (.880, .205, .10), (.985, .372, .12), (1.075, .520, .035), (1.172, .528, .014), (1.176, .400, .06), (1.120, .245, .10), (1.060, .118, .03)], step=.02); out['paint'] += both(tag(plate(o, .0052, sidep(lambda z, y: .6900 + .004 * np.clip((z - 1.05) / .1, 0, 1)), step=.03), 'flipplate'))
    # gurney on the flip-up
    out['carbon'] += both(sweep([[x, float(yf(x, 1.150)) + .007, 1.1515] for x in np.linspace(.305, .686, 9)], superring(.0010, .0070, 8, 5), up=(0, 1, -.5)))
    # winglet on the chimney, its root ends inside the duct wall
    w = wing(np.linspace(.5145, .656, 7), lambda x: .344 + .06 * (x - .5145), lambda x: .600 + .02 * (x - .48), tab((.51, .102), (.66, .086)), lambda x: rad(12), .09, .06, n=11); out['paint'] += both(tag(w, 'winglet'))
    o = outline([(.342, .580, .010), (.354, .622, .02), (.444, .640, .010), (.450, .600, .012), (.40, .570, .02)], step=.012); out['paint'] += both(tag(plate(o, .0040, sidep(lambda z, y: .658), step=.02), 'wingletplate'))
    return out

# ------------------------------------------------------------------ rolled lips around thin openings, frames of the cooling gills
def hoop(P, sec, up):
    """Closed bead: a section swept around a loop of points; up: direction of the section's y axis per point."""
    P = np.asarray(P, float); u = lambda a: a / np.linalg.norm(a, axis=1)[:, None]; t = u(np.roll(P, -1, 0) - np.roll(P, 1, 0)); x = u(np.cross(np.broadcast_to(up, P.shape), t)); y = np.cross(t, x); m = grid(P[:, None] + x[:, None] * sec[None, :, :1] + y[:, None] * sec[None, :, 1:], cu=True, cv=True)
    c = m.v[m.f].mean(1); n = np.cross(m.v[m.f[:, 1]] - m.v[m.f[:, 0]], m.v[m.f[:, 2]] - m.v[m.f[:, 0]]); return m if ((c - P[np.linalg.norm(c[:, None] - P[None], axis=2).argmin(1)]) * n).sum() > 0 else m.flip()
def edges():
    import body as BD
    f = np.linspace(0, 2 * math.pi, 200, endpoint=False); y = np.full(200, .645); a, b = .040 - .00375, .098 - .00375
    for _ in range(20): z = .33 + .42 * (y - .46) + b * np.sin(f); y = .640 + .12 * (z - .35) - .0036
    c = smooth_path(np.stack([.505 - .16 * (y - .46) + a * np.cos(f), y, z], 1), 40, True); X = frame(BD.EXP, z=BD.EXD, y=(0, 1, 0)); g = np.linspace(0, 2 * math.pi, 36, endpoint=False); e = np.stack([.04925 * np.cos(g), .04925 * np.sin(g), np.full(36, .0712)], 1) @ X[:3, :3].T + X[:3, 3]
    out = dict(paint=both(tag(hoop(c, ring(.0042, 8), (0, 1., 0)), 'bead')) + both(tag(hoop(e, ring(.0042, 8), BD.EXD), 'bead')), carbon=[], trim=[])
    for k in range(5):   # same slots as in body(): stadium outline dropped onto the deck
        L, r = .062 - .006 * k, .0080; q = np.r_[[[L * (1 - i / 3.5), r] for i in range(8)], [[-L - r * math.sin(t), r * math.cos(t)] for t in np.linspace(0, math.pi, 7)[1:-1]], [[-L * (1 - i / 3.5), -r] for i in range(8)], [[L + r * math.sin(t), -r * math.cos(t)] for t in np.linspace(0, math.pi, 7)[1:-1]]]
        cx, zz = .480 - .030 * k, .515 + .060 * k; lo, hi = np.full(len(q), .34), np.full(len(q), .62); at = lambda y: np.stack([cx + q[:, 0], y, zz + .22 * q[:, 0] - .55 * (y - .45) + q[:, 1]], 1)
        for _ in range(40): y = (lo + hi) / 2; ins = BD.OUT.pts(at(y), BD.TAB) < 0; lo, hi = np.where(ins, y, lo), np.where(ins, hi, y)
        P = at((lo + hi) / 2); n = geo_grad(BD.OUT, BD.TAB, P); w = hoop(P + n * .0004, superring(.0030, .0013, 6, 3), n); w.set('uv', sw('black')); out['trim'] += both(w)
    return out

# ------------------------------------------------------------------ small pods
def pods():
    out = dict(paint=[], carbon=[], trim=[])
    S = []  # T-shaped camera housing on the airbox
    xs = np.r_[-.110, -.1075, -.100, -.084, -.058, -.025, 0, .025, .058, .084, .100, .1075, .110]; q = [.25, .62, .88, 1, 1, 1, 1, 1, 1, 1, .88, .62, .25]
    f = foil(15, .44, 0., .4, .02)
    for x, k in zip(xs, q): S.append(np.stack([np.full(len(f), x), .9615 + f[:, 1] * .080 * k, .232 + .046 + (f[:, 0] - .5) * .092 * (.55 + .45 * k)], 1))
    c = loft(S, capbulge=.4); c.set('uv', sw('yellow')); out['trim'].append(c)
    s = blade_([0, .925, .285], [0, .957, .285], .085, .022); s.set('uv', sw('black')); out['trim'].append(s)
    for x in (-.068, .068):
        for k, r in (('hole', [(0, .0010), (.006, .0004), (.0108, -.0012)]), ('black', [(.0108, -.0012), (.0116, .0030), (.0116, .0030), (.0138, .0030), (.0150, .0018), (.0150, .0018), (.0150, -.022)])):
            l = lathe(r, 24, 'z').xf(T4((x, .9615, .2305), ry=math.pi)); l.set('uv', sw(k)); out['trim'].append(l)
    # nose cameras
    S = []
    for x, k in ((.085, 1), (.12, 1), (.150, 1), (.163, .85), (.169, .5), (.1705, .15)): S.append(np.stack([np.full(len(f), x), .352 + f[:, 1] * .080 * k, -2.055 + (f[:, 0] - .5) * .105 * (.6 + .4 * k)], 1))
    c = loft(S, caps=(False, True), capbulge=.3); out['paint'] += both(tag(c, 'nosecam'))
    # pitot tube and antennas
    p = sweep(smooth_path([[0, .535, -1.420], [0, .590, -1.420], [0, .612, -1.430], [0, .618, -1.455], [0, .618, -1.520]], 14), ring(.0032, 10), up=(1, 0, 0), scale=np.r_[np.linspace(1.6, 1, 5), np.ones(6), .9, .8, .6]); p.set('uv', sw('steel')); out['trim'].append(p)
    for z, h, y in ((-1.215, .055, .575), (-1.155, .040, .584)):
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
    P, f = fill(outline([(.350, .200, .001), (.612, .205, .03), (.646, .30, .06), (.655, .47, .06), (.600, .520, .05), (.350, .515, .001)], step=.04), .08); m = Mesh(np.c_[P, -.100 - .10 * (P[:, 1] - .35)], f, np.tile([0, 0, -1.], (len(P), 1))); e = np.cross(m.v[m.f[0, 1]] - m.v[m.f[0, 0]], m.v[m.f[0, 2]] - m.v[m.f[0, 0]]); m.f = m.f if e[2] < 0 else m.f[:, ::-1]; m.at['uv'] = region('rad', np.stack([(P[:, 0] - .35) / .31, (P[:, 1] - .20) / .325], 1)); out['trim'] += both(m)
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
