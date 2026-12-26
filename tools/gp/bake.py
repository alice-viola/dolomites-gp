#!/usr/bin/env python3
"""Bakes the 500: python3 tools/gp/bake.py [--fast]   ->  assets/car/gp0.bin (hero), gp1.bin (ghost). Same steps as tools/bike/bake.py."""
import os, sys, time, hashlib, pickle, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); BIKE, CAR = os.path.join(HERE, '../bike'), os.path.join(HERE, '../car'); sys.path[:0] = [HERE, BIKE, CAR]; OUT = os.environ.get('GP_OUT', os.path.join(HERE, '../../assets/car')); os.makedirs(OUT, exist_ok=True)
import gpbody as GB, gpmech as GM, pack, trim, geo
from gpmech import *
from wheels import bone
FAST = '--fast' in sys.argv; CACHE = os.environ.get('GP_CACHE', os.path.join(tempfile.gettempdir(), 'gp-bake')); os.makedirs(CACHE, exist_ok=True); T0 = time.time(); say = lambda *a: print('%6.1fs' % (time.time() - T0), *a, flush=True)
def cached(key, files, fn):
    h = hashlib.sha1((key + ''.join(open(p).read() for p in files)).encode()).hexdigest()[:16]; p = f'{CACHE}/{key}-{h}.pkl'
    if os.path.exists(p): return pickle.load(open(p, 'rb'))
    r = fn(); [os.remove(f'{CACHE}/{f}') for f in os.listdir(CACHE) if f.startswith(key + '-')]; pickle.dump(r, open(p, 'wb')); say(key); return r
FB, FM = [HERE + '/gpbody.py', BIKE + '/body.py', CAR + '/geo.py', CAR + '/livery.py'], [HERE + '/gpmech.py', BIKE + '/mech.py', CAR + '/geo.py']
G = {k: [] for k in ('paint', 'carbon', 'trim', 'tyre', 'screen', 'clear')}
def add(group, m, bn, both=False, **at):
    w = m.at.get('w'); a, b = bn if isinstance(bn, tuple) else (bn, bn)
    for x in (m, m.mirror()) if both else (m,):
        x = bone(x.copy(), a, b, 0. if w is None else w[:, 0]); x.at.pop('w', 0); [x.set(k, v) for k, v in at.items()]; G[group].append(boxuv(x) if group == 'carbon' else x)
# ------------------------------------------------------------------ bodywork
skins = cached('skins' + 'F' * FAST, FB, lambda: GB.build(FAST)); P = []
for k, (m, studs) in skins.items():
    m = join([m, m.mirror()]); m.at['bone'] = np.tile([FRAME, FRAME, 0.], (len(m.v), 1)); P.append(m)
    if studs: add('trim', studs, FRAME, True)
paint = GB.pictures(join(P)); paint.fa = {}; paint.at['ci'] = np.round(paint.at['ci']); G['paint'].append(paint)
cov = cached('covers' + 'F' * FAST, FB, lambda: GB.covers(FAST)); add('carbon', cov['hug'], ARM, True); add('carbon', cov['guard'], LEG, True); add('carbon', cov['side'], LEG, True); add('carbon', cov['panel'], FRAME, True); add('trim', dye(cov['pad'], 'foam'), FRAME, True); add('trim', dye(cov['cush'], 'foam'), FRAME, True); add('trim', cached('screws', FB, GB.screws), FRAME, True)
for i, (wall, floor) in enumerate(cached('ducts', FB, GB.ducts)): add('trim', dye(wall, 'interior'), FRAME, True); add('trim', dye(floor, 'hole' if i == 0 else 'interior'), FRAME, True)
scr, top, foot = cached('bubble', FB, GB.screen); add('clear', scr, FRAME); e = sweep(top, ring(.0015, 4)); e.at['uv'] = np.tile([0., .25], (len(e.v), 1)); add('clear', e, FRAME); add('trim', dye(sweep(foot, ring(.0021, 4)), 'rubber'), FRAME); add('trim', join([BD.quick(foot[i] + (0, .0085, .002), scr.n.reshape(len(foot), -1, 3)[i, 1], .0048) for i in (5, 12, 24, 31)]), FRAME)
q = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1.)]); M_ = frame(GM.LAMP + GM.LN * .034, z=GM.LN, y=(0, 1, 0)); add('clear', Mesh(np.c_[q * .17, np.zeros(4)], [[0, 1, 2], [0, 2, 3]], np.tile([0, 0, 1.], (4, 1)), uv=q + (0, 3)).xf(M_), FRAME)      # glow of the rain light in the wet air
# ------------------------------------------------------------------ mechanical parts
for n in ('fork', 'controls', 'frame_', 'hoses', 'engine', 'radiator', 'exhaust', 'rear', 'rearsets'):
    for g, m, b, two in cached(n, FM, getattr(GM, n)): add(g, m, b, two)
for g, m, b, two in cached('fittings', FB + FM, GM.fittings): add(g, m, b, two)
for f in (True, False):
    w, s = (WF, SF) if f else (WR, SR); add('tyre', ME.tyre(f, 64), w); spk, brl = cached(f'rim{int(f)}', FM, lambda: GM.rim(f)); add('trim', spk, s); add('trim', brl, w); bl = GM.rim_blur(f); bl.at['uv'] = np.c_[bl.at.pop('cov'), np.ones(len(bl.v))]; add('clear', bl, w)
    for m, gl in zip(GM.disc_front() if f else ME.disc(f), (1. if f else 3., 0.)): add('trim', m, w, f, glow=gl)
