"""Bodywork of the race bike "Paganella 600": layered, creased panels as implicit surfaces, trimmed by outlines drawn in the side view.
Bike frame: origin on the ground half way between the axles, -z forward, +x right, y up. Uses the kernel of tools/car."""
import os, sys, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../car'))
import numpy as np
from numba import njit, prange
from scipy.interpolate import PchipInterpolator
from geo import *
import livery as CL, trim
from trim import sw, region
trim.SW.setdefault('satin', ('#15161a', .44, .25)); trim.NAMES[:] = list(trim.SW)          # own swatch of the bike, travels with the pack

ZF, ZR, RF, RR = -.685, .685, .300, .315
ROWS = {}
def row(name, *pts, s=.012): ROWS[name] = curve(*pts, s=s)
# ---- nose and screen, tables over the height y: front line, half width of the front face, slope of the nose sides in plan, bubble: half width, length, share
row('nF', (.60, -.802), (.715, -.802), (.74, -.790), (.80, -.746), (.86, -.703), (.92, -.662), (.98, -.620), (1.02, -.585), (1.06, -.546), (1.11, -.497), (1.15, -.455), (1.2, -.40), s=.007)
row('nP', (.60, .014), (.715, .016), (.76, .040), (.80, .054), (.86, .066), (.92, .074), (.98, .080), (1.05, .070), (1.2, .06))
row('nK', (.60, 1.0), (.72, 1.05), (.80, 1.20), (.88, 1.25), (.95, 1.15), (1.05, 1.), (1.2, 1.))
row('nW', (.60, .15), (.94, .152), (.98, .149), (1.02, .143), (1.06, .132), (1.09, .114), (1.11, .092), (1.13, .06), (1.2, .05), s=.008)
row('nL', (.60, .13), (.94, .13), (1.0, .125), (1.06, .115), (1.11, .09), (1.2, .08))
row('nB', (.60, 0), (.958, 0), (1.0, 1), (1.2, 1))
# ---- upper layer over z: greatest half width, ridge, sharp upper edge, chin
row('aX', (-.86, .15), (-.75, .185), (-.65, .208), (-.55, .224), (-.42, .234), (-.28, .236), (-.15, .228), (-.02, .212), (.06, .200), (.2, .18), s=.03)
row('aR', (-.86, .738), (-.75, .744), (-.65, .750), (-.50, .757), (-.30, .742), (-.10, .694), (.04, .640), (.15, .59), s=.03)
row('aC', (-.90, 1.35), (-.66, 1.30), (-.58, 1.0), (-.545, .87), (-.52, .818), (-.50, .803), (-.30, .781), (-.10, .731), (.04, .652), (.15, .585), s=.007)
row('aD', (-.90, .728), (-.80, .7185), (-.70, .700), (-.60, .672), (-.50, .64), (-.30, .55), s=.008)
# ---- blade under it over z: half width at the ridge, ridge
row('bX', (-.80, .05), (-.72, .112), (-.62, .172), (-.50, .204), (-.35, .216), (-.20, .212), (-.05, .200), (.1, .19), s=.02)
row('bR', (-.80, .70), (-.70, .684), (-.55, .662), (-.40, .640), (-.25, .622), (-.05, .597), (.1, .58), s=.03)
# ---- lower fairing: half width over y, share of it over z, ridge over z
row('lW', (.10, .060), (.13, .084), (.15, .108), (.175, .1275), (.20, .1435), (.25, .168), (.30, .189), (.35, .205), (.40, .213), (.50, .222), (.60, .226), s=.009)
row('lZ', (-.42, .86), (-.36, .92), (-.30, .965), (-.20, 1.0), (-.05, .975), (.10, .90), (.20, .83), (.30, .755), (.40, .68), s=.03)
row('lR', (-.42, .392), (-.33, .380), (-.20, .355), (0, .312), (.20, .264), (.40, .218), s=.03)
row('lF', (.08, -.388), (.135, -.381), (.20, -.364), (.28, -.342), (.36, -.328), (.42, -.329), (.47, -.342), (.52, -.364), (.57, -.396), (.64, -.44), s=.014)
# ---- tank over z: top, half width at the shoulder edge, height of that edge, knee pocket; rear line over y
row('tT', (-.40, .862), (-.34, .893), (-.28, .918), (-.20, .945), (-.12, .966), (-.04, .982), (.02, .985), (.08, .977), (.14, .955), (.2, .92), s=.015)
row('tW', (-.40, .075), (-.34, .098), (-.28, .120), (-.20, .145), (-.10, .160), (0, .158), (.08, .142), (.14, .122), (.2, .10), s=.02)
row('tS', (-.40, .872), (-.34, .880), (-.25, .905), (-.15, .918), (-.05, .916), (.05, .900), (.14, .872), (.2, .85), s=.02)
row('tK', (-.40, 0), (-.24, .003), (-.12, .012), (0, .019), (.08, .016), (.16, .008), (.2, .005), s=.02)
row('tR', (.70, .185), (.80, .192), (.84, .195), (.88, .185), (.92, .158), (.95, .122), (.975, .07), (.99, .02), (1.05, -.1), s=.009)
# ---- black side cover below the tank, cover of the rear frame: half width at y .80 / .70
row('sX', (-.34, .085), (-.28, .108), (-.20, .132), (-.10, .146), (0, .144), (.08, .131), (.15, .118), (.22, .112), (.32, .108), s=.02)
row('sS', (-.34, .868), (-.20, .815), (-.08, .770), (.02, .738), (.10, .728), (.20, .742), (.32, .770), s=.02)
row('qX', (.0, .124), (.10, .116), (.20, .108), (.30, .103), (.42, .098), s=.02)
# ---- tail over z: top, side edge, half width there, underside; fin below it: half width, lower line
row('uT', (.16, .795), (.28, .802), (.40, .832), (.50, .856), (.54, .866), (.562, .892), (.585, .934), (.605, .958), (.63, .9665), (.70, .975), (.80, .987), (.93, 1.0005), (1.0, 1.005), s=.006)
row('uC', (.16, .745), (.28, .768), (.40, .796), (.50, .824), (.60, .856), (.70, .894), (.80, .939), (.93, .9965), (1.0, 1.02), s=.02)
row('uW', (.16, .105), (.28, .118), (.36, .140), (.45, .152), (.55, .150), (.65, .134), (.75, .108), (.85, .074), (.93, .044), (1.0, .03), s=.02)
row('uB', (.16, .715), (.28, .728), (.36, .738), (.42, .752), (.50, .778), (.58, .806), (.65, .832), (.75, .876), (.85, .930), (.93, .990), (1.0, 1.04), s=.012)
row('fX', (.28, .088), (.45, .090), (.60, .084), (.70, .070), s=.02)
row('fL', (.28, .722), (.34, .708), (.40, .700), (.50, .741), (.60, .784), (.66, .806), (.75, .84), s=.008)
# ---- seat pad over z: top, half width
row('pT', (.12, .815), (.16, .820), (.20, .828), (.24, .8355), (.32, .843), (.42, .857), (.50, .872), (.535, .886), (.56, .912), (.60, .95), s=.008)
row('pW', (.12, .055), (.165, .078), (.20, .098), (.24, .112), (.32, .130), (.42, .137), (.50, .130), (.55, .112), (.60, .10), s=.012)
R = {n: i for i, n in enumerate(ROWS)}; TAB = np.stack([ROWS[n] for n in ROWS])
nF, nP, nK, nW, nL, nB, aX, aR, aC, aD, bX, bR, lW, lZ, lR, lF, tT, tW, tS, tK, tR, sX, sS, qX, uT, uC, uW, uB, fX, fL, pT, pW = range(len(R))
tab = lambda n: (lambda q: np.interp(q, Z0 + DZ * np.arange(NZ), TAB[R[n]]))
@njit
def at(T, r, q): i, f = tix(q); return tv(T, r, i, f)

