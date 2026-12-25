# python3 tools/people/build.py [names...]   sculpts, drapes, reduces and bakes the spectators -> cache folder; without names also writes assets/people.bin + .json
import sys, os, time, pickle; sys.path.insert(0, os.path.dirname(__file__))
from core import *; import cast; from bake import *
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); CACHE = os.environ.get('PEOPLE_CACHE', '/tmp/people-cache'); TRIS = (3100, 600, 150)

def level0(fig, target):
    parts = reduce(fig.b, fig.parts, target)
    for p in parts: p['N'] = normals(p['V'], p['F'])
    for p in list(parts):
        if p['mat'] in ('top', 'bottom', 'jacket') and p.get('hems', True):
            q = hem(p)
            if q: q['N'] = normals(q['V'], q['F']); parts.append(q)
    return parts
def vertices(fig, parts, C): # one vertex list for the whole figure
    V, N, UV, B, W, M, O, F, o = [], [], [], [], [], [], [], [], 0
    for c in C: p = parts[c['part']]; i, w = wts(fig.b, p, c['V']); V.append(c['V']); N.append(c['N']); UV.append(c['px'] / TEX); B.append(i); W.append(w); M.append(np.full(len(c['V']), MATS.index(p['mat']))); O.append(np.full(len(c['V']), p.get('opt', 0))); F.append(c['F'] + o); o += len(c['V'])
    return dict(V=np.concatenate(V), N=np.concatenate(N), UV=np.concatenate(UV), B=np.concatenate(B), W=np.concatenate(W), M=np.concatenate(M), O=np.concatenate(O), F=np.concatenate(F))
def make(name):
    t0 = time.time(); say = lambda *a: print(f'{name:>12} {time.time() - t0:5.1f}s', *a, flush=True); fig = cast.CAST[name](); b = fig.b; say('sculpted', sum(len(p['F']) for p in fig.parts))
    for p in fig.parts: p['full'] = (p['V'], p['F'])
    cl = [p for p in fig.parts if p['mat'] in ('top', 'jacket') and 'cneck' in p] # skin moves like the cloth that covers it
    if cl:
        cv = np.concatenate([p['V'] for p in cl]); tr = cKDTree(cv)
        def wp(V): d, i = tr.query(V, workers=4); return V + (cv[i] - V) * ss(.050, .022, d)[:, None]
        for p in fig.parts:
            if p['name'] == 'skin': p['wp'] = wp
    fig.parts = cull(fig.parts); say('culled', sum(len(p['F']) for p in fig.parts)); out = {}; tri = fig.meta.get('tris', TRIS)
    p0 = level0(fig, tri[0] - 230); C = unwrap(p0); ppm = pack(C); tex, jobs = bake(p0, C, b); out[0] = vertices(fig, p0, C); say('lod0', len(out[0]['F']), 'tris', len(out[0]['V']), 'verts', {p['name']: len(p['F']) for p in p0}, 'px/m', round(ppm))
    where = dict(charts={(p0[c['part']]['name'], c['chart']): (c['ppm'], c['org']) for c in C if not c['flat']}, parts={p['name']: i for i, p in reversed(list(enumerate(p0)))}) # the other levels use the same texture
    out[1] = skinned(b, fig.parts, C, jobs, tri[1], where); say('lod1', len(out[1]['F']), 'tris', len(out[1]['V']), 'verts', {MATS[m]: int((out[1]['M'][out[1]['F'][:, 0]] == m).sum()) for m in np.unique(out[1]['M'])})
    out[2] = skinned(b, fig.parts, C, jobs, tri[2], where, h=.012, blur=.9, opts=False, merge=fig.meta.get('far', (1,)), grow=.004); say('lod2', len(out[2]['F']), 'tris', len(out[2]['V']), 'verts', {MATS[m]: int((out[2]['M'][out[2]['F'][:, 0]] == m).sum()) for m in np.unique(out[2]['M'])})
    os.makedirs(CACHE, exist_ok=True); q0 = np.concatenate([p['V'][np.unique(p['F'])] for p in fig.parts if not p.get('opt') and p['mat'] in ('top', 'bottom', 'jacket', 'skin')]); y = b.y; reg = lambda a, c, x0, x1: q0[(q0[:, 1] > y(a)) & (q0[:, 1] < y(c)) & (np.abs(q0[:, 0]) >= x0 * b.g) & (np.abs(q0[:, 0]) < x1 * b.g)]
    dim = [-reg(.68, .78, 0, .07)[:, 2].min(), -reg(.55, .64, 0, .09)[:, 2].min(), np.abs(reg(.50, .56, 0, .30)[:, 0]).max(), reg(.50, .72, 0, .10)[:, 2].max()]; tc = next((c for c in C if not c['flat'] and p0[c['part']]['mat'] == 'top' and c['chart'] == 0), None); pr = [0, 0]
    if tc: uv = p0[tc['part']]['charts'][0][0](np.array([[0, y(.725 if b.kind != 'k' else .69), -.15]]))[0]; pr = (uv * tc['ppm'] + tc['org']) / TEX
    pickle.dump(dict(name=name, kind='mfk'.index(b.kind) + (3 if b.stoop else 0), dim=dim, print=pr, lod=out, tex=tex, joints=joints(b), H=b.H, sole=b.sole, meta=fig.meta, ppm=ppm, hand=dict(hx=b.hx, a1=b.a1, pn=b.pn, hs=b.hs), chest=[b.y(.735 if b.kind != 'k' else .70)]), open(f'{CACHE}/{name}.pkl', 'wb')); say('saved')
