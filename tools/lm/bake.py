#!/usr/bin/env python3
"""Bakes the body of the endurance car: python3 tools/lm/bake.py [--fast]   ->  assets/car/lm0.bin (hero), lm1.bin (ghost). The cabin has its own baker (cabin_bake.py)."""
import os, sys, time, hashlib, pickle, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../car')]; OUT = os.environ.get('LM_OUT', os.path.join(HERE, '../../assets/car'))
import body as BD, rims as RM, fittings as FT, pack, trim, geo, livery as CL
from body import *
FAST = '--fast' in sys.argv; CACHE = os.environ.get('LM_CACHE', os.path.join(tempfile.gettempdir(), 'lm-bake')); os.makedirs(CACHE, exist_ok=True); T0 = time.time(); say = lambda *a: print('%6.1fs' % (time.time() - T0), *a, flush=True)
def cached(key, files, fn):
    h = hashlib.sha1((key + ''.join(open(p).read() for p in files)).encode()).hexdigest()[:16]; p = f'{CACHE}/{key}-{h}.pkl'
    if os.path.exists(p): return pickle.load(open(p, 'rb'))
    r = fn(); [os.remove(f'{CACHE}/{f}') for f in os.listdir(CACHE) if f.startswith(key + '-')]; pickle.dump(r, open(p + '.tmp', 'wb')); os.replace(p + '.tmp', p); say(key); return r
F_ = 'F' * FAST; FB = [HERE + '/' + f for f in ('shape.py', 'body.py', 'dims.py', '../car/geo.py', '../car/livery.py')]; FW = [HERE + '/' + f for f in ('rims.py', 'dims.py', '../car/geo.py')]
G = {k: [] for k in ('paint', 'carbon', 'trim', 'tyre', 'clear')}
def half(m):
    """Right half with its border exactly on the middle plane (else both halves overlap there by some mm)."""
    m = m.copy(); i = (m.v[:, 0] < 0) & (m.v[:, 0] > -.010); m.v[i, 0] = 0; k = (m.v[m.f][:, :, 0] == 0).all(1); return m.pick(~k) if k.any() else m
def add(group, m, bn=0, both=True, glow=0):
    if both: m = half(m)
    for x in (m, m.mirror()) if both else (m,):
        x = RM.bone(x.copy(), bn); x.fa = {}
        if group == 'trim': x.set('glow', float(glow))
        x.at = {k: a for k, a in x.at.items() if k in ('uv', 'bone', 'glow', 'ci', 'pl')}
        G[group].append(boxuv(x) if group == 'carbon' else x)
dye = lambda m, n: (m.set('uv', sw(n)), m)[1]
sk, studs = cached('skin' + F_, FB, lambda: BD.skin(FAST)); gl = cached('glass' + F_, FB, lambda: BD.glass(FAST)); li = cached('lining' + F_, FB, lambda: BD.lining(FAST)); ho = cached('houses' + F_, FB, lambda: BD.houses(FAST))
sk = half(sk); painted = [BD.one_side(sk, True), BD.one_side(sk, False).mirror()]; add('trim', studs)          # the lower panels in front of the rear wheels differ
for n, k in (('screen', 0.), ('side', 0.), ('cover', 2.)): gl[n].at['uv'] = np.tile([0., k], (len(gl[n].v), 1)); add('clear', gl[n])
add('trim', dye(li, 'liner')); [add('trim', dye(m, 'interior')) for m in ho]
fit = cached('fittings' + F_, FB + [HERE + '/fittings.py'], lambda: FT.parts(FAST))
for g, m, bn, glow, both, *col in fit:
    if g.startswith('paint'): m = FT.tint(m, col[0]); m.fa['part'] = np.full(len(m.f), CL.PART[g[6:]]); m = half(m) if both else m; painted.append(join([m, m.mirror()]) if both else m)
    elif 'w' in m.at:
        for x, k in ((m, RM.UP + 3), (m.mirror(), RM.UP + 2)): x = x.copy(); w = x.at.pop('w'); x.at['bone'] = np.c_[np.zeros(len(w)), np.full(len(w), float(k)), w]; x.set('glow', 0.); G['trim'].append(x)
    else: add(g, m, bn, both, glow)