# ------------------------------------------------------------------ surfaces (right half; X = |x|)
@njit
def _A(x, y, z, T):
    """Nose, upper layer and screen: a creased front face, sides that run into two facets with a sharp upper edge."""
    i, f = tix(y); zn = tv(T, nF, i, f); p = tv(T, nP, i, f); k = tv(T, nK, i, f); W = tv(T, nW, i, f); L = tv(T, nL, i, f); b = tv(T, nB, i, f); j, g = tix(z); xm = tv(T, aX, j, g); rd = tv(T, aR, j, g); cr = tv(T, aC, j, g); X = sabs(x, .001); u = y - rd
    w = smin(xm - .36 * u, xm + .64 * u, .005); w = smin(w, xm - .36 * (cr - rd) - 2.2 * (y - cr), .009); w = smin(w, p + k * (z - zn), .055); d = smax((X - w) * .72, (zn - z) * .80, .006); d = smax(d, (tv(T, aD, j, g) - y) * .97, .006)
    if b > 0: e = max(zn + L - z, 0.) / L; q = X / max(W, .01); d = d * (1 - b) + b * ((e ** 2.4 + q ** 2.4) ** (1 / 2.4) - 1) * min(W, L) * .8 if e + q > .05 else -.8 * min(W, L)
    return d
@njit
def _B(x, y, z, T):
    j, g = tix(z); u = y - tv(T, bR, j, g); xb = tv(T, bX, j, g); return (sabs(x, .001) - smin(xb - .80 * u, xb + .42 * u, .006)) * .80
@njit
def _D(x, y, z, T, o=0.):
    """Lower fairing: leans out to a soft crease and in above it; the front edge is rolled inwards."""
    i, f = tix(y); j, g = tix(z); r = tv(T, lR, j, g); q = max(1. - (z - tv(T, lF, i, f)) / .060, 0.); w = smin(tv(T, lW, i, f), at(T, lW, r) - .16 * (y - r), .006) * tv(T, lZ, j, g) - .024 * q * q + o; return smax((sabs(x, .001) - w) * .86, (.135 - o * .5 - y) * .97, .009)
