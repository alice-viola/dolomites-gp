"""Everything of the Marmolada 4 that is not skin: wheels, six lamps, grilles, meshes, wing, fins, mirrors, cage and seats. Tyre and tools for plates come from the small rally car (tools/rally/parts.py), which here finds the body and the sizes of this folder."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]; sys.path += [os.path.normpath(os.path.join(HERE, p)) for p in ('../rally', '../car')]
import dims as D, shape as S, body as BD          # of this folder, before parts.py asks for them
import parts as B
from parts import *
SW.update(rim=('#f0eee7', .32, 0), belt=('#b3262a', .70, 0), cage=('#dfe3df', .45, 0), seat=('#191a1e', .80, 0), slat=('#16171a', .42, 0), calred=('#9a9da1', .35, .8), tailred=('#260809', .16, 0), amber=('#e07a14', .22, 0), lampdark=('#1a1b1e', .45, 0), interior=('#101113', .85, 0))
SIZE = B.SIZE = (D.RF, .1020, D.BF / 2); RB = B.RB = .2130
NS = 5; DISH = lambda r: -.052 + .014 * np.clip(1 - (np.asarray(r, float) / .172) ** 2, 0, 1); ARM = lambda r: -DISH(r)          # five spokes, deep behind the edge of the rim
def wheel(front):
    """In the frame of the wheel (axle x, outside +x): [(group, mesh, bone, glow)]. White, five broad spokes, the nuts in a deep hollow."""
    R, wt, wb = SIZE; f = wb * .955; out = [('tyre', tyre(), WH, 0)]
    out.append(('trim', turned([(.2120, f - .012), (.2175, f - .004), (.2180, f + .0025), (.2155, f + .0050), (.2100, f + .0035), (.2040, f - .003), (.1980, f - .013), (.1935, f - .022), (.1905, f - .024), (.1890, f - .026), (.1800, f - .046), (.1760, f - .052), (.1740, f - .058), (.1735, f - .075), (.1735, -wb * .80), (.2120, -wb * .85)], 64, 'rim'), WH, 0))
    a = lambda d: math.radians(d); hole = lambda i: outline([(r * math.sin(a(t + 72 * i)), r * math.cos(a(t + 72 * i))) for r, t in ((.0760, -7), (.1610, -24.5), (.1690, -12), (.1715, 0), (.1690, 12), (.1610, 24.5), (.0760, 7))], .010, .012)
    hub = np.stack([.0520 * np.sin(np.linspace(0, 2 * math.pi, 30, endpoint=False)), .0520 * np.cos(np.linspace(0, 2 * math.pi, 30, endpoint=False))], 1); rim_ = np.stack([.1760 * np.sin(np.linspace(0, 2 * math.pi, 60, endpoint=False)), .1760 * np.cos(np.linspace(0, 2 * math.pi, 60, endpoint=False))], 1)
    spider = plate(rim_, .020, lambda P: np.stack([f + DISH(np.hypot(P[:, 0], P[:, 1])) - .010, P[:, 1], P[:, 0]], 1), step=.030, edge=2, holes=[hole(i) for i in range(5)] + [hub]); spider.at = {}; out.append(('trim', dye(spider, 'rim'), SP, 0))
    rr = np.array([.062, .080, .100, .125, .150, .165, .172]); hw = np.array([.039, .036, .032, .030, .032, .038, .060]); v = lathe(np.stack([rr, f + DISH(rr) + .002], 1)[::-1], 34); v.at['uv'] = np.stack([np.interp(np.hypot(v.v[:, 1], v.v[:, 2]), rr, np.minimum(1, 5 * 2 * hw / (2 * math.pi * rr))), np.ones(len(v.v))], 1); out.append(('clear', v, WH, 0))
    h = f - .040; out.append(('trim', turned([(.0570, h - .003), (.0560, h + .0015), (.0530, h + .0020), (.0515, h), (.0490, h - .012), (.0470, h - .036), (.0455, h - .038), (.0455, h - .038), (.0215, h - .038), (.0205, h - .040), (.0205, h - .040), (.0200, h - .060)], 36, 'rim'), WH, 0)); out.append(('trim', turned([(.0205, h - .052), (0, h - .052)], 16, 'hole'), WH, 0)); out.append(('trim', turned([(.0110, h - .052), (.0110, h - .040), (.0095, h - .038), (0, h - .038)], 6, 'darkmetal'), WH, 0))
    nuts = [T4((h - .039, math.cos(t) * .0345, math.sin(t) * .0345)) for t in np.arange(5) * 2 * math.pi / 5 + .63]; out.append(('trim', dye(join([lathe([(.0088, 0), (.0088, .015), (.0074, .017), (.0074, .017), (0, .017)], 6, 'x').xf(M) for M in nuts]), 'darkmetal'), WH, 0))
    c_ = (.1965 * math.sin(.9), .1965 * math.cos(.9)); out.append(('trim', dye(sweep(np.array([(f - .030, c_[0], c_[1]), (f - .012, c_[0] * .965, c_[1] * .965)]), ring(.0042, 6)), 'hole'), SP, 0))          # valve
    ro = .158 if front else .150; x0, x1 = f - .150, f - .122; d = lathe([(.085, x0), (ro, x0), (ro, x0), (ro, x1), (ro, x1), (.085, x1), (.085, x1), (.085, x0)], 48); d.set('uv', trim.region('disc', np.stack([d.at['uv'][:, 0] * 6 % 1.0001, (np.hypot(d.v[:, 1], d.v[:, 2]) - .083) / (ro - .081)], 1))); out.append(('trim', d, WH, 1)); out.append(('trim', turned([(.088, x1 - .008), (.084, x1 + .004), (.076, x1 + .012), (.074, f - .095)], 30, 'darkmetal'), WH, 0))
    b = np.linspace(-.50, .50, 9) + (math.pi if front else 0); c = np.stack([np.full(9, (x0 + x1) / 2), np.sin(b) * .132, -np.cos(b) * .132], 1); out.append(('trim', dye(sweep(c, np.array([(-.034, -.027), (-.028, -.032), (.028, -.032), (.034, -.027), (.034, .022), (.028, .028), (-.028, .028), (-.034, .022)]), up=(1, 0, 0)), 'calred'), UP, 0))
    out.append(('trim', turned([(.1730, f - .175), (0, f - .178)], 30, 'interior'), UP, 0)); return out
def wheels():
    out = []
    for front in (True, False):
        for side in (0, 1):
            i = (0 if front else 2) + side; M = T4((D.TF / 2, D.RF, D.ZF if front else D.ZR))
            for g, m, b, gl in wheel(front):
                q = m.xf(M); q = q if side else q.mirror()
                if g == 'tyre' and not side: q.at['uv'] = q.at['uv'] * (-1, 1) + (1, 0)          # mirrored wheel: turn the texture round, so that the words read normally from outside
                out.append((g, q, b + i, gl and gl + i, False))
    return out
# ------------------------------------------------------------------ tools
def wires(out, place, fn, A, B_, da, db, off, r=.0016, name='grey', n=70, k_=5):
    """Two sets of wires over the places where fn(P) > 0."""
    for U, W, d, first in ((A, B_, da, False), (B_, A, db, True)):
        for u in np.arange(U[0] + d / 2, U[1], d):
            w = np.linspace(*W, n); P = place(w, np.full(n, u)) if first else place(np.full(n, u), w); i = np.nonzero(fn(P) > .0005)[0]
            for q in np.split(i, np.nonzero(np.diff(i) > 1)[0] + 1) if len(i) else []:
                if len(q) > 3: k = q[np.linspace(0, len(q) - 1, k_).astype(int)]; out.append(('thin', dye(sweep(P[k] + np.asarray(off, float), ring(r, 3)), name), 0, 0, True))
def rim(out, place, p, n, a=.006, b=.005, off=(0, 0, 0), step=.02, closed=True, both=True, k=.006):
    """Raised edge along an outline."""
    o = outline([tuple(q) for q in p], k, step) if closed else np.array(p, float); q = place(o[:, 0], o[:, 1]); q = np.r_[q, q[:1]] if closed else q; nn = normal(q); out.append(('trim', dye(sweep(q + np.asarray(off, float), superring(a, b, 8), up=nn.mean(0), caps=not closed), n), 0, 0, both))
def rod_(a, b, r0, r1, seg=8): a, b = np.array(a, float), np.array(b, float); return sweep(np.array([a, (a + b) / 2, b]), ring(1., seg), scale=np.array([r0, (r0 + r1) / 2, r1]))
def emblem(out, c, n, w, h):
    """A ring with a mountain."""
    M = frame(np.array(c, float) + np.array(n) * .002, y=(0, 1, 0), z=n) @ np.diag([w / .0405, h / .0405, 1, 1]); T = lambda k, m: out.append(('trim', dye(m.xf(M), k), 0, 0, False)); T('chrome', lathe([(.0405, 0), (.0405, .004), (.0380, .006), (.0345, .004), (.0340, 0)][::-1], 36, 'z')); T('gloss', lathe([(.0345, .0015), (0, .0030)], 30, 'z')); T('chrome', plate(outline([(-.029, -.014), (-.011, .013), (-.003, .002), (.006, .019), (.029, -.014), (.004, -.007)], .001, .01), .003, lambda P: np.stack([P[:, 0], P[:, 1], np.full(len(P), .004)], 1), step=.02, edge=1))
SIDE_D = np.array([.66, .10, -.74]); SIDE_D /= np.linalg.norm(SIDE_D)
def on_intake(u, y):
    """The slanting opening behind the door: u from its front edge (0) to its rear one (1)."""
    u, y = np.broadcast_arrays(np.asarray(u, float), np.asarray(y, float)); zf = np.interp(y, [.30, .78], [.530, .600]); zr = np.interp(y, [.30, .78], [.652, .682]); P = np.stack([.800 + .115 * u, y, zf + (zr - zf) * u], -1).reshape(-1, 3); return np.array(find(P, -SIDE_D, -.10, .10))
def openings(own):
    """What lies behind grilles, lamps and meshes."""
    out = []; T = lambda n, m, both=True, glow=0: out.append(('trim', dye(m, n), 0, glow, both)); bare = lambda m: (setattr(m, 'at', {}), setattr(m, 'fa', {}), m)[-1]; g = own.pop('grille'); rear = g.v[g.f].mean(1)[:, 2] > 0
    for m, d, back, side in ((g.pick(~rear), (0, 0, .055), 'hole', 'plastic'), (g.pick(rear), (0, 0, -.040), 'hole', 'plastic'), (own['intake'], (0, 0, .050), 'hole', 'plastic'), (own['vent'], (0, -.030, .008), 'hole', 'gloss'), (own['side'], (-.040, 0, .045), 'hole', 'plastic'), (own['louvre'], (-.018, -.012, 0), 'hole', 'plastic'), (own['corner'], (-.018, 0, -.036), 'hole', 'plastic'), (own['lens'], (0, 0, .036), 'chrome', 'chrome')): b, w = inset(m, d); T(back, b); T(side, w)
    c = bare(own['lens'].copy()); c.v = c.v + (0, 0, .004); c.set('uv', [0., 2.]); out.append(('clear', c, 0, 0, True)); c = bare(own['glass'].copy()); c.set('uv', [0., 0.]); out.append(('clear', c, 0, 0, True)); T('tailred', bare(own['tail'].copy()), True, 7)
    b = bare(own['blink'].copy()); b.v = b.v + b.n * .003; T('amber', b); T('amber', inset(own['blink'], own['blink'].n.mean(0) * .003)[1]); return out
LAMPS = ((.330, .717, -2.177), (.455, .516, -2.187), (.188, .523, -2.234)); R_L = .0960
def parts():
    out = []; put = lambda g, m, both=True, glow=0: out.append((g, m, 0, glow, both)); C = lambda m, both=True: put('carbon', m, both); T = lambda n, m, both=True, glow=0: put('trim', dye(m, n), both, glow); P_ = lambda n, m, both=True: put('paint:' + n, m, both)
    # ---- front: slats of the grille, its edge, emblem, bar under it, head lamps, mesh in the bumper
    for y in np.linspace(.602, .724, 9): x = np.linspace(0, .436, 7); T('slat', sweep(on_front(x, np.full(7, y)) + (0, 0, .010), superring(.0115, .0030, 8), up=(0, .9, .35)))
    for x in (.11, .22, .33, .432): y = np.linspace(.592, .731, 4); T('slat', sweep(on_front(np.full(4, x), y) + (0, 0, .022), superring(.006, .0025, 6), up=(0, 0, 1)))
    rim(out, on_front, [(0, .5885), (.436, .5885), (.436, .7305), (0, .735)], 'plastic', .0045, .0050, closed=False); emblem(out, on_front(0., .662)[0] - (0, 0, .004), (0, .05, -1), .050, .050)
    x = np.r_[np.linspace(0, .60, 9), .66, .695]; q = on_front(x, np.full(len(x), .573)); q = np.r_[q, [[.728, .573, -1.800], [.737, .573, -1.740]]]; q[:, 1] = .5575; P_('sun', sweep(q - (0, 0, .002), superring(.0115, .0105, 12, 4), up=(0, 1, 0)))
    rim(out, on_front, BD.LENS, 'gloss', .0055, .0060, k=.010, off=(0, 0, -.002))
    for x in np.linspace(.512, .648, 9): y = np.linspace(.612, .698, 4); T('grey', sweep(on_front(np.full(4, x), y) + (0, 0, .0055), ring(.0009, 3), up=(0, 0, 1)))
    T('lamp', lathe([(0, .012), (.014, .010), (.020, 0)][::-1], 14, 'z').xf(frame(on_front(.580, .655)[0] + (0, 0, .034), y=(0, 1, 0), z=(0, 0, -1))), True, 8)
    for y in np.linspace(.465, .520, 5): T('amber', sweep(on_front(np.linspace(.632, .722, 6), np.full(6, y)) + normal(on_front(np.linspace(.632, .722, 6), np.full(6, y))) * .0035, superring(.0012, .0040, 6), up=(0, 0, 1)))
    wires(out, on_front, BD.intake, (0, .400), (.455, .535), .0125, .0125, (0, 0, .006), .0011, 'plastic'); rim(out, on_front, [(0, .4615), (.392, .4615), (.392, .529), (0, .530)], 'plastic', .0030, .0030, closed=False); T('hole', lathe([(.0205, 0), (0, 0)], 20, 'z').xf(frame(on_front(.545, .492)[0] - (0, 0, .0008), y=(0, 1, 0), z=(0, 0, -1))))
    # ---- six lamps on a frame of tubes
    for x, y, z in LAMPS:
        M = frame((x, y, z), y=(0, 1, 0), z=(.02, .01, -1)); up_ = y > .6; r = R_L
        T('plastic', lathe([(r - .004, -.004), (r, -.008), (r + .001, -.030), (r - .002, -.040), (r - .012, -.060), (.055, -.098), (.040, -.108), (0, -.110)][::-1], 36, 'z').xf(M)); T('chrome' if up_ else 'plastic', lathe([(r + .0015, -.032), (r + .0020, -.006), (r - .001, .003), (r - .006, .004), (r - .0085, -.002)][::-1], 44, 'z').xf(M))
        t = np.linspace(.10, 1, 8); out.append(('trim', two(dye(lathe(np.stack([(r - .008) * t, (t * t - 1) * .058 - .004], 1), 32, 'z').xf(M), 'chrome')), 0, 0, True)); T('lamp', lathe([(0, -.020), (.016, -.022), (.030, -.031), (.036, -.050)][::-1], 18, 'z').xf(M), True, 8); T('lampdark', lathe([(0, -.0165), (.0105, -.0175), (.0120, -.026)][::-1], 12, 'z').xf(M))
        c = lathe(np.stack([(r - .008) * np.linspace(1, 0, 6), .0085 * (1 - np.linspace(1, 0, 6) ** 2) - .001], 1), 32, 'z').xf(M); c.at = {}; c.set('uv', [0., 2.]); put('clear', c)
        for u in np.linspace(-.84, .84, 15): w = math.sqrt(1 - u * u) * (r - .010); T('grey', sweep((M @ np.stack([np.full(4, u * (r - .010)), np.linspace(-w, w, 4), np.full(4, -.0015), np.ones(4)]))[:3].T, ring(.0007, 3), up=(0, 0, 1)))
        T('plastic', slab([(-.018, r - .006), (.018, r - .006), (.018, r + .006), (-.018, r + .006)], .020, lambda P: np.stack([P[:, 0], P[:, 1], np.full(len(P), -.014)], 1), .003, .03).xf(M)); yb = y - r - .004
        if not up_:          # foot: bracket, bolt, plate on the spoiler
            zs = np.arange(z + .044, z + .30, .01); gs = on_top(np.full(len(zs), x), zs)[:, 1]; i = min(int(np.argmax(gs < yb - .01)) + 3, len(zs) - 1); zg, g = float(zs[i]), float(gs[i]); T('steel', sweep(np.array([(x - .030, y - .055, z + .060), (x - .030, yb - .006, z + .044), (x + .030, yb - .006, z + .044), (x + .030, y - .055, z + .060)]), superring(.014, .0018, 8, 6), up=(0, 0, 1))); T('steel', rod_((x, g - .004, zg), (x, yb + .002, z + .044), .0055, .0055)); T('steel', lathe([(.0115, 0), (.0115, .009), (0, .010)], 6, 'y').xf(T4((x, yb - .018, z + .044)))); T('steel', lathe([(.020, 0), (.020, .004), (0, .005)], 14, 'y').xf(T4((x, g, zg))))
    T('plastic', sweep(np.array([(0, .610, -2.060), (.16, .610, -2.058), (.30, .612, -2.050), (.345, .600, -2.040)]), ring(.010, 8))); T('plastic', rod_((.330, .600, -2.050), (.330, .700, -2.075), .009, .009)); T('plastic', rod_((.300, .612, -2.050), (.300, .480, -1.990), .008, .008))
    # ---- bonnet: meshes, slots on the right, pins
    wires(out, on_top, BD.vent, (.03, .51), (-1.80, -.78), .0125, .0125, (0, -.004, 0), .0011, 'grey', 260, 4)
    for i in range(7):          # only on the right, where the turbo sits
        x0, z0 = .400 + .0235 * i, -1.235 - .066 * i; o = [(x0 - .050, z0 + .050), (x0 + .060, z0 - .052), (x0 + .060, z0 - .036), (x0 - .050, z0 + .068)]; T('hole', slab(o, .0025, lambda P: on_top(P[:, 0], P[:, 1]) + (0, .0006, 0), .003, .03), False); e = np.array([o[0], o[1]]); t = np.linspace(0, 1, 6)[:, None]; w = e[0] + (e[1] - e[0]) * t; P_('snow', sweep(on_top(w[:, 0], w[:, 1]) + (0, .002, 0), superring(.0035, .0030, 8), up=(0, 1, 0)), False)
    c = on_top(.585, -1.735)[0]; n = normal(c)[0]; M = frame(c, x=(.35, 0, 1), y=n) @ T4(rx=-math.pi / 2); T('steel', plate(superring(.030, .017, 20, 2.4), .003, lambda P: np.stack([P[:, 0], P[:, 1], np.full(len(P), .002)], 1), step=.03, edge=1).xf(M)); T('steel', lathe([(.008, 0), (.008, .016), (0, .018)], 10, 'z').xf(frame(c, x=(1, 0, .2), z=n))); w = np.linspace(0, 2 * math.pi, 22); T('chrome', sweep((M @ np.stack([.030 * np.cos(w) + .010, .013 * np.sin(w), .0105 + 0 * w, np.ones(22)]))[:3].T, ring(.0022, 6), up=n, caps=False))
    P_('snow', plate(outline([(.700, .840), (.742, .878), (.800, .790), (.815, .758)], .006, .02), .006, lambda P: np.stack([P[:, 0], P[:, 1], -.895 - .9 * (P[:, 1] - .84)], 1), step=.04, edge=2)); T('hole', plate(outline([(.716, .838), (.742, .862), (.790, .785), (.800, .766)], .004, .02), .003, lambda P: np.stack([P[:, 0], P[:, 1], -.882 - .9 * (P[:, 1] - .84)], 1), step=.04, edge=1))          # small scoop on the shoulder of the wing
    # ---- screws along lip and carbon band
    for x in (.05, .15, .25, .35, .45, .55, .65, .73): p = on_front(x, .240)[0]; T('screw', lathe([(.0052, 0), (.0042, .0022), (0, .0026)], 8, 'z').xf(frame(p, y=(0, 1, 0), z=normal(p)[0])))
    for z in np.arange(-2.00, -1.50, .10): p = on_side(z, .240)[0]; T('screw', lathe([(.0052, 0), (.0042, .0022), (0, .0026)], 8, 'z').xf(frame(p, y=(0, 1, 0), z=normal(p)[0])))
    for z in np.r_[np.arange(-1.96, -1.45, .075), np.arange(-1.38, -.86, .115)]:
        for e in (.012, .052 + .030 * (z < -1.5)): p = on_side(z, BD._lo(z) + e)[0]; T('screw', lathe([(.0036, 0), (.0030, .0014), (0, .0017)], 7, 'z').xf(frame(p, y=(0, 1, 0), z=normal(p)[0])))
    # ---- opening behind the door: mesh of plastic, three bars
    _f = lambda P: BD._sd(np.stack([P[:, 2], P[:, 1]], 1)) + .004
    wires(out, on_intake, _f, (-.05, 1.05), (.28, .78), .095, .0105, (-.003, 0, .003), .0017, 'plastic', 60, 3)
    for y in (.455, .610): q = on_intake(np.linspace(.02, .98, 5), np.full(5, y)); T('plastic', sweep(q, superring(.0060, .0045, 8), up=SIDE_D))
    for u in (.03, .97): q = on_intake(np.full(7, u), np.linspace(.335, .768, 7) if u < .5 else np.linspace(.300, .738, 7)); T('plastic', sweep(q, superring(.0055, .0060, 8), up=SIDE_D))
    # ---- shelf: strip of louvres
    for z in np.arange(1.365, 1.885, .0262): y0 = np.interp(z, [1.345, 1.888], [.890, .874]); q = on_side(np.full(2, z), np.array([y0 + .001, y0 + .025])); q = np.r_[q[:1], q.mean(0, keepdims=True), q[1:]]; P_('snow', sweep(q - (.001, 0, 0), superring(.0040, .0030, 6), up=(1, 0, 0)))
    for e in (.0090, .0180): z = np.linspace(1.346, 1.887, 9); q = on_side(z, np.interp(z, [1.345, 1.888], [.890, .874]) + e); P_('snow', sweep(q - (.0005, 0, 0), superring(.0016, .0030, 6), up=(1, 0, 0)))
    # ---- windows: gutter, sliding panes, wipers, clips of the windscreen
    w = np.array([(-.548, .905), (-.300, 1.108), (-.072, 1.285), (-.030, 1.297), (.30, 1.300), (.62, 1.300), (.880, 1.297), (.925, 1.280), (1.10, 1.090), (1.272, .905)]); q = np.concatenate([np.linspace(a, b, 7)[:-1] for a, b in zip(w[:-1], w[1:])] + [w[-1:]]); x = .731 - S.LEAN * (q[:, 1] - S.BELT); T('gloss', sweep(np.stack([x + .0035, q[:, 1], q[:, 0]], 1), superring(.0075, .0050, 8), up=(.914, .405, 0)))
    g = lambda z, y: on_side(z, y) + (.0045, 0, 0); za, zb, ya, yb = -.180, .262, .962, 1.142; sl = lambda z: -.030 * (z - za) / (zb - za)
    for y in (ya, yb): z = np.linspace(za, zb, 7); T('white', sweep(g(z, y + sl(z)), superring(.0085, .0030, 8), up=(1, .4, 0)))
    for z in (za, za + .200, zb): y = np.linspace(ya, yb, 5) + sl(z); T('white', sweep(g(np.full(5, z), y), superring(.0085, .0030, 8), up=(1, .4, 0)))
    for a, b, p in (((-.500, .050), (.045, .024), (-.520, -.655)), ((.000, .050), (.560, .030), (.060, -.700))):          # left-hand drive: both blades point to the right
        x = np.linspace(a[0], b[0], 9); foot = np.interp(np.abs(x), [0, .35, .68], [-.652, -.628, -.548]); q = on_top(x, foot + np.linspace(a[1], b[1], 9) + .020 * np.sin(np.linspace(0, math.pi, 9))); T('interior', sweep(q + (0, .009, -.004), superring(.0035, .0080, 8), up=(0, 1, -.6)), False); c = on_top(p[0], p[1])[0]; m = smooth_path(np.array([c + (0, .010, 0), (c + q[4]) / 2 + (0, .030, -.006), q[4] + (0, .020, -.008), q[6] + (0, .018, -.008)]), 9); T('interior', sweep(m, superring(.0065, .0045, 8), up=(0, 1, 0)), False); T('interior', lathe([(.016, -.004), (.016, .010), (.010, .018), (0, .019)], 14, 'y').xf(T4(c)), False)
    for x, z in ((.25, -.096), (.46, -.078)): c = on_top(x, z)[0]; T('steel', slab([(-.012, -.016), (.012, -.016), (.012, .016), (-.012, .016)], .004, lambda P: on_top(c[0] + P[:, 0], c[2] + P[:, 1]) + (0, .0035, 0), .003, .02))
    # ---- mirrors: black cones
    ax = np.array([(.742, .925, -.495), (.768, .936, -.445), (.795, .947, -.385), (.812, .955, -.330), (.820, .958, -.288), (.821, .958, -.276)]); T('gloss', sweep(ax, superring(1, .86, 22, 2.3), up=(0, 1, 0), scale=np.array([.016, .027, .044, .055, .059, .0565]))); T('mirror', slab([tuple(p) for p in superring(.0525, .0445, 22, 2.3) + (.821, .958)], .002, facing(-.2735), .001, .4)); T('gloss', slab([(-.560, .890), (-.420, .890), (-.455, .940), (-.505, .940)], .012, lambda P: on_side(P[:, 0], P[:, 1]) + (.006, 0, 0), .012, .04))
    # ---- lock and recess of the door
    c = on_side(.505, .690)[0]; n = normal(c)[0]; T('steel', lathe([(.0095, 0), (.0095, .002), (0, .0030)], 14, 'z').xf(frame(c, y=(0, 1, 0), z=n))); T('hole', slab([(.478, .640), (.552, .640), (.552, .668), (.478, .668)], .002, lambda P: on_side(P[:, 0], P[:, 1]) + (.0008, 0, 0), .008, .02))
    # ---- roof: aerial; pillar on the right: cover with a round vent
    c = on_top(0., .720)[0]; T('white', lathe([(.020, -.004), (.019, .010), (.011, .020), (.008, .060), (.0045, .066), (.0030, .072)], 16, 'y').xf(T4(c)), False); T('gloss', rod_(c + (0, .060, 0), c + (0, .440, .150), .0030, .0011, 6), False)
    hx = [(1.387, 1.156), (1.171, 1.165), (1.124, 1.118), (1.277, .962), (1.530, .955), (1.565, 1.057)]; o = outline(hx, .030, .03); q = on_side(o[:, 0], o[:, 1]); q = np.r_[q, q[:1]]; T('hole', sweep(q + (.0004, 0, 0), superring(.0016, .0012, 6), up=normal(q).mean(0), caps=False), False)
    for z, y in [(lerp(a[0], 1.345, .11), lerp(a[1], 1.060, .11)) for a in hx] + [(1.29, 1.150), (1.400, .970), (1.195, 1.052)]: p = on_side(z, y)[0]; T('steel', lathe([(.0060, 0), (.0050, .0025), (0, .0032)], 8, 'z').xf(frame(p, y=(0, 1, 0), z=normal(p)[0])), False)
    c = on_side(1.225, 1.104)[0]; n = normal(c)[0]; M = frame(c, y=(0, 1, 0), z=n); T('grey', lathe([(.040, 0), (.038, .005), (.029, .006), (.026, .001)][::-1], 26, 'z').xf(M), False); T('hole', lathe([(.027, .0015), (0, .0015)][::-1], 20, 'z').xf(M), False); T('grey', slab([(-.024, -.005), (.024, -.005), (.024, .005), (-.024, .005)], .003, lambda P: np.stack([P[:, 0], P[:, 1], np.full(len(P), .0035)], 1), .003, .03).xf(M), False)
    # ---- tail: slats, edges, meshes on the corners, border of the perforated plate
    for y in np.linspace(.640, .813, 8): x = np.linspace(.018, .552, 9); T('slat', sweep(on_back(x, np.full(9, y) + .0025 * np.sin(np.linspace(0, 5 * math.pi, 9))) - (0, 0, .008), superring(.0095, .0045, 8), up=(0, .9, .45)))
    for x in (.105, .195, .285, .375, .465): y = np.linspace(.624, .829, 4); T('slat', sweep(on_back(np.full(4, x), y) - (0, 0, .018), superring(.006, .003, 6), up=(0, 0, 1)))
    rim(out, on_back, BD.DUCT, 'plastic', .0062, .0062, k=.034, step=.014, off=(0, 0, .001)); rim(out, on_back, BD.LAMP, 'gloss', .0042, .0035, k=.008)
    for a, b in (((.600, .725), (.765, .725)), ((.692, .623), (.680, .838))): t = np.linspace(0, 1, 6); q = on_back(lerp(a[0], b[0], t), lerp(a[1], b[1], t)); T('gloss', sweep(q + (0, 0, .0006), superring(.0028, .0016, 6), up=(0, 0, 1)))
    wires(out, on_back, lambda P: BD.corner(P), (.785, .852), (.370, .795), .0105, .0120, (0, 0, -.004), .0015, 'plastic', 120, 4); rim(out, on_back, BD.CORNER, 'plastic', .0060, .0055, k=.010, off=(.001, 0, .001))
    # ---- plate behind the boot lid, fins, wing, black end plates
    pz = lambda y: np.interp(y, [.900, .930, 1.120, 1.180], [1.964, 1.956, 1.886, 1.858]); P_('snow', slab([(-.648, .914), (.648, .914), (.632, 1.120), (.630, 1.176), (-.630, 1.176), (-.632, 1.120)], .010, lambda P: np.stack([P[:, 0], P[:, 1], pz(P[:, 1])], 1), .004, .05), False)
    for x in (.645,): P_('snow', slab([(.925, -.004), (1.16, -.004), (1.16, .010), (.925, .018)], .004, lambda P: np.stack([np.full(len(P), x), P[:, 0], pz(P[:, 0]) + P[:, 1]], 1), .002, .06))
    fx = lambda y: .686 - .058 * np.clip((y - .922) / .17, 0, 1) ** .8; P_('snow', slab([(.914, 1.955), (.985, 2.004), (1.083, 2.056), (1.200, 2.064), (1.312, 2.053), (1.255, 2.000), (1.205, 1.930), (1.190, 1.800), (1.197, 1.680), (1.175, 1.605), (1.135, 1.566), (1.075, 1.555), (1.000, 1.720)], .012, lambda P: np.stack([fx(P[:, 0]), P[:, 0], P[:, 1]], 1), .010, .035)); P_('snow', sweep(np.array([(.690, .914, 1.950), (.690, .990, 1.760), (.644, 1.075, 1.570)]), superring(.010, .006, 8), up=(0, 1, 0)))
    W = .778; up_ = smooth_path(np.array([(1.214, 1.640), (1.208, 1.700), (1.200, 1.780), (1.203, 1.870), (1.226, 1.950), (1.268, 2.008), (1.322, 2.050)]), 15); lo = smooth_path(np.array([(1.318, 2.056), (1.252, 2.016), (1.204, 1.955), (1.176, 1.870), (1.170, 1.780), (1.184, 1.700), (1.200, 1.646), (1.207, 1.636)]), 15); sec = np.r_[up_, lo]; P_('snow', loft([np.stack([np.full(len(sec), x), sec[:, 0], sec[:, 1]], 1) for x in np.linspace(-W, W, 13)], capbulge=0), False); T('grey', sweep(np.array([(x, 1.2545, 2.0190) for x in np.linspace(-W, W, 9)]), superring(.0014, .0014, 6), up=(0, 1, 0)), False)
    C(slab([(1.187, 1.648), (1.222, 1.662), (1.245, 1.710), (1.257, 1.790), (1.259, 1.880), (1.272, 1.945), (1.293, 1.995), (1.326, 2.027), (1.338, 2.060), (1.292, 2.064), (1.240, 2.045), (1.190, 1.995), (1.152, 1.925), (1.128, 1.840), (1.123, 1.780), (1.137, 1.708), (1.162, 1.661)], .006, lambda P: np.stack([np.full(len(P), W + .004), P[:, 0], P[:, 1]], 1), .006, .035))
    for y, z in ((1.196, 1.690), (1.188, 1.775), (1.187, 1.850), (1.200, 1.915), (1.228, 1.975), (1.268, 2.020)): T('screw', lathe([(.0075, 0), (.0070, .0040), (0, .0055)], 8, 'x').xf(T4((W + .007, y, z))))
    for x in (-.60, .60): T('steel', slab([(x - .030, .924), (x + .030, .924), (x + .030, .944), (x - .030, .944)], .010, lambda P: np.stack([P[:, 0], P[:, 1], pz(P[:, 1]) + .012], 1), .004, .05), False)
    P_('snow', slab([(-.472, .976), (.012, .976), (.012, 1.084), (-.472, 1.084)], .005, lambda P: np.stack([P[:, 0], P[:, 1], pz(P[:, 1]) + .011], 1), .010, .06), False)          # number plate
    # ---- below: floor, tank, exhaust, hook, mud flaps, skid plate
    T('interior', slab([(0, -1.60), (.50, -1.60), (.50, -.72), (.80, -.72), (.80, .74), (.50, .74), (.50, 1.86), (0, 1.86)], .012, flat(lambda P: .182 + .125 * np.clip((P[:, 1] - 1.42) / .42, 0, 1)), .01, .20)); T('grey', slab([(0, -2.02), (.40, -2.00), (.45, -1.60), (.45, -1.44), (0, -1.44)], .008, flat(lambda P: .168 + .045 * np.clip((-1.65 - P[:, 1]) / .35, 0, 1)), .02, .12))
    for x0, x1, y0 in ((-.60, -.04, .235), (.40, .66, .262)): T('grey', geo_box(x1 - x0, .11, .34, .035).xf(T4(((x0 + x1) / 2, y0 + .055, 1.735))), False)
    d = np.array([.03, .005, 1.]); d /= np.linalg.norm(d); M = frame((.235, .232, 1.560), y=(0, 1, 0), z=d); T('titanium', lathe([(.0330, 0), (.0340, .12), (.0440, .19), (.0455, .42), (.0440, .423), (.0425, .42), (.0425, .25)], 28, 'z').xf(M), False); T('hole', lathe([(.0426, .28), (0, .28)], 20, 'z').xf(M), False); T('titanium', lathe([(0, -.20), (.060, -.19), (.068, -.15), (.068, .02), (.055, .05), (.033, .06)][::-1], 22, 'z').xf(M @ np.diag([1.3, .8, 1, 1])), False)
    w = np.linspace(0, 2 * math.pi, 20); T('red', sweep(np.stack([-.330 + .030 * np.cos(w), np.full(20, .292), 1.960 + .024 * np.sin(w)], 1), ring(.0055, 8), up=(0, 1, 0), caps=False), False)
    for z, y1, x0, x1, l in ((-.690, .225, .640, .880, .10), (1.535, .285, .620, .865, .10)): P_('sun', slab([(x0, .070), (x1, .070), (x1, y1), (x0, y1)], .006, lambda P: np.stack([P[:, 0], P[:, 1], z + .8 * l * np.clip((y1 - P[:, 1]) / (y1 - .07), 0, 1) ** 1.4], 1), .018, .06))
    return out + [(g, m, 0, gl, b) for g, m, gl, b in cabin()]
import geo; geo_box = lambda a, b, c, r: geo.box(a, b, c, r, 3)
# ------------------------------------------------------------------ inside: what one sees through the windows
def cabin():
    out = []; T = lambda n, m, both=True: out.append(('trim', dye(m, n), 0, both)); tu = lambda *p, r=.019, k=14, both=True, n='cage': T(n, sweep(smooth_path(np.array(p, float), k) if len(p) > 2 else np.array(p, float), ring(r, 9)), both)
    T('interior', slab([(0, -.62), (.49, -.62), (.49, -.60), (.72, -.60), (.72, .70), (.49, .70), (.49, 1.45), (0, 1.45)], .02, flat(.262), .01, .4)); T('interior', slab([(0, .262), (.70, .262), (.70, .80), (.64, .880), (.50, .915), (0, .945)], .01, facing(-.602), .01, .4)); T('interior', slab([(0, .262), (.49, .262), (.49, .72), (.64, .74), (.64, .84), (0, .84)], .02, facing(.90), .01, .4)); T('interior', slab([(0, .88), (.60, .88), (.56, 1.48), (0, 1.52)], .015, flat(lambda P: .84 + .0 * P[:, 1]), .01, .3))
    d = np.array([(-.600, .880), (-.540, .902), (-.445, .880), (-.392, .846), (-.397, .762), (-.490, .706), (-.590, .690)]); o = outline([tuple(p) for p in d], .025, .05); T('plastic', loft([np.stack([np.full(len(o), x), o[:, 1] - .03 * (x / .7) ** 2, o[:, 0] + .05 * (x / .7) ** 2], 1) for x in np.linspace(-.655, .655, 7)], capbulge=0), False); T('plastic', slab([(-.13, .28), (.13, .28), (.11, .76), (-.11, .76)], .09, lambda P: np.stack([P[:, 0], P[:, 1], -.450 + .5 * np.maximum(.545 - P[:, 1], 0)], 1), .02, .1), False)
    for x in (.33,):          # the other seat; driver, wheel and levers come from inside.py
        st = []; dz = .110; dy = .025
        for t, w, dp in ((0, .15, .05), (.18, .22, .10), (.40, .235, .12), (.58, .245, .14), (.72, .225, .12), (.84, .165, .09), (.95, .155, .10), (1., .12, .07)): c = np.array([x, .36 + dy + .74 * t, .16 + dz + .24 * t ** 1.2]); u = np.linspace(-1, 1, 13); q = np.stack([c[0] + u * w, np.full(13, c[1]), c[2] - dp * np.abs(u) ** 3.2], 1); st.append(np.r_[q, (q + (0, 0, .035))[::-1]])
        T('seat', loft(st, capbulge=0), False); st = []
        for t, w, dp in ((0, .23, .07), (.5, .235, .10), (1., .21, .08)): u = np.linspace(-1, 1, 13); z = .20 + dz - .46 * t; q = np.stack([x + u * w, .40 + dy + .055 * t + dp * np.abs(u) ** 3.2, np.full(13, z)], 1); st.append(np.r_[q, (q - (0, .04, 0))[::-1]])
        T('seat', loft(st, capbulge=0), False)
        for s in (-.07, .07): p = np.array([(x + s, .965 + dy, .345 + dz), (x + s * .95, .90 + dy, .290 + dz), (x + s * .8, .72 + dy, .225 + dz), (x + s * .5, .50 + dy, .100 + dz)]); T('belt', sweep(smooth_path(p, 10), superring(.024, .003, 6), up=(0, .4, -1)), False)
    # cage: main hoop, front legs along the posts, roof cross, door cross, stays to the rear
    hoop = [(.645, .27, .50), (.650, .66, .50), (.632, .90, .505), (.570, 1.09, .51), (.500, 1.215, .515), (.36, 1.268, .515), (0, 1.278, .515)]; tu(*hoop, k=22); tu((.485, 1.225, .50), (.495, 1.222, .20), (.490, 1.205, .03), (.535, 1.06, -.19), (.610, .87, -.44), (.640, .62, -.50), (.645, .28, -.50), k=26); tu((0, 1.235, -.015), (.30, 1.230, -.005), (.480, 1.205, .025))
    tu((.48, 1.222, .50), (-.46, 1.222, .07), both=True, r=.016); tu((.645, .32, .50), (.625, .76, -.47), r=.016); tu((.650, .76, .50), (.640, .34, -.47), r=.016); tu((.50, 1.215, .52), (.485, 1.10, .92), (.50, .86, 1.36), r=.019); tu((.625, .88, .51), (-.49, .32, .51), r=.016, both=True); tu((.470, 1.12, .90), (-.48, .87, 1.33), r=.016)
    for x, y0, n in ((-.335, .30, -.17), (-.275, .30, -.17)): T('darkmetal', slab([(x - .024, y0), (x + .024, y0), (x + .018, y0 + .10), (x - .018, y0 + .10)], .008, facing(n), .01, .1), False)
    return out
# ------------------------------------------------------------------ the coarse car of the ghost
def coarse_wheel():
    f = SIZE[2] * .955; r = np.array([.05, .11, .172]); W = [(tyre(20, 1), 'tyre'), (lathe([(.2180, f - .004), (.2160, f + .005), (.2040, f - .003), (.1900, f - .025), (.1740, f - .056)], 20), 'rim'), (lathe([(.1740, f - .075), (0, f - .075)], 18), 'dark'), (lathe([(.060, f - .040), (.046, f - .078), (0, f - .078)], 10), 'rim')]
    for i in range(5): a = 2 * math.pi * i / 5; P = np.stack([f + DISH(r), np.cos(a) * r, np.sin(a) * r], 1); t = np.stack([0 * r, -np.sin(a) + 0 * r, np.cos(a) + 0 * r], 1) * np.array([.036, .030, .040])[:, None]; W.append((grid(np.stack([P - t, P + t])), 'rim'))
    return W
def coarse(q, b, out, col):
    """q(outline, colour, place, thickness, both), b(box), out.append((mesh, bone, both)): see tools/rally/bake.py"""
    q([(0, -2.0), (.45, -1.98), (.45, -1.45), (0, -1.45)], 'dark', flat(.185), .010); q([(0, -1.45), (.50, -1.45), (.50, -.72), (.80, -.72), (.80, .74), (.50, .74), (.50, 1.85), (0, 1.85)], 'dark', flat(lambda P: .182 + .125 * np.clip((P[:, 1] - 1.42) / .42, 0, 1)), .012); b(-.60, -.04, .24, .34, 1.58, 1.90, 'steel', False); pz = lambda y: np.interp(y, [.900, .930, 1.120, 1.180], [1.964, 1.956, 1.886, 1.858])
    for x, y, z in LAMPS: out.append((col(lathe([(.097, -.040), (.097, 0), (.088, .002)], 12, 'z').xf(frame((x, y, z), y=(0, 1, 0), z=(0, 0, -1))), 'black'), 0, True)); out.append((col(lathe([(.090, .001), (0, .007)], 12, 'z').xf(frame((x, y, z), y=(0, 1, 0), z=(0, 0, -1))), 'lens'), 0, True)); out.append((col(lathe([(0, -.110), (.050, -.100), (.097, -.040)][::-1], 10, 'z').xf(frame((x, y, z), y=(0, 1, 0), z=(0, 0, -1))), 'black'), 0, True))
    q([(-.648, .914), (.648, .914), (.630, 1.176), (-.630, 1.176)], 'snow', lambda P: np.stack([P[:, 0], P[:, 1], pz(P[:, 1])], 1), .010, False); q([(.914, 1.955), (1.083, 2.056), (1.312, 2.053), (1.205, 1.930), (1.195, 1.680), (1.135, 1.566), (1.075, 1.555)], 'snow', lambda P: np.stack([.686 - .058 * np.clip((P[:, 0] - .922) / .17, 0, 1), P[:, 0], P[:, 1]], 1), .012)
    sec = np.array([(1.214, 1.640), (1.200, 1.780), (1.226, 1.950), (1.322, 2.050), (1.318, 2.056), (1.204, 1.955), (1.170, 1.780), (1.200, 1.646)]); out.append((col(loft([np.stack([np.full(8, x), sec[:, 0], sec[:, 1]], 1) for x in (-.778, 0, .778)], capbulge=0), 'snow'), 0, False)); q([(1.187, 1.648), (1.245, 1.710), (1.259, 1.880), (1.338, 2.060), (1.240, 2.045), (1.123, 1.800)], 'strip', lambda P: np.stack([np.full(len(P), .782), P[:, 0], P[:, 1]], 1), .006); q([(-.472, .976), (.012, .976), (.012, 1.084), (-.472, 1.084)], 'inner', lambda P: np.stack([P[:, 0], P[:, 1], pz(P[:, 1]) + .011], 1), .005, False)
    b(.765, .875, .905, 1.005, -.36, -.275, 'black'); b(.735, .79, .895, .945, -.52, -.36, 'black'); q([(.64, .07), (.88, .07), (.88, .225), (.64, .225)], 'sun', lambda P: np.stack([P[:, 0], P[:, 1], -.690 + .5 * (.225 - P[:, 1])], 1), .006); q([(.62, .07), (.865, .07), (.865, .285), (.62, .285)], 'sun', lambda P: np.stack([P[:, 0], P[:, 1], 1.535 + .4 * (.285 - P[:, 1])], 1), .006); out.append((col(lathe([(.044, 0), (.0455, .24), (.040, .24), (.040, .06)], 9, 'z').xf(T4((.240, .233, 1.745))), 'steel'), 0, False))
