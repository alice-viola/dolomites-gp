"""Everything of the two cars that is not skin. Wheels, tyres, seats, cage and the tools for plates and blades come from the smaller car (tools/rally/parts.py), which here finds the body and the sizes of this folder."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]; sys.path += [os.path.normpath(os.path.join(HERE, p)) for p in ('../rally', '../car')]
import dims as D, shape as S, body as BD          # of this folder, before parts.py asks for them
import parts as B
from parts import *
HY = D.HY
SW.update(dict(rim=('#34373c', .38, .55), belt=('#d3281f', .70, 0), cage=('#c3c7c9', .45, .1), seat=('#15171f', .80, 0), slat=('#1b1d20', .45, .2), calred=('#9a9da1', .35, .8)) if HY else dict(rim=('#4a4d52', .40, .55), belt=('#16181c', .70, 0), cage=('#a9adb1', .45, .1), seat=('#17181b', .80, 0), slat=('#1b1d20', .45, .2), calred=('#9a9da1', .35, .8)))
NS = 15 if HY else 12; SPOKE = (.0125, .0098, .0078, .0068, .0070, .0086, .0125, .0190) if HY else (.0220, .0268, .0335, .0250, .0195, .0220, .0340, .0640)      # thin spokes, or a disc with long holes
wheels = lambda: B.wheels(n=NS, w=SPOKE)
NP = lambda x: np.interp(x, np.arange(1, 202) * .005 - .005, S.ROWS['nP'][1:202])       # plan of the nose
def poly2(p, n=40): p = np.array(p, float); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))] / np.linalg.norm(np.diff(p, axis=0), axis=1).sum(); return lambda t: np.stack([np.interp(t, l, p[:, 0]), np.interp(t, l, p[:, 1])], -1)
def wires(out, place, fn, A, B_, da, db, off, r=.0016, name='grey', n=70):
    """Two sets of wires over the places where fn(P) > 0."""
    for U, W, d, sw_ in ((A, B_, da, False), (B_, A, db, True)):
        for u in np.arange(U[0] + d / 2, U[1], d):
            w = np.linspace(*W, n); P = place(w, np.full(n, u)) if sw_ is False else place(np.full(n, u), w); ok = fn(P) > .002; i = np.nonzero(ok)[0]
            for q in np.split(i, np.nonzero(np.diff(i) > 1)[0] + 1) if len(i) else []:
                if len(q) > 3: k = q[np.linspace(0, len(q) - 1, 5).astype(int)]; out.append(('thin', dye(sweep(P[k] + np.asarray(off, float), ring(r, 3)), name), 0, 0, True))
def rim(out, place, p, r, n, a=.006, b=.005, off=(0, 0, 0), step=.02, closed=True, both=True, k=.006):
    """Raised edge along an outline."""
    o = outline([tuple(q) for q in p], k, step) if closed else np.array(p, float); q = place(o[:, 0], o[:, 1]); q = np.r_[q, q[:1]] if closed else q; nn = normal(q); out.append(('trim', dye(sweep(q + np.asarray(off, float), superring(a, b, 8), up=nn.mean(0), caps=not closed), n), 0, 0, both))
def openings(own):
    out = []; T = lambda n, m, both=True, glow=0: out.append(('trim', dye(m, n), 0, glow, both)); bare = lambda m: (setattr(m, 'at', {}), setattr(m, 'fa', {}), m)[-1]
    for k, d, back, wall_ in (('lens', (-.016, 0, .055), 'lampdark' if not HY else 'gloss', 'gloss'), ('vent', (0, -.032, .010), 'hole', 'gloss'), ('intake', (0, 0, .060), 'hole', 'plastic')): b, w = inset(own[k], d); T(back, b); T(wall_, w)
    for k, d in (('grille', (0, 0, .055)), ('duct', (0, 0, -.060))):
        m = own[k]
        if not HY and k == 'duct':          # the silver car has one on the flank as well
            s = m.v[m.f].mean(1)[:, 2] < 1.4; a, c = m.pick(s), m.pick(~s); b, w = inset(a, (-.018, 0, 0)); T('grey', b); T('plastic', w); m = c
        b, w = inset(m, d); T('plastic', w)
        if k == 'grille' or not HY: x1, y0, y1 = b.v[:, 0].max(), b.v[:, 1].min(), b.v[:, 1].max(); b.set('uv', trim.region('rad', np.stack([np.clip(b.v[:, 0] / x1, 0, 1), (b.v[:, 1] - y0) / (y1 - y0)], 1))); out.append(('trim', b, 0, 0, True))
        else: T('hole', b)
    for k, v in (('lens', 2.), ('glass', 0.), ('rev', 2.)): c = bare(own[k].copy()); c.v = c.v + c.n * (.0005 if v else 0); c.set('uv', [0., v]); out.append(('clear', c, 0, 0, True))
    T('tailred', bare(own['tail'].copy()), True, 7); b, w = inset(own['rev'], (-.010, 0, -.022)); T('grey' if HY else 'lampdark', b); T('chrome', w); return out
def lamps(out):
    """Three modules of light behind the cover and a bright line along its edge."""
    T = lambda n, m, both=True, glow=0: out.append(('trim', dye(m, n), 0, glow, both)); L = BD.LENS; U, W = (poly2(L[:4]), poly2([L[9], L[8], L[7], L[6], L[5]])) if HY else (poly2(L[:4]), poly2([L[9], L[8], L[7], L[6], L[5]])); dr = np.array([.30, .12, -.94]); dr /= np.linalg.norm(dr)
    def at_(u, v, d): a, b = U(u), W(u); q = a + (b - a) * np.asarray(v)[..., None]; return on_front(q[..., 0], q[..., 1]) - dr * np.broadcast_to(np.asarray(d, float), q.shape[:-1])[..., None]
    for a, b in ((.10, .31), (.36, .57), (.62, .80)):
        g = [at_(np.linspace(a, b, 7), np.full(7, v), .020 + .020 * math.sin(math.pi * v) * np.sin(np.linspace(0, math.pi, 7)) ** .6) for v in np.linspace(.26, .90, 6)]; put = grid(np.array(g)); out.append(('trim', two(dye(put, 'chrome' if not HY else 'lampdark')), 0, 0, True))
        for i in range(2): c = lerp(a, b, .30 + .40 * i); p = at_(np.array([c]), np.array([.58]), .024)[0]; M = frame(p, y=(0, 1, 0), z=dr); T('lamp', lathe([(0, .006), (.008, .005), (.0125, 0)][::-1], 12, 'z').xf(M), True, 8); T('chrome', lathe([(.0165, -.002), (.0160, .005), (.0130, .004), (.0125, -.002)], 16, 'z').xf(M))
    t = np.linspace(.05, .97, 14); T('lamp', sweep(at_(t, np.full(14, .10), .010), superring(.0060, .0030, 8), up=dr), True, 8)
    if HY: t = np.linspace(0, 1, 6); T('lamp', sweep(at_(np.linspace(.86, .97, 6), lerp(.95, .12, t), .010), superring(.0060, .0030, 8), up=dr), True, 8)
    rim(out, on_front, L, 0, 'gloss', .0042, .0038, off=(0, 0, .001))
def emblem(out, c, n, w, h):
    """A ring with a mountain."""
    M = frame(np.array(c, float) + np.array(n) * .002, y=(0, 1, 0), z=n) @ np.diag([w / .0405, h / .0405, 1, 1]); T = lambda k, m: out.append(('trim', dye(m.xf(M), k), 0, 0, False)); T('chrome', lathe([(.0405, 0), (.0405, .004), (.0380, .006), (.0345, .004), (.0340, 0)][::-1], 36, 'z')); T('gloss', lathe([(.0345, .0015), (0, .0030)], 30, 'z')); T('chrome', plate(outline([(-.029, -.014), (-.011, .013), (-.003, .002), (.006, .019), (.029, -.014), (.004, -.007)], .001, .01), .003, lambda P: np.stack([P[:, 0], P[:, 1], np.full(len(P), .004)], 1), step=.02, edge=1))
def splitter(z_out, y, x_end, z_end):
    """Plan of the lip under the nose: outline of the right half."""
    x = np.linspace(0, .86, 20); p = np.stack([x, NP(x * .985) - z_out * (1 - .35 * (x / .9) ** 3)], 1); t = np.linspace(0, 1, 9)[1:, None]; a, b, c = p[-1], np.array([x_end - .010, p[-1, 1] + .030]), np.array([x_end, p[-1, 1] + .125]); return np.r_[p, a * (1 - t) ** 2 + b * 2 * t * (1 - t) + c * t * t], z_end
def common(out):
    put = lambda g, m, both=True, glow=0: out.append((g, m, 0, glow, both)); T = lambda n, m, both=True, glow=0: put('trim', dye(m, n), both, glow); P_ = lambda n, m, both=True: put('paint:' + n, m, both); C = lambda m, both=True: put('carbon', m, both)
    lamps(out)
    # roof scoop
    zs = np.array([-.300, -.285, -.250, -.180, -.080, .010, .040, .048]) + (.012 if HY else -.040); hs = np.array([.014, .026, .031, .036, .040, .040, .036, .018]); ws = np.array([.176, .182, .187, .194, .206, .216, .218, .212]) * (1 if HY else 1.12); st = []
    for z, h, w in zip(zs, hs, ws): y = float(on_top(0., z)[0, 1]); u = np.linspace(-1, 1, 15); x = u * w; t_ = on_top(x, np.full(15, z))[:, 1]; st.append(np.r_[np.stack([x, t_ * .5 + y * .5 + h * (1 - np.abs(u) ** 3 * .40), np.full(15, z)], 1), np.stack([x, t_ - .006, np.full(15, z)], 1)[::-1]])
    P_('red' if HY else 'white', loft(st, capbulge=0), False); x = np.linspace(-.90, .90, 9) * ws[0]; y = on_top(x, np.full(9, zs[0] + .003))[:, 1]; T('hole', sweep(np.stack([x, y + .016, np.full(9, zs[0] - .0015)], 1), superring(.0095, .007, 8), up=(0, 1, 0)), False)
    for i in range(3 if HY else 2):          # stripe over the scoop
        xx = (-.06, .0, .06)[i] if HY else (-.10, .10)[i]; zz = np.linspace(zs[1], zs[5], 9); y = np.interp(zz, zs, hs); q = np.stack([np.full(9, xx), on_top(np.full(9, 0.), zz)[:, 1] + y * (1 - (abs(xx) / .2) ** 3 * .4) + .0012, zz], 1); P_(('black', 'white', 'black')[i] if HY else 'sky', sweep(q, superring(.028 if HY else .034, .0010, 8, 6), up=(0, 1, 0)), False)
    # aerials
    for x, z, h in ((0, .30, .17), (.10, .42, .05), (-.30, .10, .06)): c = on_top(x, z)[0]; T('gloss', rod_(c - (0, .004, 0), c + (0, h, h * .22), .0060, .0028), False); T('gloss', lathe([(.013, 0), (.011, .010), (0, .012)], 12, 'y').xf(T4(c)), False)
    # wipers
    for a, b in (((.10, -1.135), (-.44, -1.055)), ((.655, -.930), (.14, -1.115))):
        x = np.linspace(a[0], b[0], 9); z = np.maximum(np.linspace(a[1], b[1], 9) - .012 * np.sin(np.linspace(0, math.pi, 9)), -1.150 + .44 * x * x); q = on_top(x, z); T('interior', sweep(q + (0, .008, 0), superring(.0035, .0075, 8), up=(0, 1, .5)), False); m = smooth_path(np.array([q[0 if a[0] < .5 else -1] + (0, .006, -.030), (q[2] + q[3]) / 2 + (0, .026, -.008), q[5] + (0, .020, 0)]), 8); T('interior', sweep(m, ring(.0055, 6)), False)
    # sliding window: bars on the front pane
    za, zb, ya, yb = (-.33, .02, .945, 1.120) if HY else (-.36, -.04, .960, 1.110); g = lambda z, y: on_side(z, y) + (.004, 0, 0)
    for y in (ya, yb): z = np.linspace(za, zb, 6); T('grey', sweep(g(z, np.full(6, y) + (z - za) * .10), ring(.0045, 6), up=(1, 0, 0)))
    for z in (za, za + (zb - za) * .48, zb): y = np.linspace(ya, yb, 5) + (z - za) * .10; T('grey', sweep(g(np.full(5, z), y), ring(.0042, 6), up=(1, 0, 0)))
    # door handle
    z, y = (.030, .742) if HY else (.150, .800); p = on_side(np.linspace(z - .080, z + .080, 9), np.full(9, y) + np.linspace(-.004, .004, 9)); off = .006 + .016 * np.sin(np.linspace(0, math.pi, 9)) ** .5; P_('sky' if HY else 'silver', sweep(p + np.stack([off, 0 * off, 0 * off], 1), superring(.014, .0075, 10), up=(1, 0, 0), scale=np.interp(np.linspace(0, 1, 9), [0, .15, .85, 1], [.55, 1, 1, .55]))); T('hole', slab([(z - .050, y - .019), (z + .050, y - .015), (z + .050, y + .017), (z - .050, y + .013)], .002, lambda P: on_side(P[:, 0], P[:, 1]) + (.0006, 0, 0), .014, .025))
    # bonnet pins
    for x, z in (((.566, -1.690),) if HY else ((.433, -1.800),)): c = on_top(x, z)[0]; n = normal(c)[0]; T('plastic', plate(superring(.026, .019, 20, 2.4), .004, lambda P: np.stack([P[:, 0], P[:, 1], np.full(len(P), .002)], 1), step=.03, edge=1).xf(frame(c, x=(.25, 0, 1), z=n))); T('chrome', lathe([(.010, .002), (.010, .007), (0, .008)], 12, 'z').xf(frame(c, x=(1, 0, .2), z=n)))
    # floor
    T('interior', slab([(0, -1.6), (.56, -1.6), (.56, -.85), (.80, -.85), (.80, .80), (.56, .80), (.56, 1.70 if HY else 1.63), (0, 1.70 if HY else 1.63)], .012, flat(.122), .01, .25)); return put, T, P_, C
def rod_(a, b, r0, r1, seg=8): a, b = np.array(a, float), np.array(b, float); return sweep(np.array([a, (a + b) / 2, b]), ring(1., seg), scale=np.array([r0, (r0 + r1) / 2, r1]))
def upright(p, y0, y1, t=.008):
    """Band that stands on a path in plan."""
    return sweep(np.stack([p[:, 0], np.full(len(p), (y0 + y1) / 2), p[:, 1]], 1), np.array([(-t / 2, -(y1 - y0) / 2), (t / 2, -(y1 - y0) / 2), (t / 2, (y1 - y0) / 2), (-t / 2, (y1 - y0) / 2)]), up=(0, 1, 0))
def cabin_(): return [(g, m.xf(T4((0, .018, .030))), gl, b) for g, m, gl, b in cabin()]
def parts():
    out = []; put, T, P_, C = common(out); (pasubio if HY else zugna)(out, put, T, P_, C); return out + [(g, m, 0, gl, b) for g, m, gl, b in cabin_()]
def foot(c, d, r=.045, l=.12): M = frame(np.array(c, float), y=(0, 1, 0), z=d); return dye(lathe([(r * .90, .004), (r * .90, l), (r * .95, l + .004), (r, l), (r, 0)], 28, 'z').xf(M), 'chrome'), dye(lathe([(r * .91, .02), (0, .02)], 18, 'z').xf(M), 'hole')
# ------------------------------------------------------------------ the blue and red one
def pasubio(out, put, T, P_, C):
    # grille: thick frame, mesh, a peak drawn with wire
    fr = [(0, .562), (.386, .556), (.414, .501), (.447, .380), (.466, .298), (.466, .222), (.365, .224)]; rim(out, on_front, BD.GRILLE[1:4], 0, 'plastic', .0085, .0070, off=(0, 0, -.003), closed=False); x = np.linspace(0, .372, 9); T('plastic', sweep(on_front(x, np.full(9, .471)) - (0, 0, .003), superring(.0085, .0070, 8), up=(0, 0, 1))); T('plastic', sweep(on_front(x * .97, np.full(9, .244)) - (0, 0, .003), superring(.0085, .0070, 8), up=(0, 0, 1))); rim(out, on_front, fr[1:6], 0, 'plastic', .0065, .0060, off=(0, 0, -.002), closed=False); rim(out, on_front, BD.CHEEK, 0, 'plastic', .0050, .0045, off=(0, 0, -.002))
    wires(out, on_front, BD.grille, (-.0, .380), (.24, .48), .0165, .0165, (0, 0, .012), .0013, 'plastic'); [T('plastic', slab([(.178, .262), (.338, .270), (.344, .450), (.182, .455)], .046, lambda P: on_front(P[:, 0], P[:, 1]) - (0, 0, .020), .012, .05))]; z = [(-.140, .280), (-.085, .385), (-.045, .335), (.030, .440), (.120, .280), (-.140, .280)]; q = poly2(z)(np.linspace(0, 1, 40)); T('grey', sweep(on_front(q[:, 0], q[:, 1]) + (0, 0, .006), ring(.0035, 6), up=(0, 0, 1)), False); emblem(out, on_front(0., .516)[0], (0, .10, -1), .058, .036)
    # bonnet: outlets with raised edge and mesh, lip of the small scoop
    for p in BD.VENTS: rim(out, on_top, p, 0, 'plastic', .0065, .0055, off=(0, .001, 0), k=.012)
    wires(out, lambda a, b: on_top(a, b), BD.vent, (-1.90, -1.03), (.30, .72), .022, .022, (0, -.006, 0), .0016, 'plastic', 120); rim(out, on_front, [(.0, .669), (.092, .668), (.099, .651), (.072, .625), (.0, .625)], 0, 'plastic', .0035, .0030, closed=False)
    # lip: black band with a floor plate
    p, ze = splitter(.040, .1, .936, -1.66); p = np.r_[p, [[.936, ze]]]; T('blade', upright(p, .064, .142, .010)); C(plate(outline([(0, p[0, 1])] + [tuple(q) for q in p[1:]] + [(.60, ze), (.60, -1.45), (0, -1.45)], 0, .05), .010, flat(.070), step=.10, edge=1)); q = p * (1, 1); T('blade', sweep(np.stack([q[:, 0], np.full(len(q), .140), q[:, 1] + .022], 1), superring(.024, .0035, 8, 5), up=(0, 1, 0)))
    # sills: two boards, one above the other
    st = []
    for z, y0, y1, x1 in ((-.875, .150, .185, .858), (-.865, .122, .190, .885), (-.40, .122, .196, .890), (.20, .126, .206, .890), (.72, .134, .222, .880), (.86, .150, .215, .858)): h, w = (y1 - y0) / 2, (x1 - .78) / 2; q = superring(w, h, 20, 4.5); st.append(np.stack([.78 + w + q[:, 0], (y0 + y1) / 2 + q[:, 1], np.full(20, z)], 1))
    T('blade', loft(st, capbulge=.02)); C(slab([(.80, -.885), (.915, -.865), (.935, -.80), (.935, .62), (.915, .86), (.80, .88)], .012, flat(lambda P: .112 + .012 * np.clip((P[:, 1]) / .8, 0, 1)), .02, .15)); C(slab([(-.80, .112), (.60, .122), (.56, .158), (-.76, .146)], .007, wall(.931), .01, .2))
    # mirrors on a bent stalk
    st = []
    for z, sx, sy in ((-.520, .022, .016), (-.505, .058, .036), (-.470, .078, .047), (-.425, .086, .052), (-.400, .084, .051)): q = superring(sx, sy, 20, 3.6); st.append(np.stack([.945 + q[:, 0], 1.000 + q[:, 1] - .010 * (q[:, 0] / .08) ** 2, np.full(20, z)], 1))
    P_('black', loft(st, capbulge=0)); T('mirror', slab([tuple(p) for p in superring(.077, .044, 20) + (.945, .998)], .002, facing(-.3985), .001, .4)); T('gloss', sweep(smooth_path(np.array([(.780, .865, -.610), (.840, .872, -.580), (.890, .900, -.510), (.905, .965, -.470)]), 12), superring(.020, .012, 10), up=(0, 0, 1)))
    # black duct on the rear quarter window, blade in the red field of the door
    T('plastic', slab([(.972, 1.226), (1.265, 1.196), (1.452, 1.142), (1.520, 1.094), (1.275, 1.008), (.985, .994)], .014, lambda P: on_side(P[:, 0], P[:, 1]) + (.010, 0, 0), .03, .045)); T('hole', slab([(.962, 1.215), (.975, 1.215), (.988, 1.006), (.975, 1.004)], .006, lambda P: on_side(P[:, 0], P[:, 1]) + (.012, 0, 0), .004, .03)); T('hole', slab([(.560, .610), (.655, .640), (.655, .556)], .003, lambda P: on_side(P[:, 0], P[:, 1]) + (.0015, 0, 0), .004, .03))
    # wing: blade with a steep flap, black lower blade with a red edge, plates and outer winglets
    W = .588; P_('black', blade(W, .205, 1.905, 1.368, math.radians(7), .10, .06), False); P_('black', blade(W, .125, 2.055, 1.372, math.radians(48), .09, .05, 10), False); P_('black', blade(W, .255, 1.815, 1.070, math.radians(13), .11, .08), False); P_('red', slab([(-W, 1.128), (W, 1.128), (W, 1.152), (-W, 1.152)], .006, lambda P: np.stack([P[:, 0], P[:, 1], 2.066 + .25 * (P[:, 1] - 1.14)], 1), .002, .2), False)
    P_('black', slab([(1.690, 1.005), (1.720, 1.120), (1.800, 1.250), (1.900, 1.400), (1.950, 1.430), (2.140, 1.476), (2.160, 1.450), (2.150, 1.300), (2.105, 1.090), (2.060, 1.010), (1.860, .985)], .014, wall(W + .004), .015)); P_('black', slab([(1.700, 1.030), (1.745, 1.155), (1.870, 1.300), (1.905, 1.312), (2.150, 1.325), (2.155, 1.120), (2.140, 1.085), (1.830, 1.020)], .012, wall(.772), .015))
    st = [np.stack([np.full(27, x), 1.052 + q[:, 0] * .33 * .18 - q[:, 1] * .33 + .05 * t * t, 1.765 + q[:, 0] * .35], 1) for t in np.linspace(0, 1, 5) for x in (lerp(W, .772, t),) for q in (np.array(foil(13, .09, .08)).reshape(-1, 2)[:27],)] if False else None
    q = np.array(foil(13, .09, .08), float).reshape(-1, 2); st = [np.stack([np.full(len(q), lerp(W, .772, t)), 1.060 + .03 * t * t + q[:, 0] * .070 - q[:, 1] * .34, 1.755 + q[:, 0] * .345], 1) for t in np.linspace(0, 1, 5)]; P_('black', loft(st, capbulge=0))
    P_('black', slab([(1.440, 1.262), (1.560, 1.296), (1.800, 1.300), (1.960, 1.392), (1.900, 1.230), (1.800, 1.130), (1.700, 1.060), (1.600, 1.160)], .016, wall(.490), .02))
    # tail: thin light, outlets with slats, diffuser, pipe in the middle
    emblem(out, on_back(0., .905)[0] + (0, 0, .002), (0, .10, 1), .056, .034); rim(out, on_back, BD.DUCT, 0, 'plastic', .0060, .0050, k=.014)
    for y in (.378, .404, .430): x = np.linspace(.322, .630, 6); T('slat', sweep(on_back(x, np.full(6, y)) - (0, 0, .012), superring(.016, .0035, 8), up=(0, .35, 1)))
    for a, b in (((.478, .890), (.566, .800)), ((.560, .800), (.640, .775)), ((.349, .834), (.560, .800))): t = np.linspace(0, 1, 6); T('gloss', sweep(on_back(lerp(a[0], b[0], t), lerp(a[1], b[1], t)) + (0, 0, .0005), superring(.0030, .0022, 6), up=(0, 0, 1)))
    C(slab([(0, 1.62), (.58, 1.62), (.66, 1.72), (.62, 1.90), (0, 1.94)], .010, flat(lambda P: .122 + .098 * np.clip((P[:, 1] - 1.62) / .32, 0, 1) ** 1.2), .02, .09))
    for x in (.10, .26, .44, .62): C(slab([(1.62, .116), (1.80, .150), (1.900, .196), (1.930, .235), (1.70, .170)], .006, wall(x), .006, .1))
    for m in foot((0, .272, 1.890), (0, 0, 1), .047, .115): put('trim', m, False)
    T('interior', lathe([(.080, 0), (.074, .010), (.052, .012), (.050, 0)], 30, 'z').xf(T4((0, .276, 1.975))), False); T('tailred', slab([(-.044, .405), (.044, .405), (.044, .432), (-.044, .432)], .004, lambda P: on_back(P[:, 0], P[:, 1]) + (0, 0, .004), .004, .1), False, 5)
# ------------------------------------------------------------------ the silver one
def zugna(out, put, T, P_, C):
    # slot under the bonnet edge with the emblem in its middle, mouth with side plates of carbon
    emblem(out, on_front(0., .566)[0] - (0, 0, .012), (0, .12, -1), .066, .047); T('gloss', lathe([(.078, -.012), (.078, .004), (.070, .010), (.066, .002)], 36, 'z').xf(frame(on_front(0., .566)[0] - (0, 0, .006), y=(0, 1, 0), z=(0, .12, -1)) @ np.diag([1, .74, 1, 1])), False); rim(out, on_front, BD.GRILLE[1:3], 0, 'plastic', .0060, .0055, closed=False)
    wires(out, on_front, BD.grille, (0, .27), (.145, .355), .0165, .0165, (0, 0, .012), .0013, 'plastic'); C(slab([(.270, .346), (.470, .352), (.498, .335), (.505, .270), (.455, .190), (.452, .150), (.270, .148)], .006, lambda P: on_front(P[:, 0], P[:, 1]) - (0, 0, .004), .006, .05)); T('slat', sweep(on_front(np.linspace(0, .262, 7), np.full(7, .262)) + (0, 0, .006), superring(.010, .005, 8), up=(0, 0, 1)))
    for x in (.06, .20, .40): T('screw', lathe([(.008, 0), (.007, .004), (0, .005)], 10, 'z').xf(frame(on_front(x, .160)[0] - (0, 0, .004), y=(0, 1, 0), z=(0, 0, -1))))
    rim(out, on_front, BD.CHEEK, 0, 'plastic', .0042, .0040, off=(0, 0, -.001)); x = np.linspace(0, .30, 8); T('gloss', sweep(on_front(x, np.interp(x, [0, .22, .30], [.398, .397, .366])) - (0, 0, .004), superring(.022, .006, 10, 4), up=(0, 0, 1)))
    # bonnet outlets: deep louvres
    rim(out, on_top, BD.VENTS[0], 0, 'plastic', .0065, .0055, off=(0, .001, 0), k=.012)
    for z in np.arange(-1.64, -1.26, .062):
        x = np.linspace(.40, .70, 80); Q = on_top(x, np.full(80, z)); ok = np.nonzero(BD.vent(Q) > .002)[0]
        if len(ok) > 4: a = Q[ok[np.linspace(0, len(ok) - 1, 5).astype(int)]]; T('slat', sweep(a - (0, .004, 0), np.array([(-.018, -.010), (-.016, -.012), (.018, .006), (.016, .008)]), up=(0, 1, 0)))
    wires(out, lambda a, b: on_top(a, b), BD.vent, (-1.70, -1.23), (.42, .68), .020, .020, (0, -.016, 0), .0014, 'plastic', 100)
    # wide lip, turned up at its ends
    p, ze = splitter(.090, .1, .936, -1.70); p = np.r_[p, [[.936, ze]]]; C(plate(outline([(0, p[0, 1])] + [tuple(q) for q in p[1:]] + [(.60, ze), (.60, -1.45), (0, -1.45)], 0, .05), .010, flat(.078), step=.10, edge=1)); T('blade', upright(p, .066, .104, .010)); st = [np.stack([q[:, 0] * 1. + x, np.interp(x, [0, .9], [.108, .112]) + q[:, 1], np.full(12, 0.)], 1) for x in (0,) for q in (ring(.01, 12),)] and None
    q = np.r_[[[a, b + .030] for a, b in p[:-1]], [[.920, ze]]]; P_('silver', sweep(np.stack([q[:, 0], np.linspace(.104, .116, len(q)), q[:, 1]], 1), superring(.040, .0055, 12, 4), up=(0, 1, 0)))
    for i in range(1, len(p) - 1, 2): d = p[i + 1] - p[i - 1]; n = np.array([d[1], 0, -d[0]]) * (1 if d[1] > 0 else 1); n = n / np.linalg.norm(n); n = n if n[2] < 0 or n[0] > .5 else -n; T('screw', lathe([(.0045, 0), (.0035, .0018), (0, .0020)], 8, 'z').xf(frame(np.array([p[i, 0], .085, p[i, 1]]) + n * .005, y=(0, 1, 0), z=n)))
    # skirt and the plate behind the front wheel
    st = []
    for z, y0, y1, x1 in ((-.845, .160, .205, .850), (-.835, .140, .210, .888), (-.30, .140, .214, .892), (.35, .146, .222, .894), (.76, .152, .262, .900), (.885, .165, .300, .898)): h, w = (y1 - y0) / 2, (x1 - .76) / 2; q = superring(w, h, 20, 4.5); st.append(np.stack([.76 + w + q[:, 0], (y0 + y1) / 2 + q[:, 1], np.full(20, z)], 1))
    P_('silver', loft(st, capbulge=.02)); C(slab([(.80, -.86), (.925, -.85), (.935, -.78), (.935, .74), (.915, .88), (.80, .89)], .010, flat(.132), .02, .15)); T('blade', slab([(.60, .130), (.925, .130), (.934, .30), (.934, .76), (.90, .80), (.60, .80)], .006, facing(-.866), .01, .1)); T('hole', slab([(.700, .258), (.755, .262), (.755, .300), (.702, .296)], .003, lambda P: on_side(P[:, 0], P[:, 1]) + (.002, 0, 0), .006, .03))
    # mirrors: upright heads on carbon arms
    st = []
    for z, sx, sy in ((-.745, .012, .018), (-.732, .032, .050), (-.700, .044, .066), (-.660, .050, .072), (-.640, .049, .071)): q = superring(sx, sy, 20, 3.2); st.append(np.stack([.975 + q[:, 0], .965 + q[:, 1], np.full(20, z)], 1))
    P_('black', loft(st, capbulge=0)); T('mirror', slab([tuple(p) for p in superring(.042, .063, 20) + (.975, .965)], .002, facing(-.6385), .001, .4)); C(sweep(np.array([(.790, .905, -.755), (.865, .908, -.735), (.945, .915, -.705)]), superring(.042, .008, 12, 3), up=(0, 1, 0), scale=np.array([1.3, 1.05, .85])))
    # honeycomb on the duct behind the door
    c = .040; seen = set()
    for i in range(-2, 16):
        for j in range(-2, 12):
            z0, y0 = .44 + i * c * 1.5, .78 + j * c * math.sqrt(3) + (i % 2) * c * math.sqrt(3) / 2
            for k in range(6):
                a, b = (np.array([z0 + c * math.cos(math.pi / 3 * (k + e)), y0 + c * math.sin(math.pi / 3 * (k + e))]) for e in (0, 1)); key = tuple(np.round((a + b) * 500).astype(int))
                if key in seen: continue
                seen.add(key); t = np.linspace(0, 1, 5); q = a + (b - a) * t[:, None]; f = BD.honey(np.stack([np.full(5, .7), q[:, 1], q[:, 0]], 1))
                if f.max() < .004: continue
                q = q[f > -.004]
                if len(q) > 1: put('thin', dye(sweep(on_side(q[[0, -1], 0], q[[0, -1], 1]) - (.006, 0, 0), ring(.0026, 4), up=(1, 0, 0)), 'plastic'))
    rim(out, on_side, BD.HONEY, 0, 'plastic', .0045, .0040, k=.016)
    # wing: one blade whose ends bend down, a lower one, four fins that grow out of the roof
    f = np.array(foil(16, .085, .11), float).reshape(-1, 2); st = []; s_ = np.linspace(0, 1, 9)
    path = [(0, 0), (.25, 0), (.45, 0), (.585, 0)] + [(.585 + .165 * math.sin(a), -.165 * (1 - math.cos(a))) for a in np.linspace(.3, math.pi / 2, 7)] + [(.752, -.215), (.746, -.262), (.732, -.300)]; nrm_ = [0, 0, 0, 0] + list(np.linspace(.3, math.pi / 2, 7)) + [1.60, 1.66, 1.74]; ch = [.325] * 4 + [.325, .325, .322, .316, .308, .300, .290, .262, .215, .130]
    for (x, y), a, c_ in zip(path, nrm_, ch): inc = math.radians(23) * math.cos(a) ** .8 if a < 1.5 else 0.; zz = 1.660 + (.325 - c_) * .45 + f[:, 0] * c_ * math.cos(inc); h = f[:, 0] * c_ * math.sin(inc) - f[:, 1] * c_; st.append(np.stack([x + np.sin(a) * h, 1.290 + y + np.cos(a) * h, zz], 1))
    half_ = loft(st, caps=(False, True), capbulge=.3); P_('black', half_)
    P_('black', blade(.566, .290, 1.690, 1.108, math.radians(20), .10, .08), False)
    P_('black', slab([(1.190, 1.205), (1.440, 1.258), (1.665, 1.266), (1.800, 1.298), (1.935, 1.372), (1.945, 1.260), (1.915, 1.130), (1.790, 1.050), (1.600, 1.030), (1.420, 1.060)], .012, wall(.568), .012)); P_('black', slab([(1.110, 1.262), (1.440, 1.272), (1.665, 1.266), (1.800, 1.298), (1.930, 1.370), (1.910, 1.220), (1.780, 1.160), (1.600, 1.120), (1.340, 1.160)], .010, wall(.190), .012))
    # tail: fans behind the wide grille, diffuser with strakes, pipe on the right
    wires(out, on_back, lambda P: BD.duct(P), (.50, .67), (0, .50), .0125, .0125, (0, 0, -.006), .0011, 'grey', 90); rim(out, on_back, [(.378, .656), (.480, .664), (.522, .660), (.490, .617), (.382, .555), (.250, .519)], 0, 'gloss', .0035, .0030, closed=False); T('slat', sweep(on_back(np.full(5, .380), np.linspace(.556, .656, 5)) + (0, 0, .001), superring(.006, .003, 6), up=(0, 0, 1))); T('slat', sweep(on_back(np.full(5, 0.), np.linspace(.510, .655, 5)) + (0, 0, .001), superring(.008, .003, 6), up=(0, 0, 1)), False)
    for x in (.185,):
        M = T4((x, .585, 1.868)); T('darkmetal', lathe([(.030, 0), (.028, .012), (0, .014)], 20, 'z').xf(M))
        for i in range(9): a = 2 * math.pi * i / 9; T('grey', sweep(np.array([(x + math.cos(a + e) * r, .585 + math.sin(a + e) * r, 1.870) for r, e in ((.026, 0), (.045, .18), (.066, .42))]), superring(.009, .002, 6), up=(0, 0, 1)))
    emblem(out, on_back(0., 1.005)[0] + (0, 0, .002), (0, .35, 1), .050, .036)
    for a, b in (((.50, 1.000), (.494, .896)),): t = np.linspace(0, 1, 6); T('gloss', sweep(on_back(lerp(a[0], b[0], t), lerp(a[1], b[1], t)) + (0, 0, .0005), superring(.0030, .0022, 6), up=(0, 0, 1)))
    T('interior', slab([(0, 1.62), (.52, 1.62), (.52, 1.895), (0, 1.905)], .010, flat(lambda P: .125 + .285 * np.clip((P[:, 1] - 1.62) / .28, 0, 1) ** 1.05), .01, .08)); C(slab([(1.62, .120), (1.895, .405), (1.900, .470), (1.62, .300)], .008, wall(.525), .006, .1))
    for x in (.10, .29, .47): C(slab([(1.66, .128), (1.880, .345), (1.915, .400), (1.915, .470), (1.72, .240)], .006, wall(x), .006, .1))
    for m in foot((.560, .360, 1.800), (.05, .02, 1), .046, .125): put('trim', m, False)
    T('tailred', slab([(-.044, .440), (.044, .440), (.044, .466), (-.044, .466)], .004, lambda P: np.stack([P[:, 0], P[:, 1], np.full(len(P), 1.928)], 1), .004, .1), False, 5)
# ------------------------------------------------------------------ the coarse car of the ghost
def coarse(q, b, out, col):
    """q(outline, colour, place, thickness, both), b(box), out.append((mesh, bone, both)): see tools/rally/bake.py"""
    q([(0, -2.09), (.45, -2.05), (.72, -1.94), (.90, -1.80), (.935, -1.66), (.60, -1.60), (0, -1.45)], 'satin', flat(.090), .050); q([(0, .80), (.56, .80), (.56, 1.62), (.64, 1.72), (.60, 1.90), (0, 1.93)], 'dark', flat(.16), .012); q([(0, -.85), (.80, -.85), (.80, .80), (0, .80)], 'dark', flat(.125), .012); b(.79, .925, .125, .205, -.85, .82, 'satin' if HY else 'silver'); b(-.19, .19, float(on_top(0., -.1)[0, 1]) - .02, float(on_top(0., -.1)[0, 1]) + .030, -.28, .03, 'red' if HY else 'white', False)
    if HY:
        b(.865, 1.025, .958, 1.042, -.52, -.40, 'black'); b(.78, .90, .875, .905, -.60, -.50, 'black'); W = .588
        for w in (blade(W, .205, 1.905, 1.368, math.radians(7), .10, .06, 5), blade(W, .125, 2.055, 1.372, math.radians(48), .09, .05, 4), blade(W, .255, 1.815, 1.070, math.radians(13), .11, .08, 5)): out.append((col(w, 'black'), 0, False))
        q([(1.690, 1.005), (1.900, 1.400), (2.140, 1.476), (2.150, 1.300), (2.060, 1.010)], 'black', wall(W + .004)); q([(1.700, 1.030), (1.870, 1.300), (2.150, 1.325), (2.140, 1.085)], 'black', wall(.772)); q([(W, 1.76), (.772, 1.76), (.772, 2.10), (W, 2.10)], 'black', flat(lambda P: 1.055 + .2 * (P[:, 1] - 1.76))); q([(1.440, 1.262), (1.960, 1.392), (1.800, 1.130), (1.600, 1.160)], 'black', wall(.490), .016); out.append((col(lathe([(.047, 0), (.047, .11), (.038, .11), (.038, .02)], 9, 'z').xf(T4((0, .272, 1.895))), 'steel'), 0, False))
    else:
        b(.925, 1.025, .893, 1.037, -.745, -.64, 'black'); b(.79, .95, .900, .922, -.77, -.69, 'black'); f = np.array(foil(5, .085, .11), float).reshape(-1, 2); st = [np.stack([x + np.sin(a) * h, 1.290 + y + np.cos(a) * h, 1.66 + f[:, 0] * c * math.cos(i)], 1) for x, y, a, i, c in ((0, 0, 0, .40, .325), (.585, 0, 0, .40, .325), (.70, -.048, .785, .30, .32), (.750, -.165, 1.57, 0, .30), (.735, -.300, 1.70, 0, .16)) for h in (f[:, 0] * c * math.sin(i) - f[:, 1] * c,)]; out.append((col(loft(st, caps=(False, True), capbulge=0), 'black'), 0, True)); out.append((col(blade(.566, .290, 1.690, 1.108, math.radians(20), .10, .08, 5), 'black'), 0, False))
        q([(1.190, 1.205), (1.665, 1.290), (1.935, 1.392), (1.915, 1.130), (1.600, 1.030)], 'black', wall(.568)); q([(1.110, 1.262), (1.665, 1.290), (1.930, 1.390), (1.780, 1.160), (1.340, 1.160)], 'black', wall(.190)); out.append((col(lathe([(.046, 0), (.046, .12), (.037, .12), (.037, .02)], 9, 'z').xf(T4((.560, .360, 1.80))), 'steel'), 0, False))
