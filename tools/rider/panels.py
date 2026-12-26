"""Colours and panels of the leather: zones cut along exact lines on the smooth surface, then simplified in the folded shape; attributes for js/car/rider.js."""
from folds import *; import geo
from scipy.spatial import cKDTree
# name: colour, kind of surface (0 leather, 1 ribbed leather, 2 knitted stretch, 3 suede and rubber, 4 hard plastic, 5 metal, 6 lacquer)
INK = dict(blue='#0b2a8c', blue2='#0b2a8c', white='#e6eaef', yellow='#ffd21f', black='#0d0e11', deep='#071a57')
PAL = [('blue', 'blue', 0), ('blue2', 'blue', 0), ('white', 'white', 0), ('yellow', 'yellow', 0), ('black', 'black', 0), ('ribs', 'black', 1), ('ribsblue', 'blue', 1), ('knit', 'black', 2), ('suede', 'black', 3), ('rubber', 'black', 3), ('hardwhite', 'white', 4), ('hardblue', 'blue', 4), ('hardyellow', 'yellow', 4), ('hardblack', 'black', 4), ('metal', 'white', 5), ('lacwhite', 'white', 6), ('lacblue', 'blue', 6), ('lacyellow', 'yellow', 6), ('lacblack', 'black', 6), ('visor', 'black', 6), ('worn', 'white', 3), ('deep', 'deep', 0), ('lacdeep', 'deep', 6), ('hump17', 'blue', 4)]
ID = {n: i for i, (n, _, _) in enumerate(PAL)}
def srgb(h): c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
PALETTE = [[*(round(float(v), 5) for v in srgb('#b9bdc2' if n == 'metal' else INK[c] if n != 'worn' else '#8d8f86')), round((k + .5) / 8, 4)] for n, c, k in PAL]
def rbox2(x, y, a, b, r): qx, qy = np.abs(x) - a + r, np.abs(y) - b + r; return -(np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r)      # positive inside
def poly(x, y, P): # signed distance to a polygon, positive inside
    P = np.asarray(P, float); d = np.full(len(x), 1e9); s = np.zeros(len(x), bool)
    for (ax, ay), (bx, by) in zip(P, np.roll(P, -1, 0)):
        ex, ey = bx - ax, by - ay; t = np.clip(((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey), 0, 1); d = np.minimum(d, np.hypot(x - ax - t * ex, y - ay - t * ey)); s ^= ((ay > y) != (by > y)) & (x < ex * (y - ay) / (ey if ey else 1e-12) + ax)
    return np.where(s, d, -d)
import functools; mn = lambda *a: functools.reduce(np.minimum, a)
def zones():
    """(label, field positive inside); later ones win"""
    X = lambda L: L['Q'][:, 0]; s_ = lambda L: L['U'][:, 0]; b_ = lambda L: L['U'][:, 1]; fl = lambda L: np.interp(s_(L), [-.06, .0, .06, .12, .20, .30, .40], [.112, .124, .134, .128, .113, .104, .10]); yoke = lambda L: s_(L) - (.262 + .80 * X(L)); front = lambda L: s_(L) - (.335 + .25 * X(L)); Tr = lambda L: -np.maximum(L['qa'], L['ql'])
    ya, yf = (lambda L: L['ua'][:, 1]), (lambda L: L['fa'][:, 1]); mixj = lambda L: ss(-.03, .03, L['el'][:, 1]); inner = lambda L: (-.78 * L['ua'][:, 0] + .62 * L['ua'][:, 2]) * (1 - mixj(L)) + (-.45 * L['fa'][:, 0] + .89 * L['fa'][:, 2]) * mixj(L); outer = lambda L: .62 * L['fa'][:, 0] - .78 * L['fa'][:, 2]; side = lambda L: .78 * L['fa'][:, 0] + .62 * L['fa'][:, 2]
    th = lambda L, i: L['th'][:, i]; zc = lambda L: -.022 + .11 * th(L, 1); wd = lambda L: .010 + .085 * np.clip(th(L, 1), 0, .5); leg_ = lambda L: mn(L['ql'], L['al'] + .02)
    return [('blue2', lambda L: mn(.022 - s_(L) - .10 * X(L), Tr(L))),
        ('yellow', lambda L: mn(X(L) - fl(L) + .013, b_(L) + .012, Tr(L) + .002, s_(L) + .045)), ('white', lambda L: mn(X(L) - fl(L), b_(L) + .012, Tr(L) + .002, s_(L) + .045)),
        ('yellow', lambda L: mn(yoke(L) + .020, b_(L) + .022, Tr(L))), ('yellow', lambda L: mn(front(L) + .016, -b_(L) - .022, Tr(L))), ('white', lambda L: mn(yoke(L), b_(L) + .022, Tr(L))), ('white', lambda L: mn(front(L), -b_(L) - .022, Tr(L))),
        ('yellow', lambda L: mn(.176 - ya(L) - .18 * L['ua'][:, 2], L['qa'], -L['al'])), ('white', lambda L: mn(.155 - ya(L) - .18 * L['ua'][:, 2], L['qa'], -L['al'])),
        ('yellow', lambda L: mn(.030 - .05 * yf(L) - np.abs(side(L)), outer(L) - .01, yf(L) - .035, L['qa'], -L['al'])), ('white', lambda L: mn(.020 - .05 * yf(L) - np.abs(side(L)), outer(L) - .01, yf(L) - .035, L['qa'], -L['al'])),
        ('knit', lambda L: mn(inner(L) - .024, L['qa'] - .004, ya(L) - .035, -L['al'])), ('ribs', lambda L: mn(.026 - np.abs(ya(L) - .246), -L['ua'][:, 2] + .35 * L['ua'][:, 0] - .012, L['qa'], -L['al'])),
        ('knit', lambda L: mn(.021 - np.abs(b_(L) + .030), s_(L) - .115, .395 - s_(L), X(L) - .09, Tr(L) - .003)),
        ('ribs', lambda L: mn(rbox2(X(L), s_(L) - .078, .112, .036, .014), b_(L) - .02)), ('suede', lambda L: mn(-.012 - .42 * np.maximum(0, .062 - X(L)) - s_(L), s_(L) + .118 - .35 * X(L), .098 - .28 * np.maximum(0, -.02 - s_(L)) - X(L), b_(L) + .02)),
        ('yellow', lambda L: mn(wd(L) + .013 - np.abs(th(L, 2) - zc(L)), th(L, 1) - .045 - .3 * np.abs(th(L, 2) - zc(L)), .42 - th(L, 1), th(L, 0) - .008, leg_(L))), ('white', lambda L: mn(wd(L) - np.abs(th(L, 2) - zc(L)), th(L, 1) - .062 - .3 * np.abs(th(L, 2) - zc(L)), .42 - th(L, 1), th(L, 0) - .008, leg_(L))),
        ('suede', lambda L: mn(-th(L, 0) - .028, th(L, 1) - .045, .345 - th(L, 1), leg_(L))), ('white', lambda L: mn((1 - np.sqrt((L['kn'][:, 0] / .068) ** 2 + (L['kn'][:, 1] / .088) ** 2)) * .07, L['kn'][:, 2] - .004, leg_(L))),
        ('ribs', lambda L: mn(.030 - np.abs(th(L, 1) - .335 - .12 * np.abs(th(L, 0))), th(L, 2) - .006, leg_(L))), ('knit', lambda L: mn(-.020 - L['kn'][:, 2] * (1 - ss(-.02, .05, L['kn'][:, 1])) - L['sh'][:, 2] * ss(-.02, .05, L['kn'][:, 1]), .100 + L['kn'][:, 1], leg_(L))),
        ('black', lambda L: mn(.0055 - X(L), -b_(L) - .03, s_(L) - .0, .60 - s_(L))), ('black', lambda L: mn(s_(L) - .568, Tr(L)))]
def tidy(m, small=1.2e-4):
    """gives islands of a label below `small` square metres to the label around them"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    for _ in range(2):
        F, l = m.f, m.fa['lab']; n = len(F); e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); f = np.tile(np.arange(n), 3); o = np.lexsort((e[:, 1], e[:, 0])); e, f = e[o], f[o]; s = (e[1:] == e[:-1]).all(1); a, b = f[:-1][s], f[1:][s]; q = l[a] == l[b]; c = connected_components(coo_matrix((np.ones(q.sum()), (a[q], b[q])), (n, n)), directed=False)[1]
        A_ = np.linalg.norm(np.cross(m.v[F[:, 1]] - m.v[F[:, 0]], m.v[F[:, 2]] - m.v[F[:, 0]]), axis=1) / 2; tiny = np.bincount(c, A_) < small; x = np.r_[a[~q], b[~q]]; y = np.r_[b[~q], a[~q]]; k = tiny[c[x]] & ~tiny[c[y]]
        if not k.any(): break
        cnt = np.zeros((c.max() + 1, len(PAL))); np.add.at(cnt, (c[x[k]], l[y[k]]), 1); t = tiny & (cnt.sum(1) > 0); g = t[c]; m.fa['lab'] = np.where(g, cnt[c].argmax(1), l)
    return m
def paint(V, F, W):
    m = geo.Mesh(V, F, normals(V, F)); m.at['w'] = W; m.fa['lab'] = np.zeros(len(F), np.int64)
    for name, fn in zones():
        m, i = geo.cut(m, lambda P: fn(limbs(P.astype(f32))).astype(float), 3e-4); m.fa['lab'][i] = ID[name]
    for fn in (lambda L: L['U'][:, 0] - .604, lambda L: mn(L['qa'] - .01, -L['al'], L['fa'][:, 1] - .178), lambda L: mn(L['ql'] - .01, L['al'], L['sh'][:, 1] - .288)): # what the collar, the gloves and the boots hide
        m, i = geo.cut(m, lambda P: fn(limbs(P.astype(f32))).astype(float), 3e-4); m = m.pick(~i)
    return tidy(m, 2.5e-4)
def seams(V, F, lab, step=.0015):
    """points along the lines between two labels"""
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); l = np.concatenate([lab] * 3); o = np.lexsort((e[:, 1], e[:, 0])); e, l = e[o], l[o]; s = (e[1:] == e[:-1]).all(1) & (l[1:] != l[:-1]); a, b = e[1:][s].T; n = np.ceil(np.linalg.norm(V[a] - V[b], axis=1) / step).astype(int).clip(1, 40); i = np.repeat(np.arange(len(a)), n); t = ((np.arange(len(i)) - np.repeat(np.cumsum(n) - n, n)) / np.repeat(n, n))[:, None]; return np.concatenate([V[a][i] * (1 - t) + V[b][i] * t, V[np.unique(b)]])
def reduce_(m, err, maxlen, keep=None, target=0, reg=1.2e-6):
    """Simplify the folded shape; returns a mesh whose vertices are split between labels, with smooth normals of the dense one and `rest` = the place on the smooth surface."""
    W = m.at['w']; N = normals(W, m.f); V, F, _, R = geo.simplify(W, m.f, N, target, err, maxlen, 60., False, reg, m.fa['lab'], None); t = cKDTree(W); d, i = t.query(V, k=4, workers=4); w = 1 / (d + 2e-4) ** 2; w /= w.sum(1)[:, None]; r = V + ((m.v - W)[i] * w[..., None]).sum(1); n = (N[i] * w[..., None]).sum(1); n /= np.linalg.norm(n, axis=1)[:, None]
    q = geo.Mesh(V, F, n); q.at['rest'] = r; q.fa['lab'] = R; return q
if __name__ == '__main__':
    import time, pack; t = time.time(); V, F, W = lay(bend=.07, it2=0, H=.0085, kn=.001, k=1.4); m = paint(V, F, W); print('panels %.1f s, %d faces' % (time.time() - t, len(m.f))); q = reduce_(m, 4.5e-4, .045); print('reduced %.1f s, %d faces' % (time.time() - t, len(q.f))); q, k = geo.split_by(q, q.fa['lab']); q.set('ci', k.astype(float)[:, None]); q.set('ao', 1.); print(np.bincount(q.fa['lab'], minlength=len(PAL)))
    print(pack.write(os.path.join(HERE, '../../lab/rider/view.bin'), [('a', q)], dict(palette=[p[:3] + [0] for p in PALETTE])))