@njit
def _W(x, y, z, T): return _D(x, y, z, T, .0075)
@njit
def _T(x, y, z, T):
    j, g = tix(z); t = tv(T, tT, j, g); w = tv(T, tW, j, g); s = tv(T, tS, j, g); X = sabs(x, .0015); v = s - y
    d = smax((X - w + .20 * v + tv(T, tK, j, g) * sst(.004, .050, v)) * .96, (X - w - 1.25 * v) * .62, .0045); d = smax(d, (y - t + .10 * X + .9 * X * X) * .96, .030); d = smax(d, (z - at(T, tR, y)) * .82, .030); return smax(d, (-.338 - z + .35 * (y - .88)) * .94, .012)
@njit
def _S(x, y, z, T, o=0.):
    """Side cover: its lower part lies one step further in."""
    j, g = tix(z); u = y - tv(T, sS, j, g); return (abs(x) - tv(T, sX, j, g) - .18 * (y - .80) + .0055 * sst(.0035, -.0035, u) - o) * .85
@njit
def _S1(x, y, z, T): return _S(x, y, z, T, .0038)
@njit
def _T1(x, y, z, T): return _T(x, y, z, T) - .0022
@njit
def _Q(x, y, z, T): j, g = tix(z); return (abs(x) - tv(T, qX, j, g) - .22 * (y - .70)) * .96
@njit
def _U(x, y, z, T):
    j, g = tix(z); t = tv(T, uT, j, g); c = tv(T, uC, j, g); w = tv(T, uW, j, g); X = sabs(x, .001); v = y - c
    d = smax((X - w + .80 * v) * .78, (X - w - 1.15 * v) * .656, .005); d = smax(d, (y - t + .7 * X * X) * .80, .012); d = smax(d, (tv(T, uB, j, g) - y) * .90, .004); return smax(d, (z - .925 - 1.15 * (y - 1.)) * .656, .003)
@njit
def _F(x, y, z, T): j, g = tix(z); l = tv(T, fL, j, g); d = smax((sabs(x, .001) - tv(T, fX, j, g) + .30 * (y - l)) * .95, (l - y) * .91, .004); return smax(d, (z - .664 - .35 * (y - .806)) * .94, .003)
@njit
def _P(x, y, z, T):
    """Seat pad of closed foam."""
    j, g = tix(z); t = tv(T, pT, j, g); X = abs(x); d = smax((X - tv(T, pW, j, g)) * .9, (y - t + .7 * X * X) * .9, .010); d = smax(d, (t - .030 - y) * .9, .004); d = smax(d, .158 - z + .4 * X * X / .1, .010); return smax(d, (z - .556 + .5 * (y - .90) + .25 * X) * .85, .006)
@njit
def polar(y, z, rear_):
    b, a = (y - (RR if rear_ else RF)), (z - (ZR if rear_ else ZF)); r = math.degrees(math.atan2(b, -a)); return math.sqrt(a * a + b * b), r + 360 if r < -90 else r
@njit
def _G(x, y, z, T):
    """Front mudguard, closed volume: a tyre shaped skin with a spine."""
    r, a = polar(y, z, False); u, v = sabs(x, .001) / .0735, max(r - .250, 0.) / (.0725 + .0030 * math.exp(-abs(x) / .012)); return ((u ** 2.7 + v ** 2.7) ** (1 / 2.7) - 1) * .070 if u + v > .05 else -.06
@njit
def _H(x, y, z, T): r, a = polar(y, z, True); u, v = sabs(x, .001) / .1060, max(r - .245, 0.) / (.0880 + .022 * sst(48, 80, a)); return ((u ** 2.6 + v ** 2.6) ** (1 / 2.6) - 1) * .080 if u + v > .05 else -.06
COWL, BLADE, LOWER, ARROW, TANK, SIDE, SIDE1, TANK1, RFRAME, TAIL, FIN, PAD, GUARD, HUG = (vec(f) for f in (_A, _B, _D, _W, _T, _S, _S1, _T1, _Q, _U, _F, _P, _G, _H))

# ------------------------------------------------------------------ outlines in the side view, points (z, y[, corner radius])
@njit(parallel=True)
def _psd(Q, P):
    """Signed distance to a closed outline, positive inside."""
    out = np.empty(len(P))
    for i in prange(len(P)):
        a, b = P[i, 0], P[i, 1]; d = 1e9; c = False
        for j in range(len(Q)):
            x0, y0, x1, y1 = Q[j - 1, 0], Q[j - 1, 1], Q[j, 0], Q[j, 1]; ex, ey = x1 - x0, y1 - y0; t = clamp(((a - x0) * ex + (b - y0) * ey) / (ex * ex + ey * ey + 1e-18), 0., 1.); d = min(d, (a - x0 - t * ex) ** 2 + (b - y0 - t * ey) ** 2)
            if (y0 > b) != (y1 > b) and a < x0 + (b - y0) * ex / ey: c = not c
        out[i] = math.sqrt(d) if c else -math.sqrt(d)
    return out
