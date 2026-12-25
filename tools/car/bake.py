#!/usr/bin/env python3
"""Bakes the car: python3 tools/car/bake.py [--fast]   ->  assets/car/car0.bin (hero), car1.bin (ghost)"""
import sys, os, time, hashlib, pickle, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); OUT = os.path.join(HERE, '../../assets/car')
import numpy as np
import geo, pack, trim, body, aero, wheels, cockpit, livery, coarse
from geo import *
from trim import sw, region
from wheels import B, bone
FAST = '--fast' in sys.argv; CACHE = os.environ.get('CAR_CACHE', os.path.join(tempfile.gettempdir(), 'car-bake')); os.makedirs(CACHE, exist_ok=True); T0 = time.time()
def say(*a): print('%6.1fs' % (time.time() - T0), *a, flush=True)
def cached(key, deps, fn):
    """Disk cache keyed by the source text of the modules a part depends on."""
    h = hashlib.sha1((key + ''.join(open(os.path.join(HERE, d + '.py')).read() for d in ('geo', 'trim', *deps))).encode()).hexdigest()[:16]; p = f'{CACHE}/{key}-{h}.pkl'
    if os.path.exists(p): return pickle.load(open(p, 'rb'))
    r = fn(); [os.remove(f'{CACHE}/{f}') for f in os.listdir(CACHE) if f.startswith(key + '-')]; pickle.dump(r, open(p, 'wb')); say(key); return r

G = {k: [] for k in ('paint', 'carbon', 'trim', 'tyre', 'cloth', 'helmet', 'screen', 'blur')}
DEC = dict(carbon=2.6e-4, trim=2.2e-4, cloth=4e-4)
def slim(m, group, err):
    """Decimate one part: swatch UVs are constant, carbon and cloth get box UVs, everything else is left alone."""
    uv = m.at.get('uv'); flat = uv is not None and np.ptp(uv, axis=0).max() < 1e-6; rest_ = {k: a for k, a in m.at.items() if k not in ('uv',)}
    if any(np.ptp(a, axis=0).max() > 1e-6 for a in rest_.values()) or not (flat or group in ('carbon', 'cloth')): return boxuv(m) if group in ('carbon', 'cloth') else m
    r = decimate(m, err) if err else m
    if group in ('carbon', 'cloth'): r = boxuv(r)
    else: r.set('uv', uv[0])
    for k, a in rest_.items(): r.set(k, a[0])
    return r
STAT = {}; RAW = []         # RAW: untouched parts for the coarse model
def add(group, m, bn=0, dec=None, left=None, raw=True, **at):
    if isinstance(m, (list, tuple)): [add(group, x, bn, dec, left, raw, **at) for x in m]; return
    if m is None or not len(m.f): return
    if raw: RAW.append((group, m, (bn, left), at))
    m = m.copy()
    if group in DEC and 'cov' not in m.at: m = slim(m, group, DEC[group] if dec is None else dec)
    if 'bone' not in m.at: bone(m, bn)
    for k, v in at.items(): m.set(k, v)
    G[group].append(m); k = f'{group}/{sys._getframe(1).f_lineno if sys._getframe(1).f_code.co_name == "<module>" else sys._getframe(2).f_lineno}'; STAT[k] = STAT.get(k, 0) + m.tris
def both(group, m, bones=(0, 0), raw=True, **at):
    """Add a right-hand part and its mirror image; bones = (right, left)."""
    for x in (m if isinstance(m, (list, tuple)) else [m]): add(group, x, bones[0], left=bones[1], raw=raw, **at); add(group, x.mirror(), bones[1], raw=False, **at)

# ------------------------------------------------------------------ bodywork and painted parts
skin, inner, studs = cached('body' + ('F' if FAST else ''), ['body', 'livery'], lambda: livery.body_paint(.0036 if FAST else .0026, 4.5e-4))
# cockpit walls look inwards, inlet walls outwards
c = inner.v[inner.f].mean(1); nx = inner.n[inner.f].mean(1)[:, 0]; tub = (np.abs(c[:, 0]) < .30) & (c[:, 1] > .15) & (c[:, 2] < .40) & ~((c[:, 0] > .20) & (nx > -.2) & (c[:, 2] > -.60)); ducts = inner.pick(~tub).set('uv', sw('interior')); both('paint', skin, raw=False); both('carbon', inner.pick(tub), dec=0, raw=False); both('trim', ducts, dec=0, raw=False); both('trim', studs)
def painted(ms):
    out = []
    for m in ms: k = [n for n, i in livery.PART.items() if i == int(m.at['part'][0, 0])][0]; out.append(livery.part_paint(m, k))
    return out
