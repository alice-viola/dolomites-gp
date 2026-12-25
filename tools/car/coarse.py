"""Ghost / distant car: the same parts, strongly simplified and merged into one vertex-coloured skinned mesh, plus plain tyres."""
import math
import numpy as np
from geo import *
import aero, cockpit, body as BD, livery, trim, wheels
from wheels import bone, B

MATS = []                    # (sRGB hex, roughness, metalness); index = `ci` of the mesh
def mat(*k):
    if k not in MATS: MATS.append(k)
    return MATS.index(k)
CARBON, DARK = mat('#15171a', .38, 0), mat('#0a0a0b', .75, 0); LAMP = mat('#7a0a0e', 1., 0)      # roughness 1 marks the rain light
SOFT = dict(paint=.22, helmet=.22, cloth=.90)
def paint_mat(group, i): i = livery.PAL['hyellow' if group == 'helmet' else 'yellow'] if i == livery.PAL['white'] else i; h = livery.PALETTE[i]; return mat(h, .10, .8) if i == livery.PAL['visor'] else mat(h, SOFT[group], livery.METAL[i])
def swatch(m):
    """Material of a trim part, read back from its texture coordinate."""
    u, v = m.at['uv'].mean(0) * trim.SIZE; y = trim.SIZE - v; i = int(y // trim.CELL) * trim.PER + int(u // trim.CELL); return mat(*trim.SW[trim.NAMES[i] if y < 192 and i < len(trim.NAMES) else 'titanium' if y < 256 else 'black'])

def creased(V, F, deg=42.):
    """Corner normals averaged over the neighbouring faces that bend less than deg."""
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); u = fn / np.maximum(np.linalg.norm(fn, axis=1), 1e-15)[:, None]; c = F.ravel(); face = np.repeat(np.arange(len(F)), 3); o = np.argsort(c, kind='stable'); st = np.searchsorted(c[o], np.arange(len(V) + 1)); N = np.zeros((len(c), 3)); lim = math.cos(math.radians(deg))
    for v in range(len(V)): k = o[st[v]:st[v + 1]]; f = face[k]; N[k] = (u[f] @ u[f].T > lim).astype(float) @ fn[f]
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-15)[:, None]

