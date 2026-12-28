#!/usr/bin/env python3
"""Bakes the body of the GT car: python3 tools/gt/bake.py [--fast]   ->  assets/car/gt0.bin (the car), gt1.bin (ghost). The cabin has its own baker (cabin_bake.py)."""
import os, sys, time, hashlib, pickle, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../car')]; OUT = os.environ.get('GT_OUT', os.path.join(HERE, '../../assets/car'))
import body as BD, parts as PT, pack, trim, geo, livery as CL
from body import *
import dims as D
FAST = '--fast' in sys.argv; CACHE = os.environ.get('GT_CACHE', os.path.join(tempfile.gettempdir(), 'gt-bake')); os.makedirs(CACHE, exist_ok=True); T0 = time.time(); say = lambda *a: print('%6.1fs' % (time.time() - T0), *a, flush=True)
def cached(key, files, fn):
    h = hashlib.sha1((key + ''.join(open(HERE + '/' + p).read() for p in files)).encode()).hexdigest()[:16]; p = f'{CACHE}/{key}-{h}.pkl'
    if os.path.exists(p): return pickle.load(open(p, 'rb'))
    r = fn(); [os.remove(f'{CACHE}/{f}') for f in os.listdir(CACHE) if f.startswith(key + '-')]; pickle.dump(r, open(p, 'wb')); say(key); return r
FB = ('shape.py', 'body.py', '../car/geo.py', '../car/livery.py'); G = {k: [] for k in ('paint', 'carbon', 'thin', 'trim', 'tyre', 'clear')}
def half(m):
    """Right half with its border exactly on the middle plane (else both halves overlap there by some mm)."""
    m = m.copy(); i = (m.v[:, 0] < 0) & (m.v[:, 0] > -.010); m.v[i, 0] = 0; k = (m.v[m.f][:, :, 0] == 0).all(1); return m.pick(~k) if k.any() else m
def bone(m, b): return m.set('bone', [b, b, 0.])
def add(group, m, bn=0, both=True, glow=0):
    if both: m = half(m)
    for x in (m, m.mirror()) if both else (m,):
        x = bone(x.copy(), bn); x.fa = {}
        if group == 'trim': x.set('glow', float(glow))
        x.at = {k: a for k, a in x.at.items() if k in ('uv', 'bone', 'glow', 'ci', 'pl')}; G[group].append(boxuv(x) if group in ('carbon', 'thin') else x)
sk, own, screws = cached('skin' + 'F' * FAST, FB, lambda: BD.skin(FAST)); sk = half(sk); add('trim', screws); gl = own['glass']; gl.at = {}; gl.set('uv', [0., 0.]); add('clear', gl)
for k, sl, n in (('led', 8, 'lamp'), ('tail', 7, 'tailred')): m = own[k]; m.at = {}; add('trim', PT.dye(m, n), 0, True, sl)
painted = [sk, sk.mirror()]
for g, m, b, glow, both in PT.parts() + PT.wheels():
    if g.startswith('paint'): m.at = {}; m.set('ci', float(CL.PAL[g[6:]])); m.set('pl', 1.); m.fa = dict(part=np.full(len(m.f), 1)); painted += [half(m), half(m).mirror()] if both else [m]
    else: add(g, m, b, both, glow)
for m in painted: m.at = {k: a for k, a in m.at.items() if k in ('ci', 'pl')}; m.fa = {'part': m.fa['part']}
paint = BD.pictures(join(painted)); paint.at['ci'] = np.round(paint.at['ci']); add('paint', paint, both=False)
M = {k: join(v) for k, v in G.items() if v}; THIN = M.pop('thin'); say('parts', {k: m.tris for k, m in M.items()}, 'total', sum(m.tris for m in M.values()))
AXLE = {b + i: (D.RF if i < 2 else D.RR, D.ZF if i < 2 else D.ZR) for b in (PT.WH, PT.SP) for i in range(4)}
def shade(m, occ, rays):
    a = np.clip(geo.ao(m.v, m.n, occ, rays), 0, 1) ** .85; b = m.at['bone'][:, 0].astype(int)
    for k, (y, z) in AXLE.items():          # what turns has the same shade all round
        w = b == k
        if w.any(): key = np.stack([np.round(np.hypot(m.v[w, 1] - y, m.v[w, 2] - z) * 400), np.round(m.v[w, 0] * 400), np.round(m.n[w, 0] * 3)], 1); i = np.unique(key, axis=0, return_inverse=True)[1].ravel(); a[w] = (np.bincount(i, a[w]) / np.bincount(i))[i]
    return a
