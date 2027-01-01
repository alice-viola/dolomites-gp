"""Everything of the rally car that is not skin: wheels, grille, lamps, splitter, scoop, mirrors, wing, skirts, cage and seats. parts(), wheels(), openings(own) -> [(group, mesh, bone, glow slot, both sides)]; group 'paint:<slot>' = painted, 'thin' = casts no soft shade."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(HERE, '../car')) if p not in sys.path]
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from geo import *
import trim, dims as D, shape as S, body as BD
UP, WH, SP = 1, 5, 9                                          # bones: 0 car, 4 uprights, 4 wheels, 4 sets of spokes (hidden at speed); order FL FR RL RR
SW = {k: v for k, v in trim.SW.items() if k not in ('gold', 'nut', 'caliper', 'wood', 'tcam', 'soot', 'kevlar', 'yellow', 'orange', 'cream')}
SW.update(rim=('#12b81e', .30, .15), calred=('#85888c', .35, .8), interior=('#0c0c0e', .85, 0), lamp=('#f4f1ea', .30, 0), tailred=('#8a0a0c', .25, 0), chrome=('#d8dce0', .12, 1), lampdark=('#4a4e53', .30, .6), amber=('#d9822b', .25, 0), gloss=('#0c0d0e', .22, 0), slat=('#3a3c40', .28, .2), cage=('#b4b8ba', .45, .1), seat=('#1b1c1f', .80, 0), belt=('#14a81f', .70, 0), plastic=('#17181a', .55, 0), blade=('#26282b', .50, 0))
NAMES = list(SW); assert len(NAMES) <= 48
def sw(n): i = NAMES.index(n); return np.array([(i % trim.PER + .5) * trim.CELL / trim.SIZE, 1 - (i // trim.PER + .5) * trim.CELL / trim.SIZE])
def dye(m, n): return m.set('uv', sw(n))
lerp = lambda a, b, t: a + (b - a) * t
def two(m): return join([m, m.flip()])                     # seen from both sides
def turned(P, seg, n): return dye(lathe(P, seg), n)           # profile (radius, x)
def tube(p, r, n, seg=8, k=0): p = np.array(p, float); return dye(sweep(smooth_path(p, k) if k else p, ring(r, seg)), n)
# ------------------------------------------------------------------ places on the body
def find(P0, d, a, b, n=40):
    """Where the lines P0 + t d meet the body between t = a (outside) and b (inside)."""
    P0 = np.atleast_2d(np.asarray(P0, float)); d = np.asarray(d, float); lo, hi = np.full(len(P0), float(a)), np.full(len(P0), float(b)); ts = np.linspace(a, b, 160); V = np.stack([S.WHOLE.pts(np.ascontiguousarray(P0 + d * t), S.TAB) for t in ts]); i = (V < 0).argmax(0); hi = ts[i]; lo = ts[np.maximum(i - 1, 0)]
    for _ in range(n): m = (lo + hi) / 2; w = S.WHOLE.pts(np.ascontiguousarray(P0 + d * m[:, None]), S.TAB) < 0; hi = np.where(w, m, hi); lo = np.where(w, lo, m)
    return P0 + d * ((lo + hi) / 2)[:, None]
on_front = lambda x, y: find(np.stack([np.broadcast_to(x, np.broadcast(x, y).shape).ravel() * 1., np.broadcast_to(y, np.broadcast(x, y).shape).ravel() * 1., np.zeros(np.broadcast(x, y).size)], 1), (0, 0, 1), -2.3, -1.0)
on_top = lambda x, z: find(np.stack([np.broadcast_to(x, np.broadcast(x, z).shape).ravel() * 1., np.zeros(np.broadcast(x, z).size), np.broadcast_to(z, np.broadcast(x, z).shape).ravel() * 1.], 1), (0, 1, 0), 1.6, .3)
on_side = lambda z, y: find(np.stack([np.zeros(np.broadcast(z, y).size), np.broadcast_to(y, np.broadcast(z, y).shape).ravel() * 1., np.broadcast_to(z, np.broadcast(z, y).shape).ravel() * 1.], 1), (1, 0, 0), 1.1, .2)
def normal(P): g = grad(S.WHOLE, S.TAB, np.ascontiguousarray(np.atleast_2d(P)), 1e-3); return g / np.linalg.norm(g, axis=1)[:, None]
def on_corner(s, y):
    """Front corner: s = x + z + 1.842, see body.py."""
    x = np.linspace(.2, .95, 400); P = on_front(x, np.full(400, float(y))); k = P[:, 0] + P[:, 2] + 1.842; i = np.argmax(k > s); return P[i]
on_back = lambda x, y: find(np.stack([np.broadcast_to(x, np.broadcast(x, y).shape).ravel() * 1., np.broadcast_to(y, np.broadcast(x, y).shape).ravel() * 1., np.zeros(np.broadcast(x, y).size)], 1), (0, 0, 1), 2.1, 1.0)
def on_rear(s, y):
    """Rear corner: s = x + 1.80 - z, see body.py."""
    x = np.linspace(.2, .95, 400); P = on_back(x, np.full(400, float(y))); k = P[:, 0] + 1.80 - P[:, 2]; i = np.argmax(k > s); return P[i]
# ------------------------------------------------------------------ wheels
SIZE = (D.RF, .1000, D.BF / 2); RB = .2440                    # radius, half width of the tread, half width overall; radius of the rim's edge
def tyre(seg=80, lod=0):
    """Road tyre of a tarmac rally. Texture (js/car/rally.js): v 0 to .46 side wall from the tread edge to the rim, .5 to 1 across the tread."""
    R, wt, wb = SIZE; H = R - RB; crown = lambda x: R - .0025 * (x / wt) ** 2 - .0016 * (x / wt) ** 6
    side = CubicSpline(range(9), np.array([(crown(wt), wt), (R - .0095, wt + .0060), (R - .16 * H - .008, wb - .0045), (R - .34 * H - .005, wb - .0005), (R - .52 * H, wb), (R - .70 * H, wb - .0030), (R - .85 * H, wb - .0085), (RB + .0035, wb - .0140), (RB - .0060, wb - .0175)]))
    P = [(r, -x) for r, x in side([0, 1.7, 4, 8] if lod else [0, 1.2, 2.8, 4.6, 6.4, 8])[::-1]] + [(crown(x), x) for x in np.linspace(-.72, .72, 2 if lod else 5) * wt] + [tuple(p) for p in side([0, 1.7, 4, 8] if lod else [0, .6, 1.4, 2.4, 3.6, 5, 6.2, 7.2, 8])]; m = lathe(P, seg)
    r = np.hypot(m.v[:, 1], m.v[:, 2]); x = m.v[:, 0]; ax = np.abs(x); q = side(np.linspace(0, 8, 400)); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; _, i = cKDTree(q).query(np.stack([r, ax], 1)); on = (ax <= wt + 1e-9) & (r > R - .03); m.at['uv'][:, 1] = np.where(on, .5 + .5 * (x + wt) / (2 * wt), l[i] / l[-1] * .46)
    f = m.f; t = on[f].all(1); k = np.unique(f[~t][on[f[~t]]]); new = np.arange(len(m.v)); new[k] = len(m.v) + np.arange(len(k)); return Mesh(np.r_[m.v, m.v[k]], np.r_[f[t], new[f[~t]]], np.r_[m.n, m.n[k]], uv=np.r_[m.at['uv'], np.stack([m.at['uv'][k, 0], np.zeros(len(k))], 1)]).trim()
NS = 10; ARM = lambda r: .030 - .024 * np.clip((r - .055) / .175, 0, 1) ** 1.5      # ten spokes; how deep they lie behind the outer face
W_ARM = (.0185, .0150, .0122, .0108, .0112, .0135, .0180, .0260)
def wheel(front, n=NS, w=W_ARM):
    """In the frame of the wheel (axle x, outside +x): [(group, mesh, bone, glow)]."""
    R, wt, wb = SIZE; f = wb * .955; out = [('tyre', tyre(), WH, 0)]
    out.append(('trim', turned([(.2370, f - .010), (.2440, f - .003), (.2445, f + .0030), (.2420, f + .0055), (.2370, f + .0035), (.2300, f - .002), (.2255, f - .012), (.2230, f - .030), (.2160, f - .090), (.2200, -wb * .80), (.2400, -wb * .85)], 72, 'rim'), WH, 0)); arms = []
    rs = np.array([.078, .095, .120, .155, .185, .205, .218, .230]); w = np.array(w); fr = f - .008 - ARM(rs); bk = fr - np.linspace(.040, .026, 8)
    for i in range(n):
        a = 2 * math.pi * i / n + .157; c, s_ = math.cos(a), math.sin(a); P = lambda x, t: np.stack([x, rs * s_ + t * c, rs * c - t * s_], 1); e = w - .0022
        for A, B, out_ in ((P(fr, -e), P(fr, e), (1, 0, 0)), (P(fr, e), P(fr - .003, w), (1, c, -s_)), (P(fr - .003, w), P(bk, w * 1.25), (0, c, -s_)), (P(fr - .003, -w), P(fr, -e), (1, -c, s_)), (P(bk, -w * 1.25), P(fr - .003, -w), (0, -c, s_))): m = grid(np.stack([A, B])); arms.append(m if (m.n @ np.array(out_, float)).mean() > 0 else m.flip())
    out.append(('trim', dye(join(arms), 'rim'), SP, 0)); rr = np.array([.060, .080, .110, .150, .190, .215, .232]); hw = np.interp(rr, rs, w); v = lathe(np.stack([rr, f - ARM(rr) - .004], 1)[::-1], 34); v.at['uv'] = np.stack([np.interp(np.hypot(v.v[:, 1], v.v[:, 2]), rr, np.minimum(1, n * 2 * hw / (2 * math.pi * rr))), np.ones(len(v.v))], 1); out.append(('clear', v, WH, 0))
    h = f - .062; out.append(('trim', turned([(.0900, f - .075), (.0905, f - .046), (.0860, f - .041), (.0790, f - .042), (.0735, f - .049), (.0690, h + .004), (.0660, h), (.0660, h), (.0360, h), (.0330, h - .002), (.0330, h - .002), (.0320, h - .030)], 44, 'rim'), WH, 0)); out.append(('trim', turned([(.0325, h - .026), (0, h - .026)], 20, 'hole'), WH, 0))
    nuts = [T4((h - .002, math.cos(a) * .0500, math.sin(a) * .0500)) for a in np.arange(5) * 2 * math.pi / 5 + .3]; out.append(('trim', dye(join([lathe([(.0095, 0), (.0095, .012), (.0080, .014), (.0080, .014), (0, .014)], 8, 'x').xf(M) for M in nuts]), 'darkmetal'), WH, 0))
    ro = .177 if front else .165; x0, x1 = f - .140, f - .110; d = lathe([(.095, x0), (ro, x0), (ro, x0), (ro, x1), (ro, x1), (.095, x1), (.095, x1), (.095, x0)], 52); d.set('uv', trim.region('disc', np.stack([d.at['uv'][:, 0] * 6 % 1.0001, (np.hypot(d.v[:, 1], d.v[:, 2]) - .093) / (ro - .091)], 1))); out.append(('trim', d, WH, 1)); out.append(('trim', turned([(.098, x1 - .008), (.094, x1 + .004), (.086, x1 + .012), (.084, f - .080)], 34, 'darkmetal'), WH, 0))
    b = np.linspace(-.50, .50, 9) + (math.pi if front else 0); c = np.stack([np.full(9, (x0 + x1) / 2), np.sin(b) * .150, -np.cos(b) * .150], 1); out.append(('trim', dye(sweep(c, np.array([(-.036, -.031), (-.030, -.038), (.030, -.038), (.036, -.031), (.036, .027), (.030, .034), (-.030, .034), (-.036, .027)]), up=(1, 0, 0)), 'calred' if front else 'darkmetal'), UP, 0))
    out.append(('trim', turned([(.2200, f - .165), (0, f - .168)], 34, 'interior'), UP, 0)); return out
def wheels(**kind):
    out = []
    for front in (True, False):
        for side in (0, 1):
            i = (0 if front else 2) + side; M = T4((D.TF / 2, D.RF, D.ZF if front else D.ZR))
            for g, m, b, gl in wheel(front, **kind):
                q = m.xf(M); q = q if side else q.mirror()
                if g == 'tyre' and not side: q.at['uv'] = q.at['uv'] * (-1, 1) + (1, 0)          # mirrored wheel: turn the texture round, so that the words read normally from outside
                out.append((g, q, b + i, gl and gl + i, False))
    return out
# ------------------------------------------------------------------ openings: the piece of skin moves in, walls join it to the edge
def inset(m, d):
    """(back, walls) of an opening whose lid m goes back by the vector d."""
    d = np.asarray(d, float); e = np.r_[m.f[:, [0, 1]], m.f[:, [1, 2]], m.f[:, [2, 0]]]; nx = m.n[np.r_[m.f[:, 0], m.f[:, 1], m.f[:, 2]]]; k = np.unique(np.round(m.v, 6), axis=0, return_inverse=True)[1].ravel(); s = np.sort(k[e], 1); _, i, c = np.unique(s, axis=0, return_index=True, return_counts=True); e, nx = e[i[c == 1]], nx[i[c == 1]]; keep = ~((np.abs(m.v[e][:, :, 0]) < 1e-6).all(1)); e, nx = e[keep], nx[keep]
    a, b = m.v[e[:, 0]], m.v[e[:, 1]]; n = np.cross(nx, b - a); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]; V = np.stack([a, b, b + d, a + d], 1).reshape(-1, 3); q = np.arange(len(e))[:, None] * 4; F = np.r_[q + [0, 1, 2], q + [0, 2, 3]]; fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); bad = (fn * np.r_[n, n]).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    w = Mesh(V, F, np.repeat(n, 4, 0)); bk = Mesh(m.v + d, m.f.copy(), m.n.copy()); return bk, w
def openings(own):
    """What lies behind grille, intake, head lamps, bonnet outlets, and the lamp covers."""
    out = []; T = lambda n, m, both=True, glow=0: out.append(('trim', dye(m, n), 0, glow, both))
    for k, d, back, wall_ in (('grille', (0, 0, .055), 'hole', 'plastic'), ('lens', (-.022, 0, .060), 'lampdark', 'lampdark'), ('vent', (0, -.030, .006), 'hole', 'gloss')): b, w = inset(own[k], d); T(back, b); T(wall_, w)
    b, w = inset(own['intake'], (0, 0, .060)); T('plastic', w); b.set('uv', trim.region('rad', np.stack([np.clip(b.v[:, 0] / .44, 0, 1), np.clip((b.v[:, 1] - .16) / .24, 0, 1)], 1))); out.append(('trim', b, 0, 0, True))
    c = own['lens'].copy(); c.at = {}; c.fa = {}; c.v = c.v + c.n * .0005; c.set('uv', [0., 2.]); out.append(('clear', c, 0, 0, True)); g = own['glass'].copy(); g.at = {}; g.fa = {}; g.set('uv', [0., 0.]); out.append(('clear', g, 0, 0, True)); t = own['tail'].copy(); t.at = {}; t.fa = {}; T('tailred', t, True, 7)
    b, w = inset(own['rev'], (-.008, 0, -.019)); T('lamp', b); T('chrome', w); c = own['rev'].copy(); c.at = {}; c.fa = {}; c.v = c.v + c.n * .0006; c.set('uv', [0., 2.]); out.append(('clear', c, 0, 0, True)); return out
# ------------------------------------------------------------------ parts of the body
def slab(p2, t, place, r=.02, step=.06, edge=1): return plate(outline(p2, r, step), t, place, step=step, edge=edge)
flat = lambda y: (lambda P: np.stack([P[:, 0], y(P) if callable(y) else np.full(len(P), y), P[:, 1]], 1)); wall = lambda x: (lambda P: np.stack([np.full(len(P), x), P[:, 1], P[:, 0]], 1)); facing = lambda z: (lambda P: np.stack([P[:, 0], P[:, 1], np.full(len(P), z)], 1))
def blade(W, c, z0, y0, inc, th, cam, n=14, droop=0.):
    q = np.array(foil(n, th, cam), float).reshape(-1, 2); a, b = math.cos(inc), math.sin(inc); return loft([np.stack([np.full(len(q), x), y0 - droop * (x / W) ** 2 + q[:, 0] * c * b - q[:, 1] * c * a, z0 + q[:, 0] * c * a + q[:, 1] * c * b], 1) for x in np.linspace(-W, W, 9)], capbulge=0)
def parts():
    out = []; put = lambda g, m, both=True, glow=0: out.append((g, m, 0, glow, both)); C = lambda m, both=True: put('carbon', m, both); T = lambda n, m, both=True, glow=0: put('trim', dye(m, n), both, glow); P_ = lambda n, m, both=True: put('paint:' + n, m, both)
    # grille: frame along the edge, upright slats
    g = np.array(BD.GRILLE); e = smooth_path(outline([tuple(p) for p in g] + [(-x, y) for x, y in g[-2:0:-1]], .008, .012), 200, True); e = e[e[:, 0] >= -1e-3]; e = e[np.argsort(np.unwrap(np.arctan2(e[:, 1] - .505, e[:, 0] + .02)))]; e[[0, -1], 0] = 0; q = on_front(e[:, 0], e[:, 1]); q[:, 2] -= .002; T('slat', sweep(q, superring(.0095, .0075, 10), up=(0, 0, 1)))
    top = lambda x: np.interp(x, [p[0] for p in BD.GRILLE[:5]], [p[1] for p in BD.GRILLE[:5]]); bot = lambda x: np.interp(x, [0, .12, .285, .312, .362, .398, .405], [.418, .419, .424, .434, .487, .545, .590])
    for i in range(10):
        x = .0405 * i; y = np.linspace(bot(x) + .004, top(x) - .004, 7); z = on_front(np.full(7, x), y)[:, 2]; T('slat', plate(np.r_[np.stack([z + .003, y], 1), np.stack([z + .044, y], 1)[::-1]], .0100, wall(x), step=.05, edge=2), i > 0)
    # cooler behind the lower intake: wires
    it = np.array(BD.INTAKE)
    for y in np.linspace(.180, .380, 11): w = np.interp(y, [.163, .289, .386], [.424, .437, .372]) - .004; x = np.linspace(-w, w, 11); put('thin', dye(sweep(on_front(x, np.full(11, y)) + (0, 0, .030), ring(.0016, 3)), 'grey'), False)
    for x in np.arange(-10, 11) * .0385: y = np.linspace(.165, .394 if abs(x) < .35 else .394 - (abs(x) - .35) * 1.2, 4); put('thin', dye(sweep(on_front(np.full(4, x), y) + (0, 0, .032), ring(.0016, 3)), 'grey'), False)
    # head lamps: two bowls and a strip of light
    dr = np.array([.33, .02, -.94]); dr /= np.linalg.norm(dr)
    at_ = lambda s, y, d: on_corner(s, y) + np.array([-.38, 0, .92]) * d
    P = np.array([[at_(s, lerp(.492 + .02 * (s < .7), .612 + .06 * (s - .8), v), .018 + .030 * math.sin(math.pi * u) ** .7) for v in np.linspace(0, 1, 7)] for u, s in zip(np.linspace(0, 1, 15), np.linspace(.645, .925, 15))]); put('trim', two(dye(grid(P), 'chrome')))
    for s in np.linspace(.665, .775, 6): T('lampdark', sweep(np.array([at_(s, y, .020 + .030 * math.sin(math.pi * (s - .645) / .28) ** .7 - .004) for y in (.512, .555, .602)]), superring(.0028, .002, 6), up=(0, 0, 1)))
    T('chrome', sweep(smooth_path(np.array([at_(.945, .508, .014), at_(.985, .560, .016), at_(1.005, .622, .014)]), 9), superring(.0095, .005, 8), up=(0, 0, 1))); T('chrome', sweep(np.array([at_(s, y, .016) for s, y in ((.470, .512), (.505, .535), (.540, .565))]), superring(.012, .005, 8), up=(0, 0, 1))); T('amber', lathe([(0, .012), (.012, .008), (.016, 0)][::-1], 12, 'z').xf(frame(at_(.560, .522, .026), y=(0, 1, 0), z=dr)))
    o = outline([tuple(p) for p in BD.LENS], .008, .03); q = np.array([on_corner(s, y) for s, y in o]); T('gloss', sweep(np.r_[q, q[:1]] + (.001, 0, -.001), superring(.0045, .0045, 8), up=(0, .2, -1), caps=False))
    for s, y, r, b in ((.840, .553, .030, .020),):
        M = frame(on_corner(s, y) - dr * .022 + np.array([-.004, 0, 0]), y=(0, 1, 0), z=dr); t = np.linspace(.12, 1, 7); put('trim', dye(lathe(np.stack([r * t, (t * t - 1) * r * .85], 1), 22, 'z').xf(M), 'chrome')); T('lamp', lathe([(0, -r * .2), (b * .45, -r * .24), (b * .5, -r * .8)][::-1], 12, 'z').xf(M), True, 8); T('darkmetal', lathe([(r + .003, -.004), (r + .002, .001), (r - .001, -.001)], 22, 'z').xf(M))
    # emblem: a ring with a mountain
    c = on_front(0., .603)[0]; n = normal(c)[0]; M = frame(c + n * .002, y=(0, 1, 0), z=n); T('chrome', lathe([(.0405, 0), (.0405, .004), (.0380, .006), (.0345, .004), (.0340, 0)][::-1], 36, 'z').xf(M), False); T('gloss', lathe([(.0345, .0015), (0, .0030)], 30, 'z').xf(M), False); T('chrome', plate(outline([(-.029, -.014), (-.011, .013), (-.003, .002), (.006, .019), (.029, -.014), (.004, -.007)], .001, .01), .003, lambda P: np.stack([P[:, 0], P[:, 1], np.full(len(P), .004)], 1), step=.02, edge=1).xf(M), False)
    # bonnet: raised lip and blade of the outlets, mesh, pins
    q = on_top(np.array([.560, .546, .544, .548, .566]), np.array([-1.535, -1.44, -1.33, -1.25, -1.195])); T('gloss', sweep(smooth_path(q, 14) + (0, .008, 0), np.array([(-.0025, -.012), (.0025, -.012), (.0025, .012), (-.0025, .012)]), up=(0, 1, 0), scale=np.stack([np.ones(14), np.interp(np.linspace(0, 1, 14), [0, .15, .7, 1], [.5, 1.1, 1, .25])], 1)))
    q = on_top(np.array([.556, .590, .628, .650]), np.array([-1.540, -1.548, -1.553, -1.500])); T('gloss', sweep(smooth_path(q, 8) + (0, .004, .006), superring(.014, .007, 8), up=(0, 1, 0)))
    v = BD.vent; zz = np.arange(-1.53, -1.05, .024)
    for z in zz:
        x = np.linspace(.54, .71, 60); Q = on_top(x, np.full(60, z)); ok = v(Q) > .002
        if ok.sum() > 3: a = Q[ok][[0, len(Q[ok]) // 2, -1]]; put('thin', dye(sweep(a - (0, .006, 0), ring(.0018, 3)), 'plastic'))
    for x in np.arange(.555, .705, .020):
        z = np.linspace(-1.56, -1.04, 120); Q = on_top(np.full(120, x), z); ok = v(Q) > .002
        if ok.sum() > 6: a = Q[ok][np.linspace(0, ok.sum() - 1, 6).astype(int)]; put('thin', dye(sweep(a - (0, .006, 0), ring(.0018, 3)), 'plastic'))
    c = on_top(.390, -1.648)[0]; n = normal(c)[0]; M = frame(c, x=(.35, 0, 1), y=n) @ T4(rx=-math.pi / 2); T('chrome', lathe([(.021, 0), (.021, .003), (.017, .004), (.017, .004), (.006, .004), (.006, .008), (0, .009)], 18, 'z').xf(frame(c, x=(1, 0, .2), z=n))); u = np.array([.16, .285, .96]); T('red', sweep(c + n * .0065 + u * np.linspace(-.046, .046, 5)[:, None], superring(.011, .0035, 8), up=n, scale=np.array([.6, 1, .8, 1, .6])))
    # lip under the bumper: upright rubber band with its screws, floor plate
    x = np.r_[np.linspace(0, .70, 15), .75, .785, .805]; q = on_front(x, np.full(len(x), .165)); q = np.r_[q, [[.838, .165, -1.555]]]; up_ = np.tile((0, 1., 0), (len(q), 1)); t = np.gradient(q, axis=0); o_ = np.stack([-t[:, 2], 0 * t[:, 0], t[:, 0]], 1); o_ = -o_ / np.linalg.norm(o_, axis=1)[:, None]; o_ *= np.sign((o_ * (q - (0, .165, -1.2))).sum(1))[:, None]; b = q * (1, 0, 1) + o_ * .017 + (0, .092, 0); T('blade', sweep(b, np.array([(-.004, -.034), (.004, -.034), (.004, .034), (-.004, .034)]), up=(0, 1, 0)))
    for i in range(1, len(b) - 1, 2): T('screw', lathe([(.0040, 0), (.0030, .0016), (0, .0018)], 8, 'z').xf(frame(b[i] + o_[i] * .004 + (0, .019, 0), y=(0, 1, 0), z=o_[i])))
    C(plate(outline([(0, -1.95)] + [(p[0] * .99, p[2] + .012) for p in b[2:-1:2]] + [(.84, -1.56), (.56, -1.56), (.56, -1.40), (0, -1.40)], 0, .05), .008, flat(.074), step=.10, edge=1))
    # skirts below the doors, step behind the front arch, floor
    st = []
    for z, y0, y1, x1 in ((-.775, .150, .182, .862), (-.765, .131, .188, .880), (-.45, .134, .193, .884), (-.15, .139, .200, .884), (.20, .144, .212, .884), (.50, .150, .224, .882), (.690, .155, .232, .874), (.705, .175, .222, .862)): h, w = (y1 - y0) / 2, (x1 - .78) / 2; q = superring(w, h, 20, 4.5); st.append(np.stack([.78 + w + q[:, 0], (y0 + y1) / 2 + q[:, 1], np.full(20, z)], 1))
    P_('white', loft(st, capbulge=.02)); T('interior', slab([(0, -1.5), (.55, -1.5), (.55, -.78), (.80, -.78), (.80, .72), (.55, .72), (.55, 1.55), (0, 1.55)], .012, flat(.118), .01, .25))
    for z in (-.52, .0, .46): T('hole', lathe([(.011, 0), (.010, .0015), (0, .001)], 12, 'x').xf(T4((.8835, .165, z))))
    # roof scoop: wedge with its mouth to the front
    zs = np.array([-.300, -.285, -.250, -.180, -.080, .010, .040, .048]); hs = np.array([.012, .021, .025, .030, .034, .036, .034, .018]); ws = np.array([.205, .212, .216, .222, .234, .244, .246, .240]); st = []
    for z, h, w in zip(zs, hs, ws): y = float(on_top(0., z)[0, 1]); u = np.linspace(-1, 1, 15); x = u * w; top_ = on_top(x, np.full(15, z))[:, 1] * .5 + y * .5 + h * (1 - np.abs(u) ** 3 * .40); lo = on_top(x, np.full(15, z))[:, 1] - .006; st.append(np.r_[np.stack([x, top_, np.full(15, z)], 1), np.stack([x, lo, np.full(15, z)], 1)[::-1]])
    P_('black', loft(st, capbulge=0), False); y = on_top(np.linspace(-.185, .185, 9), np.full(9, -.297))[:, 1]; T('hole', sweep(np.stack([np.linspace(-.185, .185, 9), y + .013, np.full(9, -.3015)], 1), superring(.006, .007, 8), up=(0, 1, 0)), False)
    # mirrors
    st = []
    for z, sx, sy in ((-.845, .018, .012), (-.832, .048, .026), (-.800, .072, .036), (-.755, .084, .041), (-.715, .087, .042), (-.700, .086, .041)): q = superring(sx, sy, 20, 2.8); st.append(np.stack([.930 + q[:, 0], .850 + q[:, 1] - .010 * (q[:, 0] / .08) ** 2, np.full(20, z)], 1))
    P_('black', loft(st, capbulge=0)); T('mirror', slab([tuple(p) for p in superring(.079, .035, 20) + (.930, .847)], .002, facing(-.6985), .001, .4)); T('gloss', sweep(smooth_path(np.array([(.745, .828, -.735), (.800, .822, -.745), (.870, .832, -.755)]), 7), superring(.030, .011, 10), up=(0, 1, 0), scale=np.linspace(1.25, .8, 7)))
    # door handles
    for z, y, n in ((.030, .688, 'white'), (.800, .715, 'green')):
        p = on_side(np.linspace(z - .080, z + .080, 9), np.full(9, y) + np.linspace(-.004, .004, 9)); off = .006 + .016 * np.sin(np.linspace(0, math.pi, 9)) ** .5; P_(n, sweep(p + np.stack([off, 0 * off, 0 * off], 1), superring(.014, .0075, 10), up=(1, 0, 0), scale=np.interp(np.linspace(0, 1, 9), [0, .15, .85, 1], [.55, 1, 1, .55]))); T('hole', slab([(z - .050, y - .019), (z + .050, y - .015), (z + .050, y + .017), (z - .050, y + .013)], .002, lambda P: on_side(P[:, 0], P[:, 1]) + (.0006, 0, 0), .014, .025))
    # wipers, aerial, sliding window of the front door
    for a, b in (((.14, -1.085), (-.38, -1.020)), ((.64, -.850), (.16, -1.060))):
        x = np.linspace(a[0], b[0], 9); z = np.linspace(a[1], b[1], 9) + .030 * np.sin(np.linspace(0, math.pi, 9)) * np.sign(1) * -1; z = np.maximum(z, -1.10 + .50 * x * x); q = on_top(x, z); T('interior', sweep(q + (0, .007, 0), superring(.0035, .0075, 8), up=(0, 1, .5)), False); m = smooth_path(np.array([q[0 if a[0] < .5 else -1] + (0, .006, -.030), (q[2] + q[3]) / 2 + (0, .026, -.008), q[5] + (0, .020, 0)]), 8); T('interior', sweep(m, ring(.0055, 6)), False)
    p = np.array([(-.400, .945), (-.372, 1.064), (-.060, 1.070), (.010, 1.045), (.008, .985), (-.040, .948)]); o = outline([tuple(k) for k in p], .03, .03); q = on_side(o[:, 0], o[:, 1]); q = np.r_[q, q[:1]]; T('grey', sweep(q + (.002, 0, 0), superring(.003, .002, 6), up=(1, 0, 0), caps=False))
    for z in (.402, .484, .565, .650, .734, .818): y = 1.158 - .016 * (z - .4); c = on_side(z, y)[0]; n = normal(c)[0]; T('gloss', lathe([(.026, 0), (.026, .0025), (.022, .0025), (.022, 0)][::-1], 18, 'z').xf(frame(c + n * .0008, y=(0, 1, 0), z=n)))
    # rear wing: blade with a turned-up edge on two struts, end plates
    W = .565; P_('black', blade(W, .225, 1.370, 1.262, math.radians(5), .09, .06, droop=.014), False); P_('black', blade(W, .050, 1.580, 1.284, math.radians(30), .12, .05, 8, droop=.014), False); P_('black', slab([(1.362, 1.243), (1.420, 1.268), (1.560, 1.284), (1.632, 1.306), (1.636, 1.275), (1.606, 1.170), (1.572, 1.166), (1.500, 1.205)], .010, wall(W + .002), .014))
    P_('black', slab([(1.20, 1.235), (1.36, 1.252), (1.55, 1.266), (1.56, 1.248), (1.44, 1.190), (1.34, 1.190)], .016, wall(.300), .02))
    # tail lamps: ribs and two bulbs behind the clear glass, seams of the red one
    edge = lambda y: (np.interp(y, [.653, .727], [.905, .944]), np.interp(y, [.655, .739], [.640, .690])); deep_ = np.array([-.010, 0, -.024])
    for y in np.linspace(.664, .722, 7): a, b = edge(y); q = np.array([on_rear(s, y) for s in np.linspace(a - .012, b + .016, 6)]); T('chrome', sweep(q + deep_ * .55, superring(.0024, .0024, 6), up=(0, 1, 0)))
    for s_, y, n, r in ((.880, .692, 'amber', .020), (.775, .695, 'lamp', .024)): c = on_rear(s_, y); n_ = normal(c)[0]; T(n, lathe([(r, 0), (r * .85, .007), (r * .45, .012), (0, .0125)], 16, 'z').xf(frame(c - n_ * .016, y=(0, 1, 0), z=n_)))
    for p in (((.944, .727), (1.010, .7637)), ((.905, .653), (.975, .600)), ((.690, .739), (.944, .727)), ((.944, .727), (.905, .653)), ((.905, .653), (.640, .655))): q = np.array([on_rear(lerp(p[0][0], p[1][0], t), lerp(p[0][1], p[1][1], t)) for t in np.linspace(0, 1, 6)]); n = normal(q); T('tailred', sweep(q + n * .0010, superring(.0030, .0018, 6), up=n.mean(0)))
    # behind: diffuser, exhaust, rear lamp, tow strap
    C(slab([(0, 1.52), (.56, 1.52), (.72, 1.66), (.62, 1.790), (.44, 1.845), (0, 1.850)], .010, flat(lambda P: .112 + .030 * np.clip((P[:, 1] - 1.55) / .3, 0, 1) ** 1.3), .02, .09))
    for x in (.12, .27, .60): e = 1.852 - .06 * (x > .5); C(slab([(1.56, .100), (e - .03, .118), (e, .135), (e, .215), (e - .012, .232), (1.60, .150)], .006, wall(x), .006, .1))
    # the exhaust, measured on a photo of the tail: a wide pipe in the middle, through an oval opening across the lower edge of the bumper, with a bolted ring of metal around it
    y0, z0, a, b = .276, 1.8332, .104, .066; M = np.array([[1, 0, 0, 0], [0, 1, 0, y0], [0, .2, 1, z0], [0, 0, 0, 1.]]); oval = M @ np.diag([a, b, 1, 1])      # .2: how far the bumper leans back there
    T('hole', lathe([(0, .0016), (.90, .0016)][::-1], 40, 'z').xf(oval), False); T('alu', lathe([(1, -.003), (1, .0030), (.985, .0045), (.875, .0045), (.860, .0030), (.860, -.003)], 48, 'z').xf(oval), False)
    for t in np.arange(10) * math.pi / 5 + .31: T('darkmetal', lathe([(.0040, 0), (.0036, .0026), (0, .0030)], 8, 'z').xf(M @ T4((.930 * a * math.cos(t), .930 * b * math.sin(t), .0045))), False)
    P = T4((0, y0, 1.760)); T('titanium', lathe([(.0420, 0), (.0420, .144), (.0402, .1465), (.0385, .144), (.0385, .020)], 32, 'z').xf(P), False); T('hole', lathe([(.0386, .050), (0, .050)], 20, 'z').xf(P), False)
    T('interior', slab([(-.247, .245), (-.143, .245), (-.143, .289), (-.247, .289)], .02, facing(1.828), .008, .1), False); T('tailred', slab([(-.239, .253), (-.151, .253), (-.151, .281), (-.239, .281)], .004, facing(1.8395), .004, .1), False, 5); return out + [(g, m, 0, gl, b) for g, m, gl, b in cabin()]
# ------------------------------------------------------------------ inside: what one sees through the windows
def cabin():
    out = []; T = lambda n, m, both=True: out.append(('trim', dye(m, n), 0, both)); tu = lambda *p, r=.019, k=14, both=True, n='cage': T(n, sweep(smooth_path(np.array(p, float), k) if len(p) > 2 else np.array(p, float), ring(r, 9)), both)
    T('interior', slab([(0, -.95), (.49, -.95), (.49, -.74), (.72, -.74), (.72, .80), (.49, .80), (.49, 1.45), (0, 1.45)], .02, flat(.24), .01, .4)); T('interior', slab([(0, .24), (.49, .24), (.49, .70), (.70, .72), (.70, .74), (.55, .79), (0, .84)], .02, facing(-.93), .01, .4)); T('interior', slab([(0, .24), (.49, .24), (.49, .70), (.66, .72), (.66, .86), (0, .86)], .02, facing(1.05), .01, .4))
    d = np.array([(-.965, .80), (-.80, .842), (-.56, .842), (-.50, .815), (-.505, .735), (-.60, .68), (-.94, .66)]); o = outline([tuple(p) for p in d], .03, .05); T('plastic', loft([np.stack([np.full(len(o), x), o[:, 1] - .02 * (x / .7) ** 2, o[:, 0] + .05 * (x / .7) ** 2], 1) for x in np.linspace(-.69, .69, 7)], capbulge=0), False); T('plastic', slab([(-.14, .26), (.14, .26), (.11, .72), (-.11, .72)], .10, lambda P: np.stack([P[:, 0], P[:, 1], -.56 + .5 * np.maximum(.52 - P[:, 1], 0)], 1), .02, .1), False)
    for x in (.33,):      # the other seat: shell with high wings, belts. The driver, the driver's seat, wheel and lever come from inside.py
        st = []
        for t, w, dp in ((0, .15, .05), (.18, .22, .10), (.40, .235, .12), (.58, .245, .14), (.72, .225, .12), (.84, .165, .09), (.95, .155, .10), (1., .12, .07)):
            c = np.array([x, .36 + .74 * t, .16 + .24 * t ** 1.2]); u = np.linspace(-1, 1, 13); q = np.stack([c[0] + u * w, np.full(13, c[1]), c[2] - dp * np.abs(u) ** 3.2], 1); st.append(np.r_[q, (q + (0, 0, .035))[::-1] * (1, 1, 1)])
        T('seat', loft(st, capbulge=0), False); st = []
        for t, w, dp in ((0, .23, .07), (.5, .235, .10), (1., .21, .08)): u = np.linspace(-1, 1, 13); z = .20 - .46 * t; q = np.stack([x + u * w, .40 + .055 * t + dp * np.abs(u) ** 3.2, np.full(13, z)], 1); st.append(np.r_[q, (q - (0, .04, 0))[::-1]])
        T('seat', loft(st, capbulge=0), False)
        for s in (-.07, .07): p = np.array([(x + s, .965, .345), (x + s * .95, .90, .290), (x + s * .8, .72, .225), (x + s * .5, .50, .100)]); T('belt', sweep(smooth_path(p, 10), superring(.024, .003, 6), up=(0, .4, -1)), False)
    # cage: main hoop, front legs along the posts, roof cross, door cross, stays to the rear
    top_ = (.545, 1.205); hoop = [(.655, .25, .33), (.668, .62, .33), (.655, .86, .335), (.590, 1.06, .34), (.515, 1.185, .345), (.36, 1.235, .345), (0, 1.245, .345)]; tu(*hoop, k=22); tu((.50, 1.195, .33), (.515, 1.185, .05), (.505, 1.165, -.16), (.545, 1.02, -.46), (.605, .86, -.77), (.640, .62, -.86), (.650, .25, -.86), k=26); tu((0, 1.205, -.205), (.30, 1.200, -.185), (.495, 1.168, -.150))
    tu((.50, 1.19, .33), (-.48, 1.19, -.12), both=True, r=.016); tu((.660, .30, .33), (.645, .74, -.80), r=.016); tu((.660, .74, .33), (.650, .32, -.80), r=.016); tu((.52, 1.185, .35), (.50, 1.06, .80), (.50, .80, 1.25), r=.016); tu((.645, .84, .34), (-.50, .30, .34), r=.016, both=True)
    T('darkmetal', slab([(-.115, .24), (-.040, .24), (-.055, .545), (-.100, .545)], .008, facing(-.300), .05, .2), False); T('darkmetal', slab([(-.045, .24), (.015, .24), (.007, .548), (-.037, .548)], .008, facing(-.345), .05, .2), False); T('darkmetal', slab([(-.395, .66), (-.265, .66), (-.290, .745), (-.370, .745)], .008, facing(-.520), .05, .2), False); return out