for g, m, b, glow in cached('wheels' + F_, FW, lambda: RM.parts(FAST)): add(g, m, b, False, glow)
for m in painted: m.at = {k: a for k, a in m.at.items() if k in ('ci', 'pl')}
paint = join(painted); paint = BD.pictures(paint) if hasattr(BD, 'pictures') else paint
if 'uv' not in paint.at: paint.at['uv'] = np.tile([.9999, .0001], (len(paint.v), 1))
paint.at['ci'] = np.round(paint.at['ci']); add('paint', paint, both=False)
M = {k: join(v) for k, v in G.items() if v}; say('parts', {k: m.tris for k, m in M.items()}, 'total', sum(m.tris for m in M.values()))
AXLE = {b + i: (D.RF if i < 2 else D.RR, D.ZF if i < 2 else D.ZR) for b in (RM.WH, RM.SP) for i in range(4)}
def shade(m, occ, rays):
    a = np.clip(geo.ao(m.v, m.n, occ, rays), 0, 1) ** .85; b = m.at['bone'][:, 0].astype(int)
    for k, (y, z) in AXLE.items():
        w = b == k
        if w.any(): key = np.stack([np.round(np.hypot(m.v[w, 1] - y, m.v[w, 2] - z) * 400), np.round(m.v[w, 0] * 400), np.round(m.n[w, 0] * 3)], 1); i = np.unique(key, axis=0, return_inverse=True)[1].ravel(); a[w] = (np.bincount(i, a[w]) / np.bincount(i))[i]
    return a
occ = [M[k] for k in ('paint', 'carbon', 'trim', 'tyre') if k in M]
for k in ('paint', 'carbon', 'trim', 'tyre'):
    if k in M: M[k].at['ao'] = shade(M[k], occ, 32 if FAST else 224)[:, None]
M['trim'].at['pl'] = M['trim'].at['glow'] / 255; say('ao')
def save(name, M, keep, **head):
    ms = []
    for k, m in M.items(): m.at = {a: m.at[a] for a in keep[k]}; ms.append((k, weld(m)))
    p = os.path.join(OUT, name); raw, z = pack.write(p + '.tmp', ms, head); os.replace(p + '.tmp', p); say(name, raw, z, {k: (m.tris, len(m.v)) for k, m in ms}, 'total', sum(m.tris for _, m in ms))
KEEP = dict(paint=('uv', 'ao', 'pl', 'ci', 'bone'), carbon=('uv', 'ao', 'bone'), trim=('uv', 'ao', 'pl', 'bone'), tyre=('uv', 'ao', 'bone'), clear=('uv', 'bone'), body=('ao', 'pl', 'ci', 'bone'))
save('lm0.bin', M, KEEP, palette=[v[0] for v in BD.SLOT.values()], metal=[v[1] for v in BD.SLOT.values()], decals=CL.ATLAS, cabin=D.CABIN, trim=dict(size=trim.SIZE, per=trim.PER, cell=trim.CELL, sw=trim.SW, reg=trim.REG, stk=trim.STK))

pickle.dump({k: dict(v=m.v, f=m.f, n=m.n, bone=m.at['bone'], uv=m.at.get('uv')) for k, m in M.items()}, open(CACHE + '/last.pkl.tmp', 'wb')); os.replace(CACHE + '/last.pkl.tmp', CACHE + '/last.pkl')      # for check.py

# ------------------------------------------------------------------ ghost
import ghost as GH
H = []
for m, b, two in cached('ghost' + F_, FB + FW + [HERE + '/ghost.py'], lambda: GH.build(FAST)):
    for x in (m, m.mirror()) if two else (m,): H.append(RM.bone(x.copy(), b)); H[-1].fa = {}
g = join(H); g.at['ci'] = np.round(g.at['ci']); g.at['pl'] = np.array([m[2] for m in GH.MATS])[g.at['ci'][:, 0].astype(int)][:, None]; g.at['ao'] = shade(g, [g], 32 if FAST else 160)[:, None]
save('lm1.bin', dict(body=g), KEEP, palette=[m[1] for m in GH.MATS], metal=[m[3] for m in GH.MATS])