for name in ('front_wing', 'rear_wing', 'floor', 'boards', 'pods', 'gearbox', 'exhausts', 'edges'):
    r = cached(name, ['aero', 'wheels', 'livery'], lambda: {g: painted(ms) if g == 'paint' else ms for g, ms in getattr(aero, name)().items()})
    for g, ms in r.items(): add(g, ms, **(dict(thin=1) if name == 'edges' else {}))
# ------------------------------------------------------------------ wheels: authored in the wheel frame
rest = {i: np.eye(4) for i in range(25)}
for i, (c, cam) in {5: (wheels.CF * [-1, 1, 1], -wheels.CAMBER_F), 6: (wheels.CF, wheels.CAMBER_F), 19: (wheels.CR * [-1, 1, 1], -wheels.CAMBER_R), 20: (wheels.CR, wheels.CAMBER_R)}.items(): rest[i] = T4(c, rz=-cam)
for w, u in ((7, 5), (8, 6), (9, 19), (10, 20)): rest[w] = rest[w + 14] = rest[u]
rest[13] = cockpit.wheel_rest(); rest[14] = T4(cockpit.HEAD)
for rear in (0, 1):
    W = wheels.WR if rear else wheels.WF; ty = cached(f'tyre{rear}', ['wheels'], lambda: wheels.tyre(W, 54)); spk, rm = cached(f'rim{rear}', ['wheels'], lambda: wheels.rim(rear)); bd = wheels.blur_disc(rear); disc, bell, drum, cal = cached(f'brake{rear}', ['wheels'], lambda: wheels.brake(rear)); wr, wl, ur, ul = (10, 9, 20, 19) if rear else (8, 7, 6, 5)
    tl = ty.mirror(); tl.at['uv'][:, 0] = 1 - tl.at['uv'][:, 0]; add('tyre', ty, wr); add('tyre', tl, wl); both('trim', rm, (wr, wl)); both('trim', spk, (wr + 14, wl + 14)); both('blur', bd, (wr, wl))
    disc = disc.copy(); d2 = disc.mirror(); add('trim', disc, wr, glow=4 if rear else 2); add('trim', d2, wl, glow=3 if rear else 1); both('trim', bell, (wr, wl)); both('carbon', drum, (ur, ul)); both('trim', cal, (ur, ul)); both('carbon', aero.scoop(rear), (ur, ul)); both('trim', cached(f'upright{rear}', ['wheels'], lambda: wheels.upright(rear)), (ur, ul))
for m, k in wheels.suspension():
    w = m.at.pop('w')[:, 0]; tr = 'trim' in m.at
    if tr: m.at.pop('trim')
    r, l = {'c': (B['cFR'], B['cFL']), 't': (B['tFR'], B['tFL'])}.get(k, (B['cRR'], B['cRL'])); add('trim' if tr else 'carbon', bone(m.copy(), 0, r, w), raw=False); add('trim' if tr else 'carbon', bone(m.mirror(), 0, l, w), raw=False)