def shape(*p, r=.005, axes=(2, 1)): O = outline(p, r, .006); return lambda P: _psd(O, np.ascontiguousarray(np.abs(P[:, list(axes)]) if axes[0] == 0 else P[:, list(axes)]))
O_COWL = shape((-.90, .66, 0), (-.600, .66, 0), (-.588, .700, .01), (-.500, .7165, .05), (-.350, .7165, .06), (-.200, .698, .1), (-.100, .670, .1), (-.020, .636, .04), (.052, .602, .003), (.044, .660, .012), (-.100, .7440, .1), (-.300, .7940, .1), (-.430, .8080, .05), (-.505, .8165, .03), (-.556, .8420, .03), (-.594, .8850, .02), (-.597, .9120, .02), (-.575, .955, .03), (-.440, 1.0405, .012), (-.436, 1.0600, .003), (-.620, .9790, .012), (-.90, .9300, 0))

O_BLADE = shape((-.722, .690, .004), (-.690, .712, .01), (-.600, .726, .02), (-.430, .728, .03), (-.360, .702, .03), (-.310, .664, .02), (-.170, .6365, .1), (-.042, .5950, .002), (-.150, .5830, .08), (-.300, .5720, .1), (-.420, .5740, .08), (-.520, .5980, .08), (-.630, .6460, .1))
O_LOWER = shape((-.382, .10, 0), (.3900, .10, 0), (.3900, .150, .010), (.300, .220, .06), (.170, .300, .06), (.020, .400, .06), (-.066, .494, .010), (-.392, .5560, .005), (-.366, .5200, .05), (-.342, .4700, .06), (-.328, .4000, .08), (-.3295, .3400, .08), (-.344, .2700, .1), (-.364, .1900, .06))
O_ARROW = shape((-.3890, .5620, .003), (-.1060, .4980, .008), (-.0040, .3780, .06), (.1500, .2730, .001), (-.0900, .3560, .3), (-.3200, .4300, .006), (-.3320, .4720, .05), (-.3560, .5220, .05))
O_LINE = (np.array([-.318, .4150]), np.array([.150, .2520]))
O_GRIP1, O_GRIP2 = shape((-.262, .8640, .004), (-.085, .8320, .02), (-.066, .8040, .012), (-.110, .7980, .02), (-.190, .8260, .05)), shape((-.030, .8180, .012), (.100, .7965, .03), (.166, .7960, .012), (.172, .7720, .014), (.110, .7480, .03), (.020, .7560, .03), (-.028, .7840, .02))
O_TGRIP = shape((.018, .8680, .02), (.100, .8760, .03), (.158, .8600, .02), (.176, .8240, .014), (.120, .8140, .02), (.030, .8280, .02))
O_SLOT = shape((.032, .7690, .005), (.134, .8150, .008), (.150, .7940, .010), (.066, .7460, .010), axes=(0, 1))
O_TANK = shape((-.40, .8860, 0), (-.290, .8680, .03), (-.110, .8370, .06), (.015, .8030, .06), (.110, .7890, .02), (.26, .7940, 0), (.26, 1.05, 0), (-.40, 1.05, 0))
O_SIDE = shape((-.312, .8900, .008), (-.100, .8560, .06), (.020, .8230, .06), (.110, .8080, .02), (.180, .8130, .01), (.306, .8080, .006), (.310, .7750, .02), (.180, .7600, .03), (.115, .6550, .012), (.040, .6620, .02), (-.030, .6900, .06), (-.150, .7450, .08), (-.262, .8180, .04))
O_RF = shape((.080, .7240, .012), (.300, .7520, .01), (.430, .7420, .01), (.404, .7030, .02), (.300, .6560, .05), (.214, .6240, .02), (.176, .5980, .012), (.122, .6360, .02), (.086, .6760, .02))
O_WHITE = shape((.604, 1.05, 0), (.604, .9480, .010), (.630, .9030, .008), (.710, .9270, .06), (.822, .9760, .004), (.790, 1.05, 0))

