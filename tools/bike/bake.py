#!/usr/bin/env python3
"""Bakes the race bike: python3 tools/bike/bake.py [--fast]   ->  assets/car/bike0.bin (hero), bike1.bin (ghost)"""
import os, sys, time, hashlib, pickle, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../car')]; OUT = os.environ.get('BIKE_OUT', os.path.join(HERE, '../../assets/car'))
import body as BD, mech as ME, fittings as CP, pack, trim, geo
from mech import *
from wheels import bone
FAST = '--fast' in sys.argv; CACHE = os.environ.get('CAR_CACHE', os.path.join(tempfile.gettempdir(), 'bike-bake')); os.makedirs(CACHE, exist_ok=True); T0 = time.time(); say = lambda *a: print('%6.1fs' % (time.time() - T0), *a, flush=True)
def cached(key, files, fn):
    h = hashlib.sha1((key + ''.join(open(p).read() for p in files)).encode()).hexdigest()[:16]; p = f'{CACHE}/{key}-{h}.pkl'
    if os.path.exists(p): return pickle.load(open(p, 'rb'))
    r = fn(); [os.remove(f'{CACHE}/{f}') for f in os.listdir(CACHE) if f.startswith(key + '-')]; pickle.dump(r, open(p, 'wb')); say(key); return r
FB, FM = [HERE + '/body.py', HERE + '/../car/geo.py', HERE + '/../car/livery.py'], [HERE + '/mech.py', HERE + '/../car/geo.py']
G = {k: [] for k in ('paint', 'carbon', 'trim', 'tyre', 'screen', 'clear')}
def add(group, m, bn, both=False, **at):
    w = m.at.get('w'); a, b = bn if isinstance(bn, tuple) else (bn, bn)
    for x in (m, m.mirror()) if both else (m,):
        x = bone(x.copy(), a, b, 0. if w is None else w[:, 0]); x.at.pop('w', 0); [x.set(k, v) for k, v in at.items()]; G[group].append(boxuv(x) if group == 'carbon' else x)
# ------------------------------------------------------------------ bodywork
skins = cached('skins' + 'F' * FAST, FB, lambda: BD.build(FAST)); P = []
for k, (m, studs) in skins.items():
    m = join([m, m.mirror()]); m.at['bone'] = np.tile([LEG if k == 'guard' else FRAME, LEG if k == 'guard' else FRAME, 0.], (len(m.v), 1)); P.append(m)
    if studs: add('trim', studs, FRAME, True)
paint = join(P); paint = BD.pictures(paint); paint.fa = {}; paint.at['ci'] = np.round(paint.at['ci']); G['paint'].append(paint)
cov = cached('covers' + 'F' * FAST, FB, lambda: BD.covers(FAST)); add('carbon', cov['hug'], ARM, True); add('trim', dye(cov['pad'], 'foam'), FRAME, True); add('trim', dye(cov['rframe'], 'satin'), FRAME, True); add('trim', cached('screws', FB, BD.screws), FRAME, True)
wall, floor = cached('slot', FB, lambda: BD.pocket(BD.COWL, (.02, .73, -.80), (.17, .84, -.56), BD.O_SLOT, .024)); add('trim', dye(wall, 'interior'), FRAME, True); floor.at['uv'] = region('mesh', np.stack([(floor.v[:, 0] - .02) / .14, (floor.v[:, 1] - .73) / .11], 1)); add('trim', floor, FRAME, True)      # air ducts beside the number
scr, top, foot = cached('bubble', FB, BD.screen); add('clear', scr, FRAME); e = sweep(top, ring(.0015, 4)); e.at['uv'] = np.tile([0., .25], (len(e.v), 1)); add('clear', e, FRAME); add('trim', dye(sweep(foot, ring(.0021, 4)), 'rubber'), FRAME); add('trim', join([BD.quick(foot[i] + (0, .0075, .003), scr.n.reshape(len(foot), -1, 3)[i, 1], .0048) for i in (4, 11, 25, 32)]), FRAME)
q = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1.)]); M_ = frame(CP.LAMP + CP.LN * .034, z=CP.LN, y=(0, 1, 0)); add('clear', Mesh(np.c_[q * .19, np.zeros(4)], [[0, 1, 2], [0, 2, 3]], np.tile([0, 0, 1.], (4, 1)), uv=q + (0, 3)).xf(M_), FRAME)      # glow of the rain light in the wet air
# ------------------------------------------------------------------ mechanical parts
for n in ('fork', 'controls', 'frame_', 'engine', 'radiator', 'exhaust', 'rear', 'rearsets'):
    for g, m, b, two in cached(n, FM, getattr(ME, n)): add(g, m, b, two)
for g, m, b, two in cached('fittings', FB + FM + [HERE + '/fittings.py'], CP.parts): add(g, m, b, two)
for f in (True, False):
    w, s = (WF, SF) if f else (WR, SR); add('tyre', ME.tyre(f, 64), w); spk, brl = cached(f'rim{int(f)}', FM, lambda: ME.rim(f)); add('trim', spk, s); add('trim', brl, w); bl = ME.rim_blur(f); bl.at['uv'] = np.c_[bl.at.pop('cov'), np.ones(len(bl.v))]; add('clear', bl, w)
    for m, gl in zip(ME.disc(f), (1. if f else 3., 0.)): add('trim', m, w, f, glow=gl)