occ = [M[k] for k in ('paint', 'carbon', 'trim', 'tyre')]; M['carbon'] = join([M['carbon'], THIN])
for k in ('paint', 'carbon', 'trim', 'tyre'): M[k].at['ao'] = shade(M[k], occ, 32 if FAST else 224)[:, None]
M['trim'].at['pl'] = M['trim'].at['glow'] / 255; say('shade')
def save(name, M, keep, **head):
    ms = []
    for k, m in M.items(): m.at = {a: m.at[a] for a in keep[k]}; ms.append((k, weld(m)))
    p = os.path.join(OUT, name); raw, z = pack.write(p + '.tmp', ms, head); os.replace(p + '.tmp', p); say(name, raw, z, {k: (m.tris, len(m.v)) for k, m in ms}, 'total', sum(m.tris for _, m in ms))
KEEP = dict(paint=('uv', 'ao', 'pl', 'ci', 'bone'), carbon=('uv', 'ao', 'bone'), trim=('uv', 'ao', 'pl', 'bone'), tyre=('uv', 'ao', 'bone'), clear=('uv', 'bone'), body=('ao', 'pl', 'ci', 'bone'))
save('gt0.bin', M, KEEP, palette=[v[0] for v in BD.SLOT.values()], metal=[v[1] for v in BD.SLOT.values()], fade=CL.PAL['fade'], decals=CL.ATLAS, cabin=[D.LIFT, D.CABIN], trim=dict(size=trim.SIZE, per=trim.PER, cell=trim.CELL, sw=PT.SW, reg=trim.REG, stk=trim.STK))
pickle.dump({k: dict(v=m.v, f=m.f, n=m.n, bone=m.at['bone'], uv=m.at.get('uv')) for k, m in M.items()}, open(CACHE + '/last.pkl', 'wb'))      # for check.py