# ------------------------------------------------------------------ paint: slots, zones, panel gaps, pictures (functions of tools/car/livery.py with the bike's own tables)
# colour and metalness; metalness above .97 = satin plastic, .9 to .97 = grip pad, without clear coat
SLOT = dict(blue=('#0a1fa8', .66), deep=('#061066', .6), white=('#f4f5f3', 0), white2=('#f4f5f3', 0), yellow=('#ffc814', 0), helmsep=('#ffc814', 0), black=('#040405', 0), black2=('#040405', 0), inner=('#0d0d0f', 1), satin=('#131416', 1), grip=('#2c2e33', .94))
CL.PAL = {k: i for i, k in enumerate(SLOT)}; CL.PART = dict(cowl=0, tank=1, tail=2, guard=3, blade=4, lower=5, arrow=6, fin=7, side=8, grip=10)
CL.ATLAS = dict(side=[4, 4, 1500, 200], num=[1512, 4, 530, 480], tnum=[1512, 492, 530, 440], vigo=[4, 212, 1100, 210], strip=[4, 430, 1500, 110], tank=[1112, 212, 392, 100], six=[1112, 320, 392, 100], flank=[4, 548, 900, 200])          # pixels of a picture of 2048 x 1024
X, Y, Z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2]); mn = lambda *a: np.minimum.reduce([np.broadcast_to(q, np.shape(a[0])) for q in a]); CLIP = lambda a: np.clip(a, 0, 1)
base_line = lambda P: (Y(P) - .979 - (Z(P) + .620) * .440) * .915                         # along the lower edge of the screen
_plate = lambda P: mn(tab('nP')(Y(P)) + .0105 - X(P), Y(P) - .806 + .10 * X(P))
def z_cowl(m): return CL.zone(m, lambda P: np.maximum(_plate(P), base_line(P) + .0270), 'white', .0050)
PIN = np.linspace(-.70, -.05, 80); PIN = PIN, PchipInterpolator([-.70, -.62, -.52, -.42, -.32, -.18, -.05], [.7030, .6600, .6170, .5945, .5880, .5905, .5960])(PIN)
def z_blade(m): return CL.zone(m, lambda P: mn(.0042 - np.abs(Y(P) - np.interp(Z(P), *PIN)), -.060 - Z(P), Z(P) + .668), 'white', 0)
rear_line = lambda P: _psd(O_BAND, np.ascontiguousarray(P[:, [2, 1]]))
O_BAND = outline([(.50, .118, 0), (.262, .213, .06), (.146, .277, .06), (-.004, .377, .06), (-.112, .506, .012), (-.112, .70, 0), (.50, .70, 0)], .01, .006)
def z_lower(m):
    a, b = O_LINE; d = (b - a) / np.linalg.norm(b - a); m = CL.zone(m, lambda P: mn(.0030 - np.abs((P[:, 2] - a[0]) * -d[1] + (P[:, 1] - a[1]) * d[0]), (P[:, 2] - a[0]) * d[0] + (P[:, 1] - a[1]) * d[1], np.linalg.norm(b - a) - (P[:, 2] - a[0]) * d[0] - (P[:, 1] - a[1]) * d[1]), 'yellow', 0); return CL.zone(m, rear_line, 'blue', 0)
def z_tank(m): z = CL.zone; m = z(m, lambda P: mn(.0250 - X(P), Y(P) - .86), 'yellow', 0); return z(m, lambda P: mn(.0205 - X(P), Y(P) - .86), 'white', 0)
def z_tail(m): return CL.zone(m, O_WHITE, 'white', .0045)
def ang(P): return np.degrees(np.arctan2(P[:, 1] - RF, -(P[:, 2] - ZF))) % 360
def z_guard(m): z = CL.zone; m = z(m, lambda P: (84 - 120 * X(P) - ang(P)) * .0055, 'yellow', 0); return z(m, lambda P: (82.6 - 120 * X(P) - ang(P)) * .0055, 'white', 0)
# creases: (function, half width of the rounding): rows of vertices on both sides keep the facets flat and the edge bright
B_COWL = [(lambda P: np.where(Z(P) > -.72, Y(P) - tab('aR')(Z(P)), 1.), .0050), (lambda P: np.where(Z(P) > -.53, Y(P) - tab('aC')(Z(P)), 1.), .0045), (lambda P: np.where(Y(P) < .965, X(P) - tab('nP')(Y(P)), 1.), .0050)]
B_BLADE = [(lambda P: Y(P) - tab('bR')(Z(P)), .0050)]; B_LOWER = [(lambda P: np.where(Y(P) > .15, Y(P) - tab('lR')(Z(P)), 1.), .0040)]
B_TANK = [(lambda P: np.where((Z(P) > -.325) & (Z(P) < .15), Y(P) - tab('tS')(Z(P)), 1.), .0045)]; B_TAIL = [(lambda P: np.where(Z(P) < .90, Y(P) - tab('uC')(Z(P)), 1.), .0030)]
L_COWL = [(lambda P: Z(P) + .470 + .30 * (Y(P) - .76), lambda P: mn(Y(P) - .60, .803 - Y(P)), 0)]; L_LOWER = [(lambda P: X(P) - .055, lambda P: mn(.16 - Y(P), Z(P) + .30, .34 - Z(P)), 0)]
L_TANK = [(lambda P: Z(P) - .095 + .4 * (Y(P) - .90), lambda P: Y(P) - .79, 0)]; L_TAIL = [(lambda P: Z(P) - .590 + .578 * (Y(P) - .948), lambda P: Y(P) - .72, 0)]
L_SIDE = [(lambda P: Z(P) + .035 + .5 * (Y(P) - .75), lambda P: tab('sS')(Z(P)) - .006 - Y(P), 0)]; B_SIDE = [(lambda P: Y(P) - tab('sS')(Z(P)), .0050)]