# ------------------------------------------------------------------ cockpit
P = livery.PAL
sh, vis, hin = cached('helmet', ['cockpit', 'wheels', 'livery'], cockpit.helmet); sh.at.pop('pl', 0); add('helmet', sh, 14); add('helmet', vis, 14, ci=P['visor'], pl=1); add('cloth', hin, 14, ci=P['suitdark']); add('trim', cached('seal', ['cockpit', 'wheels', 'aero'], cockpit.visor_seal), 14, raw=False)
st, sf, hands, scr = cached('steering', ['cockpit', 'wheels'], cockpit.steering); add('trim', st, 13); [add('cloth', m, 13, ci=P['suede']) for m, _ in sf]; add('cloth', hands, 13, ci=P['glove']); add('screen', scr, 13)
to, ua, fa, belt = cached('driver', ['cockpit', 'wheels', 'livery'], cockpit.driver); add('cloth', to, 0, ci=P['suit']); [add('cloth', ua, b) for b in (15, 16)]; [add('cloth', fa, b) for b in (17, 18)]; add('cloth', belt, 0, ci=P['belt'])
add('cloth', cached('collar', ['cockpit', 'body', 'wheels'], cockpit.collar), 0, dec=2.4e-4, ci=P['pad']); add('trim', cached('hans', ['cockpit', 'wheels'], cockpit.hans), 0)
h, g, s = cached('mirror', ['cockpit', 'wheels'], cockpit.mirror); both('paint', livery.part_paint(h, 'mirror')); both('trim', g, lit=1); both('carbon', s)
# rest pose of the arms (two-bone IK, same maths as the runtime)
def ik(S, W, L1, L2, pole=np.array([0, -1., .12])):
    d = W - S; L = min(np.linalg.norm(d), (L1 + L2) * .999); d /= np.linalg.norm(d); a = (L1 * L1 - L2 * L2 + L * L) / (2 * L); hh = np.sqrt(max(L1 * L1 - a * a, 0)); p = pole - (pole @ d) * d; p /= np.linalg.norm(p); return S + d * a + p * hh
for b1, b2, sx in ((16, 18, 1), (15, 17, -1)):
    S = cockpit.SHOULDER * [sx, 1, 1]; Wp = (rest[13] @ np.r_[cockpit.WRIST * [sx, 1, 1], 1])[:3]; E = ik(S, Wp, cockpit.L1, cockpit.L2); rest[b1] = frame(S, x=np.cross(E - S, [0, 0, 1.]), y=E - S); rest[b2] = frame(E, x=np.cross(Wp - E, [0, 0, 1.]), y=Wp - E)
if '--stats' in sys.argv: src = open(__file__).read().split('\n'); [print(f'{v:7d} {k:12s} {src[int(k.split("/")[1]) - 1][:110]}') for k, v in sorted(STAT.items(), key=lambda q: -q[1])]
say('parts', {k: sum(m.tris for m in v) for k, v in G.items()}); [setattr(m, 'fa', {}) for k, v in G.items() if k != 'paint' for m in v]
M = {k: join(v) for k, v in G.items() if v}; M['paint'] = livery.decals(M['paint']); M['paint'].fa = {}; say('decals', M['paint'].tris)

# ------------------------------------------------------------------ ambient occlusion in the rest pose
def posed(m):
    b = m.at['bone']; v = np.zeros_like(m.v); n = np.zeros_like(m.v)
    for c, w in ((0, 1 - b[:, 2]), (1, b[:, 2])):
        for i in np.unique(b[:, c]).astype(int): s = b[:, c] == i; R = rest[i]; v[s] += w[s, None] * (m.v[s] @ R[:3, :3].T + R[:3, 3]); n[s] += w[s, None] * (m.n[s] @ R[:3, :3].T)
    return Mesh(v, m.f, n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None])
def solid(m): p = posed(m); p.f = p.f[m.at['thin'][p.f[:, 0], 0] == 0] if 'thin' in m.at else p.f; return p      # beads and frames would blacken what they cover
def ao_refine(m, occ, thr, short=.028, rounds=3):
    """Occlusion lives in the vertices: split edges whose middle is not the average of their ends, otherwise dark corners bleed over big triangles."""
    for _ in range(rounds):
        P = posed(m); a = geo.ao(P.v, P.n, occ, 64) ** .85; e = np.unique(np.sort(np.r_[m.f[:, [0, 1]], m.f[:, [1, 2]], m.f[:, [2, 0]]], 1), axis=0); i, j = e.T; b = m.at['bone']; L = np.linalg.norm(m.v[i] - m.v[j], axis=1)
        e = e[(L > short) & (b[i] == b[j]).all(1)]; i, j = e.T; n = P.n[i] + P.n[j]; n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; d = np.abs(geo.ao((P.v[i] + P.v[j]) / 2, n, occ, 64) ** .85 - (a[i] + a[j]) / 2) > thr
        q = np.round(m.v / 2e-6).astype(np.int64); p, r = q[i], q[j]; s = np.array([tuple(x) > tuple(y) for x, y in zip(p, r)], bool); p[s], r[s] = r[s], p[s].copy(); _, g = np.unique(np.c_[p, r], axis=0, return_inverse=True); g = g.ravel(); hit = np.bincount(g, d) > 0      # both copies of a seam edge or none
        if not hit.any(): break
        m = split_edges(m, e[hit[g]])
    return m
