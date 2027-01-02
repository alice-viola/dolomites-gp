#!/usr/bin/env python3
"""Bakes a rally car: python3 tools/rally/bake.py [pasubio | zugna | marmolada] [--fast]   ->  assets/car/tremalzo0.bin (the car), tremalzo1.bin (ghost); with a name one of the two cars of tools/rally1 or the one of tools/marmolada -> pasubio0.bin, pasubio1.bin. Driver, wheel and lever have their own baker (tools/lm/cabin_bake.py --rally [name])"""
import os, sys, time, hashlib, pickle, tempfile
OWN = dict(pasubio='rally1', zugna='rally1', marmolada='marmolada'); ONE = next((a for a in sys.argv[1:] if a in OWN), ''); NAME = ONE or 'tremalzo'
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', OWN.get(ONE, ''))] * bool(ONE) + [HERE, os.path.join(HERE, '../car')]; OUT = os.environ.get('RALLY_OUT', os.path.join(HERE, '../../assets/car'))
import body as BD, pack, trim, geo, livery as CL
if ONE: import parts1 as PT
else: import parts as PT
from body import *
import dims as D
HERE = os.path.dirname(os.path.abspath(__file__))          # body.py brought its own
FAST = '--fast' in sys.argv; CACHE = os.environ.get('RALLY_CACHE', os.path.join(tempfile.gettempdir(), 'rally-bake')) + ('/' + ONE if ONE else ''); os.makedirs(CACHE, exist_ok=True); T0 = time.time(); say = lambda *a: print('%6.1fs' % (time.time() - T0), *a, flush=True)
def cached(key, files, fn):
    h = hashlib.sha1((key + ''.join(open(os.path.join(HERE, p)).read() for p in files)).encode()).hexdigest()[:16]; p = f'{CACHE}/{key}-{h}.pkl'
    if os.path.exists(p): return pickle.load(open(p, 'rb'))
    r = fn(); [os.remove(f'{CACHE}/{f}') for f in os.listdir(CACHE) if f.startswith(key + '-')]; pickle.dump(r, open(p, 'wb')); say(key); return r
G = {k: [] for k in ('paint', 'carbon', 'thin', 'trim', 'tyre', 'clear')}
def half(m):
    """Right half with its border exactly on the middle plane (else both halves overlap there by some mm)."""
    m = m.copy(); i = (m.v[:, 0] < 0) & (m.v[:, 0] > -.010); m.v[i, 0] = 0; k = (m.v[m.f][:, :, 0] == 0).all(1); return m.pick(~k) if k.any() else m
def bone(m, b): return m.set('bone', [b, b, 0.])
def add(group, m, bn=0, both=True, glow=0):
    for x in (m, m.mirror()) if both else (m,):
        x = bone(x.copy(), bn); x.fa = {}
        if group in ('trim', 'thin'): x.set('glow', float(glow))
        x.at = {k: a for k, a in x.at.items() if k in ('uv', 'bone', 'glow', 'ci', 'pl')}; G[group].append(boxuv(x) if group == 'carbon' else x)
sk, own = cached('skin' + 'F' * FAST, getattr(BD, 'SRC', ('shape.py', 'body.py', 'dims.py', '../car/geo.py', '../car/livery.py')), lambda: BD.skin(FAST)); sk = half(sk); own = {k: half(m) for k, m in own.items()}; painted = [sk, sk.mirror()]
for g, m, b, glow, both in PT.openings(own) + PT.parts() + PT.wheels():
    if g.startswith('paint'): m.at = {}; m.set('ci', float(CL.PAL[g[6:]])); m.set('pl', 1.); m.fa = dict(part=np.full(len(m.f), 1)); painted += [m, m.mirror()] if both else [m]
    else: add(g, m, b, both, glow)
for m in painted: m.at = {k: a for k, a in m.at.items() if k in ('ci', 'pl')}; m.fa = {'part': m.fa['part']}
paint = BD.pictures(join(painted)); paint.at['ci'] = np.round(paint.at['ci']); add('paint', paint, both=False)
M = {k: join(v) for k, v in G.items() if v}; THIN = M.pop('thin'); say('parts', {k: m.tris for k, m in M.items()}, 'total', sum(m.tris for m in M.values()) + THIN.tris)
AXLE = {b + i: (D.RF, D.ZF if i < 2 else D.ZR) for b in (PT.WH, PT.SP) for i in range(4)}
def shade(m, occ, rays):
    a = np.clip(geo.ao(m.v, m.n, occ, rays), 0, 1) ** .85; b = m.at['bone'][:, 0].astype(int)
    for k, (y, z) in AXLE.items():          # what turns has the same shade all round
        w = b == k
        if w.any(): key = np.stack([np.round(np.hypot(m.v[w, 1] - y, m.v[w, 2] - z) * 400), np.round(m.v[w, 0] * 400), np.round(m.n[w, 0] * 3)], 1); i = np.unique(key, axis=0, return_inverse=True)[1].ravel(); a[w] = (np.bincount(i, a[w]) / np.bincount(i))[i]
    return a