def strip(m, t=.0045):
    """Edge of a thin panel: one row of quads along the open border, t deep."""
    k = np.unique(np.round(m.v / 4e-6).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); E = np.r_[m.f[:, [0, 1]], m.f[:, [1, 2]], m.f[:, [2, 0]]]; q = np.sort(k[E], 1); _, i, c = np.unique(q, axis=0, return_index=True, return_counts=True); E = E[i[c == 1]]; E = E[~(np.abs(m.v[E, 0]) < 1e-6).all(1)]; E = E[np.linalg.norm(m.v[E[:, 0]] - m.v[E[:, 1]], axis=1) > 1e-6]
    a, b = E.T; d = m.v[b] - m.v[a]; o = np.cross(d, m.n[a] + m.n[b]); o /= np.maximum(np.linalg.norm(o, axis=1), 1e-12)[:, None]; A = np.zeros((k.max() + 1, 3)); np.add.at(A, k[a], o); np.add.at(A, k[b], o); A /= np.maximum(np.linalg.norm(A, axis=1), 1e-9)[:, None]; own = lambda v: np.where(((A[k[v]] * o).sum(1) > .72)[:, None], A[k[v]], o)
    V = np.r_[m.v[a], m.v[b], m.v[b] - m.n[b] * t, m.v[a] - m.n[a] * t]; N = np.r_[own(a), own(b), own(b), own(a)]; n = len(E); i = np.arange(n); F = np.r_[np.stack([i, i + 3 * n, i + 2 * n], 1), np.stack([i, i + 2 * n, i + n], 1)]; fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); w = (fn * N[F[:, 0]]).sum(1) < 0; F[w] = F[w][:, ::-1]; return Mesh(V, F, N)
def dense(F, lo, hi, h, keep=(), drop=()):
    V, A = mesh_sdf(F, TAB, lo, hi, h, lip=2.4); V, A = clip_x0(F, TAB, V, A); G = grad(F, TAB, V, 5e-4); G /= np.maximum(np.linalg.norm(G, axis=1), 1e-9)[:, None]; m = Mesh(V, A, G)
    for k in keep: m, p = cut(m, k, 2e-4); m = m.pick(p)
    for k in drop: m, p = cut(m, k, 2e-4); m = m.pick(~p)
    return m
def skin(F, lo, hi, h, part, base='blue', zones=None, keep=(), drop=(), bands=(), L=(), err=4.5e-4, imp=None, maxlen=.16, bw=8., edge=.0045, rim='inner'):
    """Right half of a painted panel: dense surface, outlines, colour zones, creases and gaps cut into it, simplified, exact normals, thin edge."""
    m = CL.start(dense(F, lo, hi, h, keep, drop), base); m.fa['part'][:] = CL.PART[part]
    if zones: m = zones(m)
    for i, (f, w) in enumerate(bands): m, p = cut(m, lambda P: w - np.abs(f(P)), 2e-4); m.fa['ln'][p] += 40 * (i + 1)
    for i, (f, k, *_) in enumerate(L): m = CL.panel(m, i, f, k)
    m = CL.finish(m, L, err, maxlen, (F, TAB), True, imp(m) if imp else np.ones(len(m.f)), bw=bw); r = CL.fasteners(m, L) if any(g for *_, g in L) else None
    if edge: e = strip(m, edge); e.at['ci'] = np.full((len(e.v), 1), float(CL.PAL[rim])); e.at['pl'] = np.ones((len(e.v), 1)); e.fa = dict(part=np.full(len(e.f), 9), col=np.full(len(e.f), CL.PAL[rim]), ln=np.zeros(len(e.f), np.int64)); m = join([m, e])
    return m, r
def shell(F, lo, hi, h, keep, err, maxlen=.10, edge=.0036):
    """Thin unpainted panel (right half)."""
    m = dense(F, lo, hi, h, keep); V, A = simplify(m.v, m.f, m.n, 0, err, maxlen, 8., sym=True)[:2]; m = field_normals(F, TAB, V, A, True); return join([m, strip(m, edge)])
# front mudguard and hugger: outline over angle and radius
_rg = lambda pts: (lambda a, q=np.array(pts, float): np.interp(a, q[:, 0], q[:, 1]))
g_low, h_low = _rg([(60, .322), (65, .316), (75, .287), (88, .266), (98, .240), (107, .178), (114, .150), (122, .152), (131, .190), (141, .232), (150, .258), (156, .262), (160, .270)]), _rg([(-10, .318), (0, .300), (20, .286), (45, .300), (62, .326), (80, .352)])
def pol(P, rear_): b, a = P[:, 1] - (RR if rear_ else RF), P[:, 2] - (ZR if rear_ else ZF); d = np.degrees(np.arctan2(b, -a)); return np.hypot(a, b), np.where(d < -90, d + 360, d)
def O_GUARD(P): r, a = pol(P, False); return mn((r - g_low(a)) * .8, (a - 64.5 - 300 * np.maximum(X(P) - .004, 0)) * .0052, (156 - 90 * X(P) - a) * .0052)
def O_HUG(P): r, a = pol(P, True); return mn((r - h_low(a)) * .8, (a + 4) * .0052, (78 - 330 * np.maximum(X(P) - .004, 0) - a) * .0052)