def order(L): # vertices in the order of their first use, triangles by nearest neighbour on a coarse grid: compresses well and suits the vertex cache
    F = L['F']; c = L['V'][F].mean(1); k = np.round(c / .06).astype(int); i = np.lexsort((k[:, 0], k[:, 2], k[:, 1], L['M'][F[:, 0]], L['O'][F[:, 0]])); F = F[i]; u, first = np.unique(F.ravel(), return_index=True); o = u[np.argsort(first)]; m = np.zeros(len(L['V']), int); m[o] = np.arange(len(o)); return {k_: (m[F] if k_ == 'F' else v[o]) for k_, v in L.items()}
def octa(N): N = N / np.abs(N).sum(1)[:, None]; x, y = N[:, 0], N[:, 1]; s = lambda q: np.where(q >= 0, 1., -1.); f = N[:, 2] < 0; x, y = np.where(f, (1 - np.abs(y)) * s(x), x), np.where(f, (1 - np.abs(x)) * s(y), y); return np.round((np.stack([x, y], 1) * .5 + .5) * 255).astype(np.int64)
def export(names, path, quality=(72, 82)):
    import json, zlib, io, struct; from PIL import Image
    head, mesh, tex = [], [], []; low = lambda a: np.concatenate([(a & 255).astype(np.uint8), (a >> 8 & 255).astype(np.uint8)]).tobytes(); d = lambda a: np.diff(a, axis=0, prepend=np.zeros((1,) + a.shape[1:], a.dtype))
    for n in names:
        D = pickle.load(open(f'{CACHE}/{n}.pkl', 'rb')); lod = []
        for l in range(3):
            L = order(D['lod'][l]); V = np.round((L['V'] + (1.2, .1, 1.2)) / 2.4 * 8191).astype(np.int64); assert V.min() >= 0 and V.max() < 8192, (n, l, V.min(0), V.max(0)); w = np.round(L['W'][:, 1] / L['W'].sum(1) * 63).astype(np.int64); U = np.round(np.clip(L['UV'], 0, 1) * 4095).astype(np.int64)
            for a in (V, U): q = d(a) & 0xffff; [mesh.append(low(q[:, k])) for k in range(a.shape[1])]
            o = d(octa(L['N'])) & 255; mesh.append(o.T.astype(np.uint8).tobytes()); mesh.append(np.concatenate([L['B'][:, 0], L['B'][:, 1], w, L['M'] | L['O'] << 4]).astype(np.uint8).tobytes()); F = L['F'].ravel(); mx = np.maximum.accumulate(np.concatenate([[-1], F[:-1]])); mesh.append(low((mx + 1 - F) & 0xffff)); lod.append([len(V), len(F)])
        T = D['tex']; g = np.block([[T[..., 0], T[..., 1]], [T[..., 2], T[..., 3]]]); q = [io.BytesIO(), io.BytesIO()]; Image.fromarray(np.round(np.concatenate([T[..., 0], T[..., 1]], 1) * 255).astype(np.uint8)).convert('RGB').save(q[0], 'WEBP', quality=quality[0], method=6); Image.fromarray(np.round(np.concatenate([T[..., 2], T[..., 3]], 1) * 255).astype(np.uint8)).convert('RGB').save(q[1], 'WEBP', quality=quality[1], method=6)
        tex += [x.getvalue() for x in q]; head.append(dict(name=n, kind=D.get('kind', 0), H=round(D['H'], 3), lod=lod, joints=np.round(D['joints'], 4).ravel().tolist(), dim=np.round(D.get('dim', [.135, .13, .185, .14]), 4).tolist(), pn=np.round(D['hand']['pn'], 4).tolist(), hx=np.round(D['hand']['hx'], 4).tolist(), ppm=round(float(D['ppm']), 2), print=[round(float(x), 5) for x in D.get('print', (.2, .2))], opts=sorted({int(x) for x in np.unique(D['lod'][0]['O'])}), tex=[len(x.getvalue()) for x in q]))
    M = zlib.compress(b''.join(mesh), 9); H = json.dumps(dict(size=TEX, mesh=len(M), people=head), separators=(',', ':')).encode(); H += b' ' * (-len(H) % 4); out = struct.pack('<I', len(H)) + H + M + b''.join(tex); open(path + '.tmp', 'wb').write(out); os.replace(path + '.tmp', path); print(path, 'total', len(out), 'mesh', len(M), 'textures', sum(map(len, tex)), 'header', len(H))
if __name__ == '__main__':
    names = sys.argv[1:] or list(cast.CAST)
    if names[0] == 'export': export([n for n in cast.CAST if os.path.exists(f'{CACHE}/{n}.pkl')], ROOT + '/assets/people.bin')
    else: [make(n) for n in names]
    if not sys.argv[1:]: export(names, ROOT + '/assets/people.bin')
