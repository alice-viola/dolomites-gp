#!/usr/bin/env python3
"""Bakes the rider: python3 tools/rider/build.py  ->  assets/car/rider0.bin (full), rider1.bin (ghost). Needs node for the rest pose of js/car/rider.js. About half a minute."""
import time; T0 = time.time()
from parts import *; import pack, geo
say = lambda *a: print('%5.1fs' % (time.time() - T0), *a, flush=True); OUT = os.path.join(HERE, '../../assets/car')

# ---------------------------------------------------------------- skin: two bones for every vertex, from the place on the smooth surface
def skin(P):
    P = P.astype(f32); L = limbs(P); s = L['U'][:, 0]; R = P[:, 0] > 0; side = R.astype(int); n = len(P); a = np.zeros(n); b = np.zeros(n); w = np.zeros(n); bone = lambda k: np.array(B[k])[side]
    def put(m, i, j, v): a[m] = np.broadcast_to(i, (n,))[m]; b[m] = np.broadcast_to(j, (n,))[m]; w[m] = np.broadcast_to(v, (n,))[m]
    put(s < .195, B['pelvis'], B['spine'], ss(.07, .19, s)); put((s >= .195) & (s < .45), B['spine'], B['chest'], ss(.20, .315, s)); put(s >= .45, B['chest'], B['neck'], ss(.535, .60, s)); trunk_ = np.where(s < .135, B['pelvis'], np.where(s < .26, B['spine'], B['chest']))
    qa, ql, arm_ = L['qa'], L['ql'], L['al'] < 0; mu = ss(-.022, .042, qa); up, el, fa = L['ua'][:, 1], L['el'][:, 1], L['fa'][:, 1]; on = arm_ & (mu > 0); put(on, trunk_, bone('us'), mu); f = on & (mu > .999); put(f, bone('us'), bone('ua'), ss(.075, .20, up)); put(f & (el > -.085), bone('ua'), bone('el'), 1 - ss(0, .085, -el)); put(f & (el > 0), bone('el'), bone('fa'), ss(0, .085, el)); put(f & (el > .085), bone('fa'), bone('fw'), ss(.085, .20, fa))
    mu = ss(-.035, .055, ql); yt, kn = L['th'][:, 1], L['kn'][:, 1]; on = ~arm_ & (mu > 0); put(on, trunk_, bone('ts'), mu); f = on & (mu > .999); put(f, bone('ts'), bone('th'), ss(.12, .28, yt)); put(f & (kn > -.095), bone('th'), bone('kn'), 1 - ss(0, .095, -kn)); put(f & (kn > 0), bone('kn'), bone('sh'), ss(0, .095, kn)); put(f & (kn > .095), bone('sh'), bone('sh'), 0.); return np.stack([a, b, w], 1)
def rigid(kind, m):
    P = m.v.astype(f32); n = len(P); one = lambda i, j=None, v=0.: np.stack([np.full(n, i, float), np.full(n, i if j is None else j, float), np.broadcast_to(np.asarray(v, float), (n,))], 1)
    if kind == 'hump': return one(B['chest'])
    if kind == 'helmet': return one(B['head'])
    if kind == 'neck': y = loc(P, 'neck')[:, 1]; r = one(B['chest'], B['neck'], ss(-.03, .035, y)); q = one(B['neck'], B['head'], ss(.045, .115, y)); return np.where((y > .04)[:, None], q, r)
    if kind == 'glove': return one(B['fw'][1], B['ha'][1], ss(.205, .272, loc(P, 'fa')[:, 1]))
    if kind == 'boot': return one(B['sh'][1], B['fo'][1], ss(.055, -.012, loc(P, 'fo')[:, 1]))
    if kind == 'us': return one(B['chest'], B['us'][1], .8)
    return one(B[kind][1])
def flip(m): # mirror image: left bones
    r = m.mirror(); r.at['rest'] = m.at['rest'] * [-1, 1, 1]; b = m.at['bone'].copy(); L = {v[1]: v[0] for v in B.values() if isinstance(v, list)}; [b.__setitem__((slice(None), c), np.array([L.get(int(x), int(x)) for x in b[:, c]], float)) for c in (0, 1)]; r.at['bone'] = b; return r
def along(m, kind): # coordinate of the ribs
    P = m.at['rest'].astype(f32)
    if kind == 'boot': u = loc(P, 'sh')[:, 1]
    elif kind == 'leather': L = limbs(P); u = np.where((L['qa'] > 0) & (L['al'] < 0), L['ua'][:, 1], np.where((L['ql'] > 0) & (L['al'] >= 0), L['th'][:, 1], L['U'][:, 0]))
    else: u = np.zeros(len(P))
    return np.stack([u, 0 * u], 1)