def build(fast=False):
    q = 1.3 if fast else 1.; out = {}
    out['cowl'] = skin(COWL, (-.012, .60, -.83), (.26, 1.10, .09), .0027 * q, 'cowl', 'blue', z_cowl, [O_COWL], [O_SLOT], B_COWL, L_COWL)
    out['blade'] = skin(BLADE, (.02, .55, -.75), (.24, .75, -.01), .0027 * q, 'blade', 'blue', z_blade, [O_BLADE], (), B_BLADE)
    out['lower'] = skin(LOWER, (-.012, .11, -.42), (.24, .60, .41), .0027 * q, 'lower', 'black', z_lower, [O_LOWER], (), B_LOWER, L_LOWER)
    out['arrow'] = skin(ARROW, (.10, .24, -.42), (.24, .60, .18), .0027 * q, 'arrow', 'white', None, [O_ARROW], edge=.0080, rim='white')
    out['tank'] = skin(TANK, (-.012, .77, -.38), (.19, 1.01, .23), .0026 * q, 'tank', 'blue', z_tank, [O_TANK], (), B_TANK, L_TANK)
    out['tail'] = skin(TAIL, (-.012, .70, .26), (.18, 1.02, .95), .0026 * q, 'tail', 'blue', z_tail, [lambda P: Z(P) - .285], (), B_TAIL, L_TAIL)
    out['fin'] = skin(FIN, (-.012, .68, .32), (.12, .88, .70), .0028 * q, 'fin', 'black', None, [lambda P: Z(P) - .335, lambda P: tab('uC')(Z(P)) - .010 - Y(P)], edge=0)
    out['side'] = skin(SIDE, (.04, .63, -.34), (.17, .91, .33), .0030 * q, 'side', 'satin', None, [O_SIDE], (), B_SIDE, L_SIDE)
    for n, F, O in (('grip1', SIDE1, O_GRIP1), ('grip2', SIDE1, O_GRIP2), ('tgrip', TANK1, O_TGRIP)): out[n] = skin(F, (.04, .73, -.28), (.19, .90, .20), .0030 * q, 'grip', 'grip', None, [O], edge=.0040, rim='satin')
    out['guard'] = skin(GUARD, (-.012, .40, -1.0), (.09, .64, -.40), .0025 * q, 'guard', 'blue', z_guard, [O_GUARD]); return out
def covers(fast=False):
    """Unpainted panels of the right half."""
    q = 1.3 if fast else 1.; return dict(rframe=shell(RFRAME, (.04, .58, .06), (.15, .77, .45), .0036 * q, [O_RF], 4e-4, edge=.009), hug=shell(HUG, (-.012, .28, .30), (.12, .69, .74), .0034 * q, [O_HUG], 5e-4), pad=sdf_mesh(PAD, TAB, (-.012, .77, .13), (.16, .95, .60), .0032 * q, err=4e-4, maxlen=.05, sym=True))
def pocket(F, lo, hi, O, t):
    """Dark duct behind an opening: floor t behind the surface and the walls to it. Returns (walls, floor)."""
    m = dense(F, lo, hi, .0032, [O]); V, A = simplify(m.v, m.f, m.n, 0, 5e-4, .05, 8.)[:2]; m = field_normals(F, TAB, V, A); w = strip(m, t); return Mesh(w.v, w.f[:, ::-1], -w.n), Mesh(m.v - m.n * t, m.f, m.n)
def on(F, z, y):
    """Outermost point of a surface at a place of the side view, right side, and its normal."""
    x = np.linspace(.30, 0, 1201); d = F.pts(np.stack([x, 0 * x + y, 0 * x + z], 1), TAB); k = np.nonzero(d < 0)[0][0]; p = np.array([x[k] + (x[k - 1] - x[k]) * d[k] / (d[k] - d[k - 1]), y, z]); n = grad(F, TAB, p[None], 5e-4)[0]; return p, n / np.linalg.norm(n)
SCREWS = [(COWL, (-.447, .7280), (-.4555, .7760), (-.250, .7180), (-.020, .6560), (-.585, .7010), (-.578, .9560)), (BLADE, (-.640, .6720), (-.400, .6060), (-.105, .6010)), (ARROW, (-.3660, .5480), (-.1160, .4830)), (LOWER, (-.3410, .3100), (-.3560, .2200), (.3300, .1840), (.1950, .2660), (.0400, .3680)),
          (SIDE, (-.215, .8000), (.215, .7930)), (RFRAME, (.108, .6740), (.405, .7200)), (TAIL, (.340, .7660), (.480, .7960), (.598, .8960), (.700, .8720)), (FIN, (.420, .7230))]