occ = [M[k] for k in ('paint', 'carbon', 'trim', 'tyre')]; M['trim'] = join([M['trim'], THIN])
for k in ('paint', 'carbon', 'trim', 'tyre'): M[k].at['ao'] = shade(M[k], occ, 32 if FAST else 224)[:, None]
M['trim'].at['pl'] = M['trim'].at['glow'] / 255; k = np.abs(M['trim'].at['uv'][:, None] - np.array([PT.sw('chrome'), PT.sw('tailred'), PT.sw('lampdark'), PT.sw('lamp'), PT.sw('amber'), PT.sw('slat')])[None]).sum(2).min(1) < 1e-4; M['trim'].at['ao'][k] = .45 + .55 * M['trim'].at['ao'][k]; k = M['trim'].at['bone'][:, 0] > 0; M['trim'].at['ao'][k] = .22 + .78 * M['trim'].at['ao'][k]          # light falls into the lamps through their cover
say('shade')
def save(name, M, keep, **head):
    ms = []
    for k, m in M.items(): m.at = {a: m.at[a] for a in keep[k]}; ms.append((k, weld(m)))
    p = os.path.join(OUT, name); raw, z = pack.write(p + '.tmp', ms, head); os.replace(p + '.tmp', p); say(name, raw, z, {k: (m.tris, len(m.v)) for k, m in ms}, 'total', sum(m.tris for _, m in ms))
KEEP = dict(paint=('uv', 'ao', 'pl', 'ci', 'bone'), carbon=('uv', 'ao', 'bone'), trim=('uv', 'ao', 'pl', 'bone'), tyre=('uv', 'ao', 'bone'), clear=('uv', 'bone'), body=('ao', 'pl', 'ci', 'bone'))
save(NAME + '0.bin', M, KEEP, palette=[v[0] for v in BD.SLOT.values()], metal=[v[1] for v in BD.SLOT.values()], decals=CL.ATLAS, cabin=D.CABIN, trim=dict(size=trim.SIZE, per=trim.PER, cell=trim.CELL, sw=PT.SW, reg=trim.REG, stk=trim.STK))
pickle.dump({k: dict(v=m.v, f=m.f, n=m.n, bone=m.at['bone'], uv=m.at.get('uv')) for k, m in M.items()}, open(CACHE + '/last.pkl', 'wb'))      # for check.py

# ------------------------------------------------------------------ ghost: the same shape and colours in one coarse mesh without inside (under 10,000 triangles)
MATS = BD.GHOST if ONE else [('white', '#f0f1f0', .34, 0), ('green', '#14ad1f', .34, 0), ('black', '#0b0c0d', .34, 0), ('film', '#0a0a0c', .2, 0), ('satin', '#101113', .7, 0), ('inner', '#08080a', .9, 0), ('glass', '#0a0d10', .08, 0), ('lens', '#8b9196', .15, .3), ('grille', '#0c0d0e', .6, 0), ('intake', '#08090a', .8, 0), ('vent', '#08090a', .8, 0), ('tail', '#8a0a0c', .3, 0), ('rev', '#c9ccce', .2, .2), ('edge', '#08080a', .7, 0), ('refl', '#a50f14', .3, 0), ('tyre', '#1b1b1d', .85, 0), ('rim', '#12b81e', .35, .1), ('dark', '#08080a', .8, 0), ('steel', '#a9adb1', .3, .9)]; I = {m[0]: i for i, m in enumerate(MATS)}
def small(q, b, out):
    """Lip, floor, skirts, wing and pipe of the small car."""
    col = lambda q, n: (setattr(q, 'at', {}), setattr(q, 'fa', {}), q.set('ci', float(I[n])), q)[-1]
    q([(0, -1.90), (.40, -1.86), (.66, -1.74), (.82, -1.56), (.60, -1.40), (0, -1.40)], 'satin', PT.flat(.085), .050); q([(0, .80), (.55, .80), (.55, 1.50), (.70, 1.66), (.62, 1.79), (0, 1.85)], 'dark', PT.flat(.125), .012); q([(0, -.80), (.80, -.80), (.80, .74), (0, .74)], 'dark', PT.flat(.125), .012)
    b(.79, .884, .140, .205, -.77, .70, 'white'); b(-.215, .215, 1.235, 1.285, -.27, .04, 'black', False); b(.845, 1.015, .810, .888, -.84, -.70, 'black'); b(.74, .86, .815, .830, -.75, -.72, 'black')
    w = PT.blade(.565, .225, 1.370, 1.262, math.radians(5), .09, .06, 5, droop=.014); out.append((col(w, 'black'), 0, False)); q([(1.362, 1.243), (1.632, 1.306), (1.606, 1.170), (1.500, 1.205)], 'black', PT.wall(.567)); q([(1.20, 1.235), (1.55, 1.266), (1.44, 1.190), (1.34, 1.190)], 'black', PT.wall(.300), .016)
    out.append((col(lathe([(.042, 0), (.042, .125), (.036, .125), (.036, .02)], 9, 'z').xf(T4((0, .276, 1.78))), 'steel'), 0, False))