def occlude(M, rays):
    """Writes `ao`. Spinning parts keep only what is constant around the axle; lit parts (mirror glass) are not darkened by their own housing."""
    PM = {k: posed(m) for k, m in M.items()}; occ = [solid(m) for k, m in M.items() if k not in ('blur', 'screen')]; spin = [7, 8, 9, 10, 21, 22, 23, 24]
    for k, m in M.items():
        a = geo.ao(PM[k].v, PM[k].n, occ, rays); b = m.at['bone'][:, 0].astype(int); w = np.isin(b, spin) & (m.at['bone'][:, 2] == 0)
        if w.any(): r = np.round(np.hypot(m.v[:, 1], m.v[:, 2]) * 400); key = np.stack([b, r, np.round(m.v[:, 0] * 400), np.round(m.n[:, 0] * 3)], 1)[w]; _, i = np.unique(key, axis=0, return_inverse=True); i = i.ravel(); a[w] = (np.bincount(i, a[w]) / np.bincount(i))[i]
        a = np.clip(a, 0, 1) ** .85; m.at['ao'] = (np.maximum(a, m.at['lit'][:, 0]) if 'lit' in m.at else a)[:, None]

# ------------------------------------------------------------------ output
def save(name, M, keep, **head):
    ms = []
    for k, m in M.items(): m.at = {a: m.at[a] for a in keep[k] if a in m.at}; ms.append((k, weld(m)))
    raw, z = pack.write(os.path.join(OUT, name), ms, dict(head, decals=livery.ATLAS, inks=['#eceef0', '#d3121a', '#0b0d12'])); say(name, raw, z, {k: (m.tris, len(m.v)) for k, m in ms}, 'total', sum(m.tris for _, m in ms))
occ = [solid(M[k]) for k in M if k not in ('blur', 'screen')]
for k, t in (('paint', .13), ('carbon', .11)): n0 = M[k].tris; M[k] = ao_refine(M[k], occ, t); say('ao refine', k, n0, '->', M[k].tris)
occlude(M, 64 if FAST else 256); M['blur'].at['ao'] = M['blur'].at.pop('cov'); M['trim'].at['pl'] = M['trim'].at['glow'] / 255; say('ao')
save('car0.bin', M, dict(paint=('uv', 'ao', 'pl', 'ci'), carbon=('uv', 'ao', 'bone'), trim=('uv', 'ao', 'pl', 'bone'), tyre=('uv', 'ao', 'bone'), cloth=('uv', 'ao', 'ci', 'bone'), helmet=('uv', 'ao', 'pl', 'ci', 'bone'), screen=('uv', 'bone'), blur=('uv', 'ao', 'bone')),
     trim=dict(size=trim.SIZE, per=trim.PER, cell=trim.CELL, sw=trim.SW, reg=trim.REG, stk=trim.STK), palette=livery.PALETTE, metal=livery.METAL, slots=list(livery.SLOT))

c = coarse.build([r for r in RAW if 'thin' not in r[3]], skin, inner); ty = []
for rear in (0, 1): t = wheels.tyre(wheels.WR if rear else wheels.WF, 28, 1); l = t.mirror(); l.at['uv'][:, 0] = 1 - l.at['uv'][:, 0]; ty += [bone(t, 10 if rear else 8), bone(l, 9 if rear else 7)]
M = dict(car=c, tyre=join(ty)); M['car'].fa = {}; c.at['pl'] = np.array([m[1] for m in coarse.MATS])[c.at['ci'][:, 0].astype(int)][:, None]; occlude(M, 64 if FAST else 256)
save('car1.bin', M, dict(car=('uv', 'ao', 'pl', 'ci', 'bone'), tyre=('uv', 'ao', 'bone')), palette=[m[0] for m in coarse.MATS], metal=[m[2] for m in coarse.MATS], slots=[m[3] if len(m) > 3 else None for m in coarse.MATS])