RANGE = .040
def finish(m, kind, sewn):
    """labels -> palette index, distance to the next seam, split vertices"""
    if sewn:
        S = seams(m.at['rest'], m.f, m.fa['lab']); t = cKDTree(S); far = lambda P: np.minimum(t.query(P, workers=4)[0], RANGE)
        for _ in range(2): # an edge that leaves one seam and ends on another one needs a vertex in between
            d = far(m.at['rest']); e = np.unique(np.sort(np.r_[m.f[:, [0, 1]], m.f[:, [1, 2]], m.f[:, [2, 0]]], 1), axis=0); h = far((m.at['rest'][e[:, 0]] + m.at['rest'][e[:, 1]]) / 2); bad = (np.abs(h - (d[e[:, 0]] + d[e[:, 1]]) / 2) > .0018) & (np.minimum(d[e[:, 0]], d[e[:, 1]]) < .0012)
            if bad.any(): m = geo.split_edges(m, e[bad])
        m.at['pl'] = far(m.at['rest'])[:, None] / RANGE
    else: m.at['pl'] = np.ones((len(m.v), 1))
    m, k = geo.split_by(m, m.fa['lab']); m.at['ci'] = k.astype(float)[:, None]; m.at['uv'] = along(m, kind); return m
# triangles for each part (one side): full model and ghost; labels that the ghost does not show become others
SIZE = [dict(leather=[16600], helmet=[6200], hump=[1800], neck=[240], plug=[110], us=[500], el=[390, 350], kn=[480, 200, 390], glove=[1950], ha=[440, 370], boot=[1750], sh=[400], fo=[250, 140, 160]), dict(leather=[2500], helmet=[760], hump=[190], neck=[60], plug=[26], us=[], el=[], kn=[0, 0, 70], glove=[330], ha=[], boot=[330], sh=[], fo=[])]
PLAIN = {'blue2': 'blue', 'yellow': 'white', 'ribs': 'black', 'knit': 'black', 'suede': 'black', 'rubber': 'black', 'lacyellow': 'lacwhite', 'lacdeep': 'lacblue', 'hardblack': 'black', 'hump17': 'hardwhite', 'hardyellow': 'hardyellow', 'worn': 'hardyellow'}
def slim(m, n, lod):
    lab = m.fa['lab']; q = m
    if lod: t = np.arange(len(PAL)); [t.__setitem__(ID[a], ID[b]) for a, b in PLAIN.items()]; lab = t[lab]; q = m.copy(); q.fa['lab'] = lab; q = tidy(q, 4e-3 if len(m.f) > 9000 else 1.2e-3); lab = q.fa['lab']
    V, F, N, R = geo.simplify(q.v, q.f, q.n, n, 1., .06 if not lod else .30, 60. if not lod else 4., False, 1.2e-6, lab); d, i = cKDTree(q.v).query(V, k=3, workers=4); w = 1 / (d + 2e-4) ** 2; w /= w.sum(1)[:, None]; r = geo.Mesh(V, F, (q.n[i] * w[..., None]).sum(1)); r.n /= np.linalg.norm(r.n, axis=1)[:, None]; r.at['rest'] = V + ((q.at['rest'] - q.v)[i] * w[..., None]).sum(1); r.fa['lab'] = R; f = getattr(m, 'field', None)
    return r if f is None or lod else facing(r, f)
def assemble(lod):
    out = []; stat = {}
    def add(m, kind, sewn=False, both=False, bone=None):
        m = finish(m, kind, sewn); m.at['bone'] = rigid(kind, m) if bone is None else bone(m.at['rest']); out.append(m); stat[kind] = stat.get(kind, 0) + len(m.f) * (2 if both else 1)
        if both: out.append(flip(m))
    add(slim(HIDE, SIZE[lod]['leather'][0], lod), 'leather', not lod, bone=skin); no = {}
    for m, k in PARTS:
        i = no[k] = no.get(k, -1) + 1; n = SIZE[lod][k]
        if i < len(n) and n[i]: add(slim(m, n[i], lod), k, not lod and k in ('glove', 'boot'), k not in ('hump', 'helmet', 'neck', 'plug'), skin if k == 'plug' else None)
    m = geo.join(out); m.fa = {}; say('lod', lod, stat, 'faces', len(m.f)); return m
def bake(m, rays):
    a = geo.ao(m.v, m.n, [m], rays, ground=False, tmax=.6); return np.clip(a, 0, 1)[:, None] ** .9
if __name__ == '__main__':
    V, F, W = lay(bend=.07, it2=0, H=.0085, kn=.001, k=1.4); LEATHER = paint(V, F, W); say('leather', len(LEATHER.f))
    HIDE = reduce_(LEATHER, 5.5e-4, .05); PARTS = [(m, n) for n in ('helmet', 'hump', 'neck', 'plug') for m in [globals()[n]()]] + [q for g in (shells, glove, boot) for q in g()]; say('parts'); keep = ('uv', 'ao', 'pl', 'ci', 'bone')
    for lod in (0, 1):
        m = assemble(lod); m.at['ao'] = bake(m, 128 if not lod else 64); m.at = {k: m.at[k] for k in keep}; m = geo.weld(m); say('ao', len(m.v), 'vertices'); print(pack.write(os.path.join(OUT, f'rider{lod}.bin'), [('rider', m)], dict(palette=PALETTE, range=RANGE)), 'bytes raw, packed'); say('done')