# ------------------------------------------------------------------ ghost: the same shape in one coarse mesh without cabin (under 10,000 triangles)
MATS = [('fade', '#b81f33', .34, .3), ('glass', '#0a0d10', .08, 0), ('dark', '#08080a', .8, 0), ('carbon', '#15161a', .5, .1), ('tyre', '#141415', .85, 0), ('bronze', '#8a6a3c', .40, .6), ('lamp', '#e8e4da', .3, 0), ('tail', '#8a0a0c', .4, 0), ('rain', '#5a0508', 1., 0)]; I = {m[0]: i for i, m in enumerate(MATS)}
def ghost():
    pal, part = CL.PAL, CL.PART; CL.PAL = I; CL.PART = dict(skin=0)
    try:
        m = CL.start(dense(.018), 'fade')
        for f, n in ((sill, 'carbon'), (lambda P: mx(visor(P), side(P)), 'glass'), (lamp, 'dark'), (led, 'lamp'), (tail_, 'tail'), (deep, 'dark')): m = CL.zone(m, f, n, 0)
        m = CL.finish(m, [], 3.6e-3, .5, (S.BODY, TAB), True, weight(m), bw=2.); m.at = dict(ci=np.round(m.at['ci'])); m.fa = {}
    finally: CL.PAL, CL.PART = pal, part
    out = [(half(m), 0, True)]; col = lambda q, n: (setattr(q, 'at', {}), setattr(q, 'fa', {}), q.set('ci', float(I[n])), q)[-1]; b = lambda x0, x1, y0, y1, z0, z1, n, two=True: out.append((col(geo.box(x1 - x0, y1 - y0, z1 - z0, .002, 0).xf(T4(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))), n), 0, two)); q = lambda P, n, place, t=.010, two=True: out.append((col(plate(outline([(a, c, 0) for a, c in P], 0, 9), t, place, 9., 1), n), 0, two))
    q([(-.985, -1.62), (-.955, -2.02), (-.75, -2.19), (-.40, -2.29), (.40, -2.29), (.75, -2.19), (.955, -2.02), (.985, -1.62)], 'carbon', PT.flat(.078), .014, False); q([(0, -.84), (.968, -.84), (.968, .82), (0, .82)], 'carbon', PT.flat(.074), .016); q([(0, .84), (.58, .84), (.58, 1.7), (.80, 1.7), (.80, 2.27), (0, 2.27)], 'carbon', PT.flat(lambda P: PT.DY(P[:, 1])), .012)
    for x in (.14, .36, .58, .795): q([(1.6, .10), (1.95, .110), (2.27, .215), (2.29, .37), (1.95, .22)], 'carbon', PT.wall(x), .006)
    b(-.044, .044, .433, .461, 2.05, 2.066, 'rain', False); b(.03, .12, .555, .645, 1.98, 2.10, 'carbon'); b(.88, 1.04, .948, 1.022, -.52, -.372, 'carbon'); b(.72, .92, .90, .915, -.45, -.43, 'carbon')
    for c, z, y, a, th in ((.300, 2.000, 1.232, 7, .11), (.115, 2.292, 1.290, 26, .10)): w = PT.blade(c, z, y, math.radians(a), th, .08, 5); out.append((col(w, 'carbon'), 0, False))
    q([(1.960, 1.150), (1.975, 1.262), (2.430, 1.352), (2.400, 1.105), (2.080, 1.128)], 'carbon', PT.wall(PT.W + .003), .008); q([(1.60, .83), (1.68, 1.05), (1.84, 1.23), (2.0, 1.30), (2.16, 1.28), (2.0, 1.25), (1.86, 1.15), (1.80, 1.02), (1.76, .83)], 'carbon', PT.wall(.36), .012)
    for front in (True, False):
        f = PT.SIZE[front][2] * .925; W = [(PT.tyre(front, 20, 1), 'tyre'), (lathe([(.2475, f - .004), (.2450, f + .007), (.2280, f - .016), (.2160, f - .10)], 18), 'bronze'), (lathe([(.2160, f - .10), (0, f - .10)], 18), 'dark')]
        r = np.linspace(.03, .230, 3)
        for i in range(12): a = 2 * math.pi * (i // 2) / 6 + .1 + (-1) ** i * (.035 + .205 * np.clip((r - .068) / .164, 0, 1)); P = np.stack([f - PT.ARM(np.clip((r - .046) / .186, 0, 1)), np.sin(a) * r, np.cos(a) * r], 1); t = np.stack([0 * a, np.cos(a), -np.sin(a)], 1) * .013; W.append((grid(np.stack([P - t, P + t])), 'bronze'))
        for sd in (0, 1):
            K = T4(((D.TF if front else D.TR) / 2, D.RF if front else D.RR, D.ZF if front else D.ZR))
            for m, n in W: m = m.xf(K); out.append((col(m if sd else m.mirror(), n), PT.WH + (0 if front else 2) + sd, False))
    return out
H = []
for m, b, two in cached('ghost', FB + ('parts.py', 'bake.py'), ghost):
    for x in (m, m.mirror()) if two else (m,): H.append(bone(x.copy(), b)); H[-1].fa = {}; H[-1].at = {k: a for k, a in H[-1].at.items() if k in ('ci', 'bone')}
g = join(H); g.at['ci'] = np.round(g.at['ci']); g.at['pl'] = np.array([m[2] for m in MATS])[g.at['ci'][:, 0].astype(int)][:, None]; g.at['ao'] = shade(g, [g], 160)[:, None]
save('gt1.bin', dict(body=g), KEEP, palette=[m[1] for m in MATS], metal=[m[3] for m in MATS], fade=I['fade'])