M = {k: join(v) for k, v in G.items() if v}; [setattr(m, 'fa', {}) for m in M.values()]; say('parts', {k: m.tris for k, m in M.items()}, 'total', sum(m.tris for m in M.values()))
if '--stats' in sys.argv: print({k: 2 * m.tris for k, (m, s) in skins.items()}, {k: 2 * m.tris for k, m in cov.items()}, {n: sum(m.tris * (1 + two) for g, m, b, two in cached(n, FM, getattr(GM, n))) for n in ('fork', 'controls', 'frame_', 'hoses', 'engine', 'radiator', 'exhaust', 'rear', 'rearsets')}, {f'rim{int(f)}': sum(m.tris for m in GM.rim(f)) for f in (True, False)})
# ------------------------------------------------------------------ faces nobody can ever see: no ray leaves them, judged only by what is fixed to the frame (fork, wheels and arm move)
@geo.njit(parallel=True, cache=False)
def _open(P, N, tri, idx, bx, kid, nr):
    out = np.zeros(P.shape[0], np.uint8)
    for i in geo.prange(P.shape[0]):
        n = N[i]; s = 1. if n[2] >= 0 else -1.; a = -1. / (s + n[2]); b = n[0] * n[1] * a; t1 = np.array([1 + s * n[0] * n[0] * a, s * b, -s * n[0]]); t2 = np.array([b, s + n[1] * n[1] * a, -n[1]]); d = np.empty(3); ph = (i * .6180339887) % 1. * 6.283185
        for q in range(4):
            c = (P[i, 0] + P[i, 1] + P[i, 2]) / 3; o = c + n * 4e-4 if q == 3 else c + (P[i, q] - c) * .86 + n * 4e-4
            for k in range(nr):
                u = (k + .5) / nr; r = math.sqrt(1 - (1 - u) ** 2); z = 1 - u; x = r * math.cos(k * 2.399963229728653 + ph + q); y = r * math.sin(k * 2.399963229728653 + ph + q)
                for e in range(3): d[e] = t1[e] * x + t2[e] * y + n[e] * z
                if not geo._hit(o, d, tri, idx, bx, kid, 1e-5, 3.): out[i] = 1; break
            if out[i]: break
    return out
def cull(m, fixed, nr):
    tri = np.concatenate([q.v[q.f][(q.at['bone'][q.f][:, :, :2] == FRAME).all((1, 2))] for q in fixed]); idx, bx, kid = geo._bvh(tri); k = np.nonzero((m.at['bone'][m.f][:, :, :2] == FRAME).all((1, 2)))[0]; T = np.ascontiguousarray(m.v[m.f[k]]); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    keep = np.ones(len(m.f), bool); keep[k] = _open(T, n, tri, idx, bx, kid, nr) > 0; u, i = np.unique(m.f[keep], return_inverse=True); q = Mesh(m.v[u], i.reshape(-1, 3), m.n[u]); q.at = {a: v[u] for a, v in m.at.items()}; q.fa = {}; return q
if '--noao' not in sys.argv: M['trim'] = cull(M['trim'], [M[k] for k in ('paint', 'carbon', 'trim')], 90 if FAST else 220); say('without hidden faces', M['trim'].tris)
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
M['trim'].at['pl'] = M['trim'].at['glow'] / 255; say('ao'); pickle.dump(M, open(CACHE + '/final.pkl', 'wb'))      # the last one is kept for the checks
def save(name, M, keep, **head):
    ms = []
    for k, m in M.items(): m.at = {a: m.at[a] for a in keep[k]}; ms.append((k, weld(m)))
    tmp = os.path.join(OUT, '.' + name + '.new'); raw, z = pack.write(tmp, ms, head); os.replace(tmp, os.path.join(OUT, name)); say(name, raw, z, {k: (m.tris, len(m.v)) for k, m in ms}, 'total', sum(m.tris for _, m in ms))
KEEP = dict(paint=('uv', 'ao', 'pl', 'ci', 'bone'), carbon=('uv', 'ao', 'bone'), trim=('uv', 'ao', 'pl', 'bone'), tyre=('uv', 'ao', 'bone'), screen=('uv', 'bone'), clear=('uv', 'bone'), bike=('uv', 'ao', 'pl', 'ci', 'bone')); PALS = lambda S: dict(palette=[v[0] for v in S], metal=[v[1] for v in S])
save('gp0.bin', M, KEEP, **PALS(GB.SLOT.values()), decals=CL.ATLAS, trim=dict(size=trim.SIZE, per=trim.PER, cell=trim.CELL, sw=trim.SW, reg=trim.REG, stk=trim.STK), exhaust=[[*(GM.END(c) * (s, 1, 1))] for s in (1, -1) for c in (GM.CAN_U, GM.CAN_L)], exhaustDir=[[*((c[1] - c[0]) / np.linalg.norm(c[1] - c[0]) * (s, 1, 1))] for s in (1, -1) for c in (GM.CAN_U, GM.CAN_L)], lamp=[*(GM.LAMP + GM.LN * .003)])
if '--noghost' in sys.argv: sys.exit()
# ------------------------------------------------------------------ ghost
import gpghost as GH
H = []
for m, b, two in GH.build(skins, cov, scr):
    for x in (m, m.mirror()) if two else (m,): x.at = dict(ci=x.at['ci']); x.fa = {}; H.append(bone(x, b))
g = join(H); g.at['uv'] = np.tile([.9999, .0001], (len(g.v), 1)); g.at['pl'] = np.array([m[1] for m in GH.MATS])[g.at['ci'][:, 0].astype(int)][:, None]; g.fa = {}; g.at['ao'] = shade(g, [g], 48 if FAST else 192)[:, None]
save('gp1.bin', dict(bike=g), KEEP, palette=[m[0] for m in GH.MATS], metal=[m[2] for m in GH.MATS], decals=CL.ATLAS)