def quick(p, n, r=.0074):
    """Quick-release screw: a low round head with a slot."""
    M = frame(p, x=n, y=(0, 1, .2)); a = lathe([(r, -.0010), (r, .0014), (r, .0014), (r * .84, .0024)], 10, axis='x'); a.at['uv'] = np.tile(sw('alu'), (len(a.v), 1)); t = np.arange(10) * math.tau / 10; c = np.stack([0 * t + .0024, np.cos(t) * r * .84, np.sin(t) * r * .84], 1); d = Mesh(np.r_[c, [[.0024, 0, 0]]], [[i, (i + 1) % 10, 10] for i in range(10)], np.tile([1., 0, 0], (11, 1))); d.at['uv'] = trim.sticker_uv('screw', np.r_[np.stack([np.cos(t), np.sin(t)], 1) * .5 + .5, [[.5, .5]]]); return join([a, d]).xf(M)
def screws(): return join([quick(*on(F, z, y)) for F, *P in SCREWS for z, y in P])
def screen(nu=18, nv=7):
    """One clean sheet of the screen as a grid (rounded front, both side edges cut off short). Returns the sheet with uv.x = 0 at the foot .. 1 at the top, its upper edge and its foot."""
    zn, W, L = tab('nF'), tab('nW'), tab('nL'); foot = lambda z: .9705 + (z + .622) * .4441; top = lambda z: 1.113 - .79 * (z + .497)
    def z_(t, y): return zn(y) + L(y) * (1 - np.cos(t) ** (2 / 2.4))
    def y_(t, f, y): 
        for _ in range(80): y = .5 * y + .5 * f(z_(t, y))
        return y
    a = np.linspace(0, math.pi / 2 - .02, 400); y0, y1 = y_(a, foot, 0 * a + 1.), y_(a, top, 0 * a + 1.09); tm = a[np.nonzero(y1 - y0 > .010)[0][-1]]; u = np.linspace(-1, 1, 2 * nu + 1); t = np.abs(u) ** .85 * tm; y0, y1 = y_(t, foot, 0 * t + 1.), y_(t, top, 0 * t + 1.09)
    y1 = y0 + np.maximum(y1 - y0, 0) ; v = np.linspace(0, 1, nv + 1); y = y0[:, None] + (y1 - y0)[:, None] * v; T = np.tile(t[:, None], (1, nv + 1)); P = np.stack([np.sign(u)[:, None] * W(y) * np.sin(T) ** (2 / 2.4), y, z_(T, y)], 2); n = nv + 1; i = (np.arange(2 * nu)[:, None] * n + np.arange(nv)).ravel(); F = np.r_[np.stack([i, i + 1, i + n], 1), np.stack([i + 1, i + n + 1, i + n], 1)]
    m = Mesh(P.reshape(-1, 3), F, vnormals(P.reshape(-1, 3), F)); 
    if (m.n[:, 2] < 0).mean() < .5: m = Mesh(m.v, m.f[:, ::-1], -m.n)
    m.v = m.v + m.n * .0014; m.at['uv'] = np.stack([np.tile(v, 2 * nu + 1), np.zeros(len(m.v))], 1); Q = m.v.reshape(2 * nu + 1, n, 3); return m, Q[:, -1], Q[:, 0]
def pictures(m):
    """Words, numbers and stickers on the finished bike (both halves)."""
    m.at['uv'] = np.tile([.9999, .0001], (len(m.v), 1)); d, s = CL.decal, CL.sides
    m = d(m, 'num', (0, .8850, -.690), (-1, 0, 0), (0, .82, .57), .130, .10, h=.142, part='cowl'); m = d(m, 'tnum', (0, .9800, .708), (1, 0, 0), (0, .11, -1), .122, .06, h=.110, part='tail')
    m = s(m, 'side', (.215, .4530, -.1960), .272, .10, dir_=(0, .285, -1), up=(0, 1, .285), face=.3, h=.0390, part='arrow'); m = s(m, 'vigo', (.190, .2880, -.1000), .345, .10, dir_=(0, .215, -1), up=(0, 1, .215), face=.3, h=.0640, part='lower')
    m = s(m, 'strip', (.130, .1800, -.0350), .600, .10, dir_=(0, 0, -1), up=(0, 1, 0), face=.3, h=.0410, part='lower'); m = s(m, 'flank', (.180, .7860, -.5720), .128, .12, dir_=(0, -.10, -1), up=(0, 1, -.10), face=.2, h=.0284, part='cowl'); m = s(m, 'tank', (.150, .8880, -.112), .106, .10, dir_=(0, .06, -1), up=(0, 1, .06), face=.2, part='tank')
    uv = m.at['uv']; k = uv[:, 1] > .001; uv[k, 1] = uv[k, 1] * 2 - 1; return m          # the picture fills only the upper half of the square the helpers assume

