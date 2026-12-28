"""Skin of the GT car: zones of paint, glass and lamps cut into one surface (shape.py), simplified by regions. Right half; the baker mirrors it."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(HERE, '../car')) if p not in sys.path]
import shape as S
from shape import *
from geo import *
import livery as CL
# paint slots: colour, metalness; > .9 satin black without clear coat, .5 a film that one can look through from inside. The colour of 'fade' runs along the car (js/car/gt.js). 'glass', 'led', 'tail' leave the paint in the baker.
SLOT = dict(fade=('#b81f33', .32), gloss=('#08090b', 0), film=('#0a0a0c', .5), satin=('#101113', 1), inner=('#0b0b0c', 1), black=('#050506', 0), dark=('#1a1b1f', .2), helmsep=('#ffffff', 0), glass=('#000000', 0), led=('#ffffff', 0), tail=('#ff0000', 0))
CL.PAL = {k: i for i, k in enumerate(SLOT)}; CL.PART = dict(skin=0, wing=1)
CL.ATLAS = dict(num=[4, 4, 1100, 660], name=[4, 680, 2040, 246], gp=[4, 940, 2040, 240])
deep = lambda P: -pts(S.WHOLE)(P) - .013          # inside an opening
sill = lambda P: mn(.215 + .05 * np.clip(Z(P), -1, 1) - Y(P), pts(S.WHOLE)(P) + .006)
_lamp = inpoly([(.600, .478), (.640, .545), (.800, .640), (.930, .690), (.955, .640), (.860, .575), (.720, .512)], .012); lamp = lambda P: np.where((Z(P) < -1.8) & (deep(P) < 0), _lamp(np.stack([X(P), Y(P)], 1)), -1.)
_led = inpoly([(.655, .528), (.665, .545), (.800, .624), (.922, .672), (.928, .655), (.808, .606)], .004); led = lambda P: np.where(Z(P) < -1.8, _led(np.stack([X(P), Y(P)], 1)), -1.)
_tl = inpoly([(.640, .812), (.950, .812), (.950, .796), (.905, .700), (.888, .700), (.915, .794), (.640, .798)], .003); tail_ = lambda P: np.where((Z(P) > 1.9) & (deep(P) < 0), _tl(np.stack([X(P), Y(P)], 1)), -1.)
ZONES = [(sill, 'satin'), (visor, 'gloss'), (frame_, 'gloss'), (strip, 'film'), (glass, 'glass'), (lamp, 'gloss'), (led, 'led'), (tail_, 'tail'), (deep, 'inner')]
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
flank, plan = (lambda P: np.stack([Z(P), Y(P)], 1)), (lambda P: np.stack([X(P), Z(P)], 1)); out_ = lambda P: np.minimum(X(P) - .55, .008 + pts(S.WHOLE)(P)) * 1.; up = lambda y: (lambda P: np.minimum(Y(P) - y, .008 + pts(S.WHOLE)(P)))
LINES = [(*line([(-.52, .885), (-.62, .80), (-.66, .62), (-.64, .40), (-.60, .245)], flank, out_), 0), (*line([(.46, .93), (.43, .78), (.33, .55), (.20, .36), (.12, .245)], flank, out_), 0),
         (*line([(0, -.945), (.25, -.955), (.46, -1.02), (.575, -1.15), (.585, -1.45), (.56, -1.75), (.45, -1.93), (.2, -1.985), (0, -1.99)], plan, up(.5), 120), .21), (*line([(.13, 1.33), (.70, 1.33), (.715, 1.42), (.705, 1.98), (.66, 2.02), (.10, 2.02)], plan, up(.7), 100), .24)]
BOX = (-.012, .06, -2.32), (1.04, 1.24, 2.22)
def dense(h):
    V, A = mesh_sdf(S.BODY, TAB, *BOX, h); V, A = clip_x0(S.BODY, TAB, V, A); G = grad(S.BODY, TAB, V, 5e-4); G /= np.maximum(np.linalg.norm(G, axis=1), 1e-9)[:, None]; return Mesh(V, A, G)
def weight(m):
    """How much detail a place deserves: little inside the openings and under the floor."""
    c = m.v[m.f].mean(1); w = np.ones(len(c)); w[deep(c) > .02] = .10; w[deep(c) > .10] = .04; w[(c[:, 1] < .10)] = .05; return w
def skin(fast=False):
    """(painted skin, {glass, led, tail}, fasteners) of the right half."""
    m = CL.start(dense(.010 if fast else .0055), 'fade')
    for f, n in ZONES: m = CL.zone(m, f, n, 0)
    for i, (f, k, _) in enumerate(LINES): m = CL.panel(m, i, f, k)
    m = CL.finish(m, [(f, k, g) for f, k, g in LINES], 4.5e-4, .16, (S.BODY, TAB), True, weight(m), bw=10.); c = m.fa['col']; own = {k: m.pick(c == CL.PAL[k]) for k in ('glass', 'led', 'tail')}; sk = m.pick(~np.isin(c, [CL.PAL[k] for k in own]))
    return sk, own, CL.fasteners(sk, LINES)
def pictures(m):
    m.at['uv'] = np.tile([.9999, .0001], (len(m.v), 1)); s = lambda *a, **k: CL.sides(m, *a, part='skin', **k); d = lambda *a, **k: CL.decal(m, *a, part='skin', **k)
    m = s('num', (.95, .445, -.06), .50, .20, h=.30, face=.3); m = s('name', (.98, .812, 1.24), .62, .16, h=.075, face=.3); m = d('num', (0, .60, -1.79), (-1, 0, 0), (0, .25, 1), .46, .14, h=.305, face=.3); return d('name', (0, 1.085, -.272), (-1, 0, 0), (0, .30, 1), .60, .10, h=.080, face=.3)
