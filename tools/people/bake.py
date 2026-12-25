# From sculpted parts to game meshes: hidden surface removal, decimation, hems, charts, skin weights, normal / occlusion / detail textures.
from core import *; from scipy.spatial import cKDTree; from scipy import ndimage as nd
MATS = ['skin', 'hair', 'top', 'bottom', 'shoe', 'sole', 'jacket', 'hat', 'leather', 'black', 'light', 'phone']; TEX = 512
BONES = ['pelvis', 'spine', 'chest', 'neck', 'head', 'clavR', 'armR', 'foreR', 'handR', 'fingR', 'clavL', 'armL', 'foreL', 'handL', 'fingL', 'thighR', 'shinR', 'footR', 'thighL', 'shinL', 'footL']

# ---------------------------------------------------------------- skin weights: two bones per vertex, a function of the rest position and the kind of part
def joints(b):
    J_ = b.J; m = A(-1, 1, 1); R = [J_['clav'], J_['shoulder'], J_['elbow'], J_['wrist'], J_['knuckle']]; G = [J_['hip'], J_['knee'], J_['ankle']]
    return np.array([J_['root'], J_['spine'], J_['chest'], J_['neck'], J_['head'], *R, *[p * m for p in R], *G, *[p * m for p in G]])
def wts(b, p, V): return weights(b, p['wp'](V) if 'wp' in p else V, p['skin'])
def weights(b, P, kind='cloth'):
    short = kind == 'top0'; hd = kind == 'skin'; kind = 'top' if short else 'body' if hd else kind
    J_, g, n = b.J, b.g, len(P); L = P[:, 0] < 0; Q = P * np.where(L, -1, 1)[:, None] ** np.array([1, 0, 0]); W = np.zeros((n, 21)); x, y, z = Q.T; S, E, Wr, K = J_['shoulder'], J_['elbow'], J_['wrist'], J_['knuckle']; H_, Kn, An = J_['hip'], J_['knee'], J_['ankle']
    if kind == 'head':
        e = J_['eyes']; s = b.hp.get('s', 1.); f = ((Q - (e + A(0, -.100, .060) * s)) @ unit([0, .944, -.33])); h = ss(-.028, .024, f); c = ss(-.03, .035, (Q - J_['neck']) @ unit([0, .87, -.5])); W[:, 4] = h; W[:, 3] = (1 - h) * c; W[:, 2] = (1 - h) * (1 - c)
    elif kind == 'rigidhead': W[:, 4] = 1
    elif kind == 'hair': e = J_['eyes']; h = ss(e[1] - .27, e[1] - .10, y); W[:, 4] = .25 + .75 * h; W[:, 2] = .75 * (1 - h)
    elif kind == 'collar': W[:, 2] = .72; W[:, 3] = .28
    elif kind == 'chest': W[:, 2] = 1
    elif kind == 'pelvis': W[:, 0] = 1
    elif kind == 'foot': W[:, 17] = 1
    elif kind == 'shin': k = ss(-.045, .045, (Kn - Q) @ unit(Kn - An)); f = ss(-.02, .02, An[1] - .005 - y); W[:, 15] = 1 - k; W[:, 16] = k * (1 - f); W[:, 17] = k * f
    elif kind == 'handR': W[:, 8] = 1
    elif kind == 'spine': W[:, 1] = 1
    else:
        ax = unit(E - S); a1 = b.a1; s = (Q - S) @ ax; t = np.clip(s, -.03, np.linalg.norm(E - S)); d = np.linalg.norm(Q - S - t[:, None] * ax, axis=1); past = (Q - E) @ a1; t2 = np.clip(past, 0, 1); d2 = np.linalg.norm(Q - E - t2[:, None] * a1, axis=1); d = np.minimum(d, d2)
        arm = ss(-.050 * g, .045 * g, s) * ss(.128 * g, .078 * g, d); arm = np.where(d2 < .075, np.maximum(arm, ss(-.02, .0, past)), arm); 
        if kind in ('top', 'jacket', 'body'): arm = np.maximum(arm, ss(.205 * g, .245 * g, x)) # sagging cloth under a loose sleeve belongs to the arm

        el = ss(-.036, .036, (Q - E) @ unit(unit(E - S) + a1)); wr = ss(-.016, .016, (Q - Wr) @ a1); hl = (Q - Wr) @ b.handframe() / b.hs; thumb = (hl[:, 0] > .0445) & (hl[:, 1] < .100); kn = ss(-.012, .014, (Q - K) @ a1) * ~thumb
        if kind in ('top', 'jacket', 'cloth'): wr = wr * 0; kn = kn * 0
        if short: el = el * 0
        if kind == 'trunk': arm = arm * 0
        A_ = np.stack([arm * (1 - el), arm * el * (1 - wr), arm * el * wr * (1 - kn), arm * el * wr * kn], 1); rest = 1 - arm
        cl = ss(.030 * g, .115 * g, x) * ss(S[1] - .085 * g, S[1] - .015 * g, y); f = lambda j, r, v=y: ss(-r, r, v - j); sp = f(J_['spine'][1], .055 * g); ch = f(J_['chest'][1], .065 * g); nk = ss(-.03, .035, (Q - J_['neck']) @ unit([0, .87, -.5])) * np.maximum(ss(.10, .07, x), ss(J_['neck'][1] + .03, J_['neck'][1] + .06, y) * hd); W[:, 0] = rest * (1 - sp); W[:, 1] = rest * sp * (1 - ch); c = rest * sp * ch; W[:, 3] = c * nk; W[:, 4] = 0 if not hd else c * nk * ss(-.028, .024, (Q - (J_['eyes'] + A(0, -.100, .060) * b.hp.get('s', 1.))) @ unit([0, .944, -.33])); W[:, 3] -= W[:, 4]; W[:, 2] = c * (1 - nk) * (1 - cl); W[:, 5] = c * (1 - nk) * cl; W[:, 6:10] = A_
        low = y < H_[1] + .06 * g
        if kind == 'skirt': k = ss(H_[1] + .02, H_[1] - .14, y); r = .5 + .5 * np.clip(x / (.11 * g), 0, 1); T = np.zeros((n, 21)); T[:, 0] = 1 - k; T[:, 15] = k * r; T[:, 18] = k * (1 - r); u = ss(H_[1] + .02, H_[1] - .02, y)[:, None]; W = W * (1 - u) + T * u
        elif kind in ('body', 'legs', 'cloth', 'top', 'jacket'):
            th = ss(H_[1] + .035 * g, H_[1] - .085 * g, y) * (.25 + .75 * ss(0, .045, x)) * (arm < .01); 
            kk = ss(-.05 * g, .05 * g, (Kn - Q) @ unit(H_ - An)); fo = ss(-.03, .02, An[1] + .015 - y) if kind == 'body' else 0 * y; W *= (1 - th)[:, None]; W[:, 15] += th * (1 - kk); W[:, 16] += th * kk * (1 - fo); W[:, 17] += th * kk * fo
    i = np.argsort(-W, 1)[:, :2]; w = np.take_along_axis(W, i, 1); w /= np.maximum(w.sum(1), 1e-9)[:, None]; sw = lambda k: np.where((k >= 5) & (k < 10), k + 5, np.where((k >= 10) & (k < 15), k - 5, np.where(k >= 18, k - 3, np.where(k >= 15, k + 3, k)))); i = np.where(L[:, None], sw(i), i); return i, w