def ghost():
    pal, part = CL.PAL, CL.PART; CL.PAL = I; CL.PART = dict(skin=0)
    try:
        m = CL.start(dense(.018), getattr(BD, 'BASE', 'white'))
        for f, n in ZONES: m = CL.zone(m, f, n, 0)
        m = CL.finish(m, [], 4.2e-3, .5, (S.BODY, TAB), True, weight(m), bw=2.); m.at = dict(ci=np.round(m.at['ci'])); m.fa = {}
    finally: CL.PAL, CL.PART = pal, part
    out = [(half(m), 0, True)]; col = lambda q, n: (setattr(q, 'at', {}), setattr(q, 'fa', {}), q.set('ci', float(I[n])), q)[-1]; q = lambda P, n, place, t=.010, two=True: out.append((col(plate(outline([(a, c, 0) for a, c in P], 0, 9), t, place, 9., 1), n), 0, two)); b = lambda x0, x1, y0, y1, z0, z1, n, two=True: out.append((col(geo.box(x1 - x0, y1 - y0, z1 - z0, .002, 0).xf(T4(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))), n), 0, two))
    if ONE: PT.coarse(q, b, out, col)
    else: small(q, b, out)
    f = PT.SIZE[2] * .955; r = np.array([.05, .12, .231]); W = PT.coarse_wheel() if hasattr(PT, 'coarse_wheel') else [(PT.tyre(20, 1), 'tyre'), (lathe([(.2450, f - .004), (.2430, f + .005), (.2270, f - .006), (.2160, f - .09)], 18), 'rim'), (lathe([(.2160, f - .09), (0, f - .09)], 18), 'dark')]; k_ = 1.5 if ONE and not D.HY else 1.
    for i in range(0 if hasattr(PT, 'coarse_wheel') else PT.NS): a = 2 * math.pi * i / PT.NS + .157; P = np.stack([f - .010 - PT.ARM(r), np.sin(a) * r, np.cos(a) * r], 1); t = np.stack([0 * r, np.cos(a) + 0 * r, -np.sin(a) + 0 * r], 1) * (np.array([.022, .012, .022]) * (k_ if PT.NS != 15 else .7))[:, None]; W.append((grid(np.stack([P - t, P + t])), 'rim'))
    for k in range(4):
        K = T4((D.TF / 2, D.RF, D.ZF if k < 2 else D.ZR))
        for m, n in W: m = m.xf(K); out.append((col(m if k % 2 else m.mirror(), n), PT.WH + k, False))
    return out
H = []
for m, b, two in cached('ghost', (*getattr(BD, 'SRC', ('shape.py', 'body.py')), 'parts.py', 'bake.py', '../car/geo.py', '../car/livery.py', *((f'../{OWN[ONE]}/parts1.py',) if ONE else ())), ghost):
    for x in (m, m.mirror()) if two else (m,): H.append(bone(x.copy(), b)); H[-1].fa = {}; H[-1].at = {k: a for k, a in H[-1].at.items() if k in ('ci', 'bone')}
g = join(H); g.at['ci'] = np.round(g.at['ci']); g.at['pl'] = np.array([m[2] for m in MATS])[g.at['ci'][:, 0].astype(int)][:, None]; g.at['ao'] = shade(g, [g], 160)[:, None]
save(NAME + '1.bin', dict(body=g), KEEP, palette=[m[1] for m in MATS], metal=[m[3] for m in MATS])