def shrink(m, col, err, maxlen=.35, bw=5., sym=False, field=None):
    """Weld by position, simplify with colour borders as feature lines, rebuild the normals. col: material per face."""
    _, i, inv = np.unique(np.round(m.v / 4e-6).astype(np.int64), axis=0, return_index=True, return_inverse=True); f = inv.ravel()[m.f]; ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]); f = f[ok]; part = m.fa.get('part', np.zeros(len(m.f), np.int64))[ok]
    n = np.zeros((len(i), 3)); np.add.at(n, inv.ravel(), m.n); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; V, F, _, R = simplify(m.v[i], f, n, 0, err, maxlen, bw, sym, 2e-7, col[ok] * 64 + part)
    if field: r = settle(field_normals(*field, V, F, sym, 30., 1.5e-3), err / 4); F = r.f; V, N = r.v[F.ravel()], r.n[F.ravel()]
    else: N = creased(V, F); V = V[F.ravel()]
    r = Mesh(V, np.arange(len(V)).reshape(-1, 3), N); r.fa = dict(part=R % 64); r.at['ci'] = np.repeat(R // 64, 3).astype(float)[:, None]; return r

def rim(rear):
    """Wheel frame: barrel, lip line, disc, hub and nut; separately ten flat spokes, which the runtime hides at speed."""
    xo = (wheels.WR if rear else wheels.WF)[1] - .021; xh, xr = (.062 if rear else .092), xo - .012; mg, ye, nu = mat('#77797c', .34, .92), mat(livery.HEX['yellow'], .38, 0), mat('#d8a21a', .30, .95); out, spokes = [], []
    for prof, seg, k in (([(.1828, xo - .008), (.1800, xo + .002), (.1735, xo)], 24, ye), ([(.1735, xo), (.1655, xo - .040), (.165, -.10)], 24, mg), ([(.166, -.030), (.02, -.030)], 16, mat('#17181a', .6, .3)), ([(.139, .02), (.085, .02)], 20, mat('#3a3b3d', .5, .6)), ([(.050, xh - .010), (.044, xh + .008), (0, xh + .010)], 12, mg), ([(.030, xh + .008), (.026, xh + .034), (0, xh + .034)], 6, nu)): m = lathe(prof, seg); m.set('ci', k); out.append(m)
    b = lathe([(.166, -.06), (.02, -.05)][::-1], 16); b.set('ci', DARK); out.append(b if b.n[:, 0].mean() < 0 else b.flip())
    for i in range(10): a = 2 * math.pi * (i + .5) / 10; c, s = math.cos(a), math.sin(a); q = np.array([[x, y * c - z * s, y * s + z * c] for x, y, z in ((xh + .006, .040, -.008), (xh + .006, .040, .008), (xr, .168, .012), (xr, .168, -.012))]); m = Mesh(q, [[0, 1, 2], [0, 2, 3]]); m = m if m.n[0, 0] > 0 else m.flip(); m.set('ci', mg); spokes.append(m)
    return join(out), join(spokes)

ERR = dict(paint=2.4e-3, carbon=3.4e-3, trim=4.5e-3, cloth=6e-3, helmet=3.4e-3); CORNER = {5, 6, 7, 8, 9, 10, 19, 20, 21, 22, 23, 24}      # everything on the wheels is replaced
def build(raw, skin, inner):
    """raw: (group, mesh, (right bone, left bone or None), attributes) as collected by the baker. Returns the merged mesh."""
    out = []
    def push(m, b, mirrored=False):
        m = m.mirror() if mirrored else m.copy(); w = m.at.pop('w')[:, 0] if 'w' in m.at else None; bone(m, 0, b, w) if w is not None else bone(m, b); out.append(m)
    b = join([skin, inner]); r = shrink(b, np.array([paint_mat('paint', i) for i in b.fa['col']]), 2.3e-3, bw=2., sym=True, field=(BD.F, BD.TAB)); push(r, 0); push(r, 0, True)
    pl = livery.part_paint(aero.end_plate(False), 'rwplate')
    for g, m, (right, left), at in [*(r for r in raw if r[0] != 'helmet'), ('paint', pl, (0, 0), {}), ('helmet', cockpit.plain_helmet(), (14, None), {})]:
        if (m.fa.get('part', np.zeros(1))[0] == livery.PART['rwplate'] and m is not pl) or g in ('tyre', 'blur', 'screen') or right in CORNER or g == 'cloth' and right == 14: continue
        lamp = 'glow' in m.at; size = np.linalg.norm(np.ptp(m.v, axis=0))
        if size < .15 and not lamp or 'glow' in at and not lamp: continue
        if 'col' in m.fa: c = np.array([paint_mat(g, i) for i in m.fa['col']])
        elif 'ci' in at: c = np.full(len(m.f), paint_mat(g, int(at['ci'])))
        else: c = np.full(len(m.f), CARBON if g == 'carbon' else LAMP if lamp else swatch(m))
        r = shrink(m, c, ERR[g], bw=2.)
        if r.tris: push(r, right); left is None or push(r, left, True)
    for m, k in wheels.suspension(lod=1): m.set('ci', CARBON if k != 'd' else DARK); r, l = {'c': ('cFR', 'cFL'), 't': ('tFR', 'tFL')}.get(k, ('cRR', 'cRL')); push(m, B[r]); push(m, B[l], True)
    for rear, r, l in ((0, 'wFR', 'wFL'), (1, 'wRR', 'wRL')): m, s = rim(rear); push(m, B[r]); push(m, B[l], True); push(s, B[r] + 14); push(s, B[l] + 14, True)
    for m in out: m.fa = dict(part=m.fa.get('part', np.zeros(len(m.f), np.int64))); m.at = {k: m.at[k] for k in ('ci', 'bone')}
    return livery.decals(join(out), False)