# ---------------------------------------------------------------- charts: name -> (u, v) in metres with an optional period in u
def cyl(a, b_, X0, R, el=None, flare=0): # unrolled tube around a..b; X0 = middle of the chart, the cut is opposite. el = (height, radius): dome above that height
    a, b_ = A(*a), A(*b_); Y = unit(b_ - a); X = np.asarray(X0, float); X = unit(X - Y * (X @ Y)); Z = np.cross(Y, X)
    def f(P):
        q = P - a; v = q @ Y; x, z = q @ X, q @ Z; th = np.arctan2(z, x)
        if el: h = v - el[0]; v = np.where(h > 0, el[0] + el[1] * np.arctan2(np.maximum(h, 0), np.hypot(x, z)), v)
        if flare: v = v + flare * (np.hypot(x, z) - R) # rings that widen without height, like the underside of the jaw
        return np.stack([-th * R, v], 1)
    f.period = 2 * math.pi * R; return f
def planar(U, V, o=(0, 0, 0)): U, V, o = A(*U), A(*V), A(*o); f = lambda P: np.stack([(P - o) @ U, (P - o) @ V], 1); f.period = 0; return f

# ---------------------------------------------------------------- pieces
def sew(a, b_, c, d, r): # joins two open meshes whose borders face each other across the plane c, d; both borders are star shaped around their middle
    (V0, F0), (V1, F1) = a, b_; V = np.concatenate([V0, V1]); F1 = F1 + len(V0); X = unit(np.cross(d, [0, 0, 1.] if abs(d[2]) < .8 else [1., 0, 0])); Y = np.cross(d, X); L = []
    for F in (F0, F1): e = np.unique(border(F)); q = V[e] - c; L.append(e[np.linalg.norm(q, axis=1) < r])
    m = V[L[1]].mean(0); P = []
    for k in range(2): q = V[L[k]] - m; t = np.arctan2(q @ Y, q @ X); i = np.argsort(t); P.append((L[k][i], t[i]))
    (I, s), (K, t) = P; n, w = len(I), len(K); i = 0; k = int(np.argmin(np.abs(t - s[0]))); k0 = k; T = []; ds = lambda i: s[i % n] + 2 * math.pi * (i // n); dt = lambda k: t[k % w] + 2 * math.pi * (k // w); o = dt(k0) - ds(0); end = k0 + w
    while i < n or k < end:
        if k >= end or (i < n and ds(i + 1) <= dt(k + 1) - 0 * o): T.append((I[i % n], I[(i + 1) % n], K[k % w])); i += 1
        else: T.append((K[(k + 1) % w], K[k % w], I[i % n])); k += 1
    T = np.array(T, np.int32); e = border(F0); have = set(map(tuple, e)); a0, a1 = I[0], I[1 % n] 
    if sum((T[q, 0], T[q, 1]) in have for q in range(len(T))) > sum((T[q, 1], T[q, 0]) in have for q in range(len(T))): T = T[:, ::-1]
    return V, np.concatenate([F0, F1, T]).astype(np.int32)
def join(parts):
    V, F, o = [], [], 0
    for p in parts: V.append(p['V']); F.append(p['F'] + o); o += len(p['V'])
    return np.concatenate(V), np.concatenate(F)
def groups(parts): # optional parts are looked at together with everything that is always there
    base = [p for p in parts if not p.get('opt')]; yield base, base
    for k in sorted({p['opt'] for p in parts if p.get('opt')}): g = [p for p in parts if p.get('opt') == k]; yield g, [p for p in base if not (p.get('gone') == k)] + g
def cull(parts, dirs=150, seen=.025): # drop what no eye can see and tuck in the rim that disappears under other parts
    for G, occ in groups(parts):
        V, F = join(occ); P = np.concatenate([p['V'] for p in G]); N = np.concatenate([normals(p['V'], p['F']) for p in G]); a = occlusion(V, F, P, N, dirs, .0022, .0011); o = 0
        for p in G:
            n = len(p['V']); vis = a[o:o + n] > p.get('seen', seen); o += n; M = normals(p['V'], p['F'])
            if 'keep' in p: vis |= p['keep'](p['V'])
            if not vis.any(): p['F'] = p['F'][:0]; continue
            m = p.get('margin', .022); d = cKDTree(p['V'][vis]).query(p['V'], distance_upper_bound=m, workers=4)[0]; k = d < 1e3; t = p.get('tuck', .008); t = t(p['V']) if callable(t) else t; p['V'] = np.where(k[:, None], p['V'] - M * (t * ss(0, m * .8, np.where(k, d, 0)))[:, None], p['V']); p['F'] = p['F'][k[p['F']].all(1)]; q = components(n, p['F']); c = np.bincount(q); p['F'] = p['F'][c[q[p['F'][:, 0]]] > p.get('island', 60)]
    return [p for p in parts if len(p['F'])]
BEND = np.array([.2, .2, .2, .4, .4, .3, 1, 1, .08, .05, .3, 1, 1, .08, .05, .8, 1, .4, .8, 1, .4])
def bendy(b, V, p): i, w = wts(b, p, V); m = 2 * np.minimum(w[:, 0], w[:, 1]); return m * np.minimum(BEND[i[:, 0]], BEND[i[:, 1]]) # 1 where a joint bends the surface
def reduce(b, parts, target, reg=1.5e-3, joint=70.): # one error budget for the whole figure
    V, F, W, R, o = [], [], [], [], 0; raw = [p for p in parts if p.get('raw')]; parts = [p for p in parts if not p.get('raw')]; target -= sum(len(p['F']) for p in raw)
    for p in parts: v, f = compact(p['V'], p['F']); V.append(v); F.append(f + o); W.append(np.full(len(v), float(p.get('w', 1.))) * (p['wf'](v) if 'wf' in p else 1)); R.append(reg * (1 + joint * bendy(b, v, p))); p['_r'] = (o, o + len(v)); o += len(v)
    V, F, _ = decimate(np.concatenate(V), np.concatenate(F), target, np.concatenate(W), reg=np.concatenate(R)); out = []
    for p in parts:
        a, b_ = p['_r']; f = F[(F[:, 0] >= a) & (F[:, 0] < b_)]
        if len(f): v, f = compact(V, f); out.append({**{k: q for k, q in p.items() if k != '_r'}, 'V': v, 'F': f, 'hi': p})
    return out + [{**p, 'hi': p} for p in raw]

def tidy(F, lab, n, small=110, it=6): # majority vote among neighbours, then islands join the region around them
    k = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); f = np.tile(np.arange(len(F)), 3); i = np.lexsort((k[:, 1], k[:, 0])); k, f = k[i], f[i]; s = (k[1:] == k[:-1]).all(1); a, b_ = f[:-1][s], f[1:][s]; a, b_ = np.concatenate([a, b_]), np.concatenate([b_, a]); u, l = np.unique(lab, return_inverse=True); m = len(u)
    for _ in range(it): C = np.zeros((len(F), m)); np.add.at(C, (a, l[b_]), 1.); C[np.arange(len(F)), l] += 1.2; l = C.argmax(1)
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    for _ in range(4):
        same = l[a] == l[b_]; q = connected_components(coo_matrix((np.ones(same.sum()), (a[same], b_[same])), (len(F),) * 2), directed=False)[1]; c = np.bincount(q); bad = c[q] < small
        if not bad.any(): break
        x = bad[a] & ~same; C = np.zeros((len(c), m)); np.add.at(C, (q[a[x]], l[b_[x]]), 1.); g = C.argmax(1); ok = C.sum(1) > 0; l = np.where(bad & ok[q], g[q], l)
    return u[l]