M = {k: join(v) for k, v in G.items() if v}; [setattr(m, 'fa', {}) for m in M.values()]; say('parts', {k: m.tris for k, m in M.items()}, 'total', sum(m.tris for m in M.values()))
if '--stats' in sys.argv:
    print({k: 2 * m.tris for k, (m, s) in skins.items()})
# ------------------------------------------------------------------ ambient occlusion: the bind pose is the pose of rest
AXLE = {WF: (RF, ZF), SF: (RF, ZF), WR: (RR, ZR), SR: (RR, ZR)}
def shade(m, occ, rays):
    a = np.clip(geo.ao(m.v, m.n, occ, rays), 0, 1) ** .85; b = m.at['bone'][:, 0].astype(int)
    for k, (y, z) in AXLE.items():
        w = b == k
        if w.any(): key = np.stack([np.round(np.hypot(m.v[w, 1] - y, m.v[w, 2] - z) * 400), np.round(m.v[w, 0] * 400), np.round(m.n[w, 0] * 3)], 1); i = np.unique(key, axis=0, return_inverse=True)[1].ravel(); a[w] = (np.bincount(i, a[w]) / np.bincount(i))[i]
    return a
def split_dark(m, occ, thr, short=.030, rounds=2):
    """Occlusion lives in the vertices: split edges whose middle is not the average of their ends."""
    for _ in range(rounds):
        a = geo.ao(m.v, m.n, occ, 64) ** .85; e = np.unique(np.sort(np.r_[m.f[:, [0, 1]], m.f[:, [1, 2]], m.f[:, [2, 0]]], 1), axis=0); e = e[np.linalg.norm(m.v[e[:, 0]] - m.v[e[:, 1]], axis=1) > short]; i, j = e.T; n = m.n[i] + m.n[j]; n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; hit = np.abs(geo.ao((m.v[i] + m.v[j]) / 2, n, occ, 64) ** .85 - (a[i] + a[j]) / 2) > thr
        q = np.round(m.v / 2e-6).astype(np.int64); p, r = q[i], q[j]; s = np.array([tuple(x) > tuple(y) for x, y in zip(p, r)], bool); p[s], r[s] = r[s], p[s].copy(); g = np.unique(np.c_[p, r], axis=0, return_inverse=True)[1].ravel(); h = np.bincount(g, hit) > 0
        if not h.any(): break
        m = split_edges(m, e[h[g]])
    return m
occ = [M[k] for k in ('paint', 'carbon', 'trim', 'tyre')]
if not FAST: M['paint'] = split_dark(M['paint'], occ, .12, .024, 3); say('split', M['paint'].tris)
for k in ('paint', 'carbon', 'trim', 'tyre'): M[k].at['ao'] = (np.full(len(M[k].v), 1.) if '--noao' in sys.argv else shade(M[k], occ, 48 if FAST else 256))[:, None]
M['trim'].at['pl'] = M['trim'].at['glow'] / 255; say('ao')
if '--keep' in sys.argv: pickle.dump(M, open(CACHE + '/final.pkl', 'wb'))      # for checks
def save(name, M, keep, **head):
    ms = []
    for k, m in M.items(): m.at = {a: m.at[a] for a in keep[k]}; ms.append((k, weld(m)))
    raw, z = pack.write(os.path.join(OUT, name), ms, head); say(name, raw, z, {k: (m.tris, len(m.v)) for k, m in ms}, 'total', sum(m.tris for _, m in ms))
KEEP = dict(paint=('uv', 'ao', 'pl', 'ci', 'bone'), carbon=('uv', 'ao', 'bone'), trim=('uv', 'ao', 'pl', 'bone'), tyre=('uv', 'ao', 'bone'), screen=('uv', 'bone'), clear=('uv', 'bone'), bike=('uv', 'ao', 'pl', 'ci', 'bone'))
save('bike0.bin', M, KEEP, palette=[v[0] for v in BD.SLOT.values()], metal=[v[1] for v in BD.SLOT.values()], decals=CL.ATLAS, trim=dict(size=trim.SIZE, per=trim.PER, cell=trim.CELL, sw=trim.SW, reg=trim.REG, stk=trim.STK))

# ------------------------------------------------------------------ ghost
import ghost as GH
H = []
for m, b, two in GH.build(skins, cov, scr, floor.v.mean(0)):
    for x in (m, m.mirror()) if two else (m,): x.at = dict(ci=x.at['ci']); x.fa = {}; H.append(bone(x, b))
g = join(H); g.fa = dict(part=np.zeros(len(g.f), np.int64)); g = BD.pictures(join([boxmark(g)])) if False else g; g.at['uv'] = np.tile([.9999, .0001], (len(g.v), 1)); g.at['pl'] = np.array([m[1] for m in GH.MATS])[g.at['ci'][:, 0].astype(int)][:, None]; g.fa = {}; g.at['ao'] = shade(g, [g], 48 if FAST else 192)[:, None]
save('bike1.bin', dict(bike=g), KEEP, palette=[m[0] for m in GH.MATS], metal=[m[2] for m in GH.MATS], decals=CL.ATLAS)