def skinned(b, parts, C, jobs, target, where, h=.008, blur=.6, opts=True, merge=(), grow=.002): # far levels: one closed skin with the materials drawn on it
    out = []; X = 16; base = [p for p in parts if not p.get('opt') or p['opt'] in merge]; todo = [(0, base, base)] + ([(k, [p for p in parts if p.get('opt') == k], base) for k in sorted({p['opt'] for p in parts if p.get('opt') and p['opt'] not in merge})] if opts else []); meshes = []
    for k, own, occ in todo:
        al = occ + [p for p in own if p not in occ] if k else own; al = [p for p in al if p.get('gone') != k or not k]; V, F = join([dict(zip('VF', p['full'])) for p in al]); S, G = shell(V, F, h, grow=grow + (.0015 if k else 0), blur=blur); cen, lab, side, nor = [], [], [], []
        for p in al:
            pi = parts.index(p); c = p['V'][p['F']].mean(1); n = np.cross(p['V'][p['F'][:, 1]] - p['V'][p['F'][:, 0]], p['V'][p['F'][:, 2]] - p['V'][p['F'][:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12; ch = p['pick'](c, n) if 'pick' in p else np.zeros(len(c), int); sd = np.zeros(len(c), int)
            if 'charts' in p:
                for q, (f, _) in enumerate(p['charts']):
                    if f.period: i = ch == q; u = f(c[i])[:, 0] / f.period; sd[i] = np.where(np.abs(u) > .25, np.sign(u), 0)
            cen.append(c); lab.append(pi * X + ch); side.append(sd); nor.append(n)
        cen, lab, side, nor = map(np.concatenate, (cen, lab, side, nor)); c = S[G].mean(1); n = np.cross(S[G[:, 1]] - S[G[:, 0]], S[G[:, 2]] - S[G[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12; d, i = cKDTree(cen).query(c, k=12, workers=4); j = np.argmin(d + .012 * (1 - (nor[i] * n[:, None]).sum(2)), 1); i = i[np.arange(len(c)), j]; L, sd = lab[i], side[i]
        L = tidy(G, L, len(S)); sd = np.where(lab[i] == L, sd, 0)
        if k: m = np.isin(L // X, [parts.index(p) for p in own]); G, L, sd = G[m], L[m], sd[m]
        if len(G): meshes.append((k, S, G, L, sd))
    for k, S, G, L, sd in meshes:
        S2, G2 = compact(S, G); w = np.ones(len(S2)); R = np.full(len(S2), 1.5e-3); pv = np.zeros(len(S2), int); pv[G2.ravel()] = np.repeat(L // X, 3)
        for pi in np.unique(pv): p = parts[pi]; m = pv == pi; w[m] = p['wf1'](S2[m]) if 'wf1' in p else p.get('w1', p.get('w', 1.)) * (p['wf'](S2[m]) ** .5 if 'wf' in p else 1); R[m] *= 1 + 30 * bendy(b, S2[m], p)
        t = target if not k else sum(p.get('t1', 40) for p in parts if p.get('opt') == k); V, F, al = decimate(S2, G2, t, w, reg=R, bw=12., lab=L, side=sd); lf, sf = L[al], sd[al]; q = np.stack([F.ravel().astype(np.int64), np.repeat(lf, 3), np.repeat(sf, 3)], 1); u, inv = np.unique(q, axis=0, return_inverse=True); inv = inv.reshape(-1, 3); VV = V[u[:, 0]]; N0 = normals(V, F)[u[:, 0]]; N = N0.copy(); UV = np.tile([17. / TEX, 5. / TEX], (len(u), 1)); M = np.zeros(len(u), int); O = np.full(len(u), k); B = np.zeros((len(u), 2), int); W = np.zeros((len(u), 2))
        for l in np.unique(u[:, 1]):
            m = u[:, 1] == l; p = parts[l // X]; B[m], W[m] = wts(b, p, VV[m]); M[m] = MATS.index(p['mat']); jb = [q_ for q_ in jobs if q_[0]['part'] == where['parts'].get(p['name'])]
            if jb: JP = np.concatenate([q_[3] for q_ in jb]); JN = np.concatenate([q_[4] for q_ in jb]); d, i = cKDTree(JP).query(VV[m], k=min(24, len(JP)), workers=4); g = (JN[i] / (d[..., None] + .004) * (((JN[i] * N0[m][:, None]).sum(2) > 0)[..., None] + 1e-3)).sum(1); N[m] = g / (np.linalg.norm(g, axis=1)[:, None] + 1e-12)
            key = where['charts'].get((p['name'], l % X))
            if key and 'charts' in p:
                f = p['charts'][l % X][0]; uv = f(VV[m])
                if f.period: s_ = u[m, 2]; uv[:, 0] = np.where((s_ > 0) & (uv[:, 0] < -.1 * f.period), uv[:, 0] + f.period, np.where((s_ < 0) & (uv[:, 0] > .1 * f.period), uv[:, 0] - f.period, uv[:, 0]))
                UV[m] = (uv * key[0] + key[1]) / TEX
        same = np.lexsort((-np.isin(M, [2, 3, 6]).astype(int), u[:, 0])); f0 = np.r_[True, np.diff(u[same, 0]) > 0]; own_ = np.empty(len(u), int); own_[same] = same[np.maximum.accumulate(np.where(f0, np.arange(len(u)), 0))]; B, W = B[own_], W[own_] # one vertex, one movement: no cracks between materials
        out.append(dict(V=VV, N=N, UV=UV, B=B, W=W, M=M, O=O, F=inv.astype(np.int32)))
    o = 0; r = {k: [] for k in ('V', 'N', 'UV', 'B', 'W', 'M', 'O', 'F')}
    for q in out: [r[k].append(q[k] + (o if k == 'F' else 0)) for k in r]; o += len(q['V'])
    return {k: np.concatenate(v) for k, v in r.items()}
def hem(p, t=.0035, depth=.030, minlen=.12): # give the open ends of a garment thickness and a lining
    V, F = p['V'], p['F']; e = border(F); 
    if not len(e): return None
    N = normals(V, F); nxt = {a: b_ for a, b_ in e}; prv = {b_: a for a, b_ in e}; seen = set(); NV, NF, uvs = [], [], []; ok = p.get('hemok')
    for s0 in list(nxt):
        if s0 in seen: continue
        L, c = [], s0
        while c is not None and c not in seen: seen.add(c); L.append(c); c = nxt.get(c)
        if len(L) < 4 or c != s0: continue
        Q = V[L]; ln = np.linalg.norm(Q - np.roll(Q, 1, 0), axis=1).sum()
        if ln < minlen or ok and not ok(Q): continue
        T = np.roll(Q, -1, 0) - np.roll(Q, 1, 0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12; n = N[L]; o = np.cross(T, n); o /= np.linalg.norm(o, axis=1)[:, None] + 1e-12; k = len(L); b0 = len(NV) and sum(len(q) for q in NV); r = [Q, Q - n * t + o * .0005, Q - n * (t + .003) - o * depth]; NV.append(np.concatenate(r)); i = np.arange(k); j = (i + 1) % k
        for a in range(2): NF += [np.stack([b0 + a * k + j, b0 + a * k + i, b0 + (a + 1) * k + i], 1), np.stack([b0 + a * k + j, b0 + (a + 1) * k + i, b0 + (a + 1) * k + j], 1)]
    if not NV: return None
    return dict(V=np.concatenate(NV), F=np.concatenate(NF).astype(np.int32), mat=p['mat'], skin=p.get('skin', 'cloth'), opt=p.get('opt', 0), lining=True, name=p['name'] + ' hem', src=p)

# ---------------------------------------------------------------- texture layout
def unwrap(parts): # splits every part into charts, returns vertex lists with metric coordinates
    C = []
    for pi, p in enumerate(parts):
        if p.get('lining') or 'charts' not in p: C.append(dict(part=pi, flat=True, ao=0 if p.get('lining') or p.get('shade') else 1, V=p['V'], F=p['F'], N=p['N'], src=np.arange(len(p['V'])))); continue
        fn = normals(p['V'], p['F']); m = p['V'][p['F']].mean(1); q = np.cross(p['V'][p['F'][:, 1]] - p['V'][p['F'][:, 0]], p['V'][p['F'][:, 2]] - p['V'][p['F'][:, 0]]); q /= np.linalg.norm(q, axis=1)[:, None] + 1e-12; ids = p['pick'](m, q) if 'pick' in p else np.zeros(len(m), int)
        for k, (f, dens) in enumerate(p['charts']):
            fs = p['F'][ids == k]
            if not len(fs): continue
            uv = f(p['V'])[fs]; 
            if f.period: # triangles across the cut get their left corners moved one turn to the right
                far = uv[..., 0].max(1) - uv[..., 0].min(1) > f.period / 2; uv[far, :, 0] = np.where(uv[far, :, 0] < 0, uv[far, :, 0] + f.period, uv[far, :, 0])
            key = np.stack([fs.ravel().astype(np.int64), np.round(uv[..., 0].ravel() * 1e4).astype(np.int64)], 1); u, i0, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); C.append(dict(part=pi, flat=False, V=p['V'][u[:, 0]], N=p['N'][u[:, 0]], F=inv.reshape(-1, 3).astype(np.int32), uv=uv.reshape(-1, 2)[i0], dens=dens, src=u[:, 0], chart=k))
    return C
def pack(C, size=TEX, pad=4): # skyline packing, the largest common scale that fits
    R = [c for c in C if not c['flat']]
    for c in R: c['lo'] = c['uv'].min(0); c['wh'] = (c['uv'].max(0) - c['lo']) * c['dens']
    def tryit(s):
        sky = np.zeros(size, int); sky[:24] = 12; pos = {}
        for i in sorted(range(len(R)), key=lambda i: -R[i]['wh'][1]):
            w, h = (np.ceil(R[i]['wh'] * s).astype(int) + 2 * pad)
            if w > size or h > size: return None
            y = nd.maximum_filter1d(sky, w, origin=-(w // 2) if w % 2 else -(w // 2) + 0)[:size - w + 1] if False else np.array([sky[x:x + w].max() for x in range(0, size - w + 1, 2)]); x = int(np.argmin(y)); t = int(y[x]); x *= 2
            if t + h > size: return None
            sky[x:x + w] = t + h; pos[i] = (x + pad, t + pad)
        return pos
    a, b_ = 20., 2000.
    for _ in range(18): m = (a + b_) / 2; a, b_ = (m, b_) if tryit(m) else (a, m)
    pos = tryit(a)
    for i, c in enumerate(R): c['px'] = (c['uv'] - c['lo']) * c['dens'] * a + np.array(pos[i]); c['ppm'] = c['dens'] * a; c['org'] = np.array(pos[i]) - c['lo'] * c['ppm']
    for c in C:
        if c['flat']: c['px'] = np.full((len(c['V']), 2), 5.) + (12 if c.get('ao', 0) else 0, 0)
    return a

@njit(**J)
def _tb(P0, P1, P2, u0, u1, u2, n): # the frame three.js derives from screen derivatives: gradients of u and v in the tangent plane
    e1, e2 = P1 - P0, P2 - P0; d1, d2 = u1 - u0, u2 - u0
    # any two independent directions give the same frame
    c1 = np.array([e2[1] * n[2] - e2[2] * n[1], e2[2] * n[0] - e2[0] * n[2], e2[0] * n[1] - e2[1] * n[0]]); c0 = np.array([n[1] * e1[2] - n[2] * e1[1], n[2] * e1[0] - n[0] * e1[2], n[0] * e1[1] - n[1] * e1[0]])
    T = c1 * d1[0] + c0 * d2[0]; B = c1 * d1[1] + c0 * d2[1]; s = max((T * T).sum(), (B * B).sum()); s = 1 / math.sqrt(s) if s > 0 else 0.; w = 1. if ((e1[1] * e2[2] - e1[2] * e2[1]) * n[0] + (e1[2] * e2[0] - e1[0] * e2[2]) * n[1] + (e1[0] * e2[1] - e1[1] * e2[0]) * n[2]) > 0 else -1.; return T * s * w, B * s * w
@njit(**J)
def _frames(V, N, uv, F, fi, w1, w2, P, n, T, B):
    for i in range(len(fi)):
        a, b, c = F[fi[i]]; w0 = 1 - w1[i] - w2[i]; q = N[a] * w0 + N[b] * w1[i] + N[c] * w2[i]; q /= math.sqrt((q * q).sum()) + 1e-12; P[i] = V[a] * w0 + V[b] * w1[i] + V[c] * w2[i]; n[i] = q; t, s = _tb(V[a], V[b], V[c], uv[a], uv[b], uv[c], q); T[i] = t; B[i] = s
@njit(**J)
def _bary(X, Y, F, ib, ys, xs, w1, w2):
    for i in range(len(ys)): a, b, c = F[ib[ys[i], xs[i]]]; d = (X[b] - X[a]) * (Y[c] - Y[a]) - (X[c] - X[a]) * (Y[b] - Y[a]); px, py = xs[i] + .5, ys[i] + .5; w1[i] = ((px - X[a]) * (Y[c] - Y[a]) - (X[c] - X[a]) * (py - Y[a])) / d; w2[i] = ((X[b] - X[a]) * (py - Y[a]) - (px - X[a]) * (Y[b] - Y[a])) / d
def bake(parts, C, b, size=TEX, dirs=160): # -> size x size x 4 bytes: normal x, normal y, occlusion (skin: redness), value
    out = np.zeros((size, size, 4), np.float64); out[..., :2] = .5; out[..., 2] = 1.; out[..., 3] = .5; mask = np.zeros((size, size), bool); jobs = []
    for c in C:
        if c['flat']: continue
        X, Y = c['px'].T; zb = np.full((size, size), 1e9); ib = np.full((size, size), -1, np.int32); raster(X, Y, np.zeros(len(X)), c['F'], zb, ib); g = np.full((size, size), 1e9); jb = ib.copy() # cover half texels at the rim
        ys, xs = np.nonzero(ib >= 0); w1, w2 = np.zeros(len(ys)), np.zeros(len(ys)); _bary(X, Y, c['F'], ib, ys, xs, w1, w2); n = len(ys); P, N, T, B = (np.zeros((n, 3)) for _ in range(4)); _frames(c['V'].astype(float), c['N'].astype(float), c['px'].astype(float), c['F'], ib[ys, xs], w1, w2, P, N, T, B); jobs.append((c, ys, xs, P, N, T, B))
    todo = []
    for pi, p in enumerate(parts):
        jb = [q for q in jobs if q[0]['part'] == pi]
        if not jb: continue
        ys, xs, P, N, T, B = [np.concatenate([q[k] for q in jb]) for k in range(1, 7)]; HV, HF = p['hi']['full']; HN = normals(HV, HF); d, i = cKDTree(HV).query(P, k=8, workers=4); q = P[:, None] - HV[i]; al = np.maximum((HN[i] * N[:, None]).sum(2) + .15, 0); tn = q - (q * N[:, None]).sum(2)[..., None] * N[:, None]; w = al / ((tn ** 2).sum(2) + (.0022) ** 2) + 1e-12
        n = (HN[i] * w[..., None]).sum(1); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12; HP = (HV[i] * w[..., None]).sum(1) / w.sum(1)[:, None]; todo.append([p, ys, xs, P, N, T, B, HP, n, None])
    hi = lambda ps: join([dict(zip('VF', p['hi']['full'] if 'full' in p['hi'] else (p['hi']['V'], p['hi']['F']))) for p in ps if 'hi' in p])
    for G, occ in groups([p for p in parts if not p.get('lining')]):
        g = [t for t in todo if any(t[0] is p for p in G)]
        if not g: continue
        a = occlusion(*hi(occ), np.concatenate([t[7] + t[8] * .001 for t in g]), np.concatenate([t[8] for t in g]), dirs, .0030, .0035); o = 0
        for t in g: t[9] = a[o:o + len(t[1])]; o += len(t[1])
    for p, ys, xs, P, N, T, B, HP, n, ao in todo:
        val = np.full(len(P), .5); red = ao.copy(); dn = None
        if 'paint' in p and p['paint']: r = p['paint'](HP, n, ao, P); val = r.get('val', val); red = r.get('b', red); dn = r.get('h')
        if dn is not None: # extra relief, given as a height function of the position
            e = .0009; g = np.stack([(dn(HP + e * k) - dn(HP - e * k)) / (2 * e) for k in np.eye(3)], 1); g -= (g * n).sum(1)[:, None] * n; n = n - g; n /= np.linalg.norm(n, axis=1)[:, None]
        M = np.stack([T, B, N], 2); m = np.linalg.solve(M + np.eye(3) * 1e-9, n[..., None])[..., 0]; m[:, 2] = np.maximum(m[:, 2], .15); m /= np.linalg.norm(m, axis=1)[:, None]; out[ys, xs] = np.stack([m[:, 0] * .5 + .5, m[:, 1] * .5 + .5, np.maximum(red, p.get('aomin', .12)), val], 1); mask[ys, xs] = True
    i = nd.distance_transform_edt(~mask, return_distances=False, return_indices=True); far = nd.distance_transform_edt(~mask) > 14; o = out[i[0], i[1]]; o[far] = (.5, .5, 1, .5); o[:11, :11] = (.5, .5, .35, .5); o[:11, 11:23] = (.5, .5, .85, .5); return np.clip(o, 0, 1), jobs
