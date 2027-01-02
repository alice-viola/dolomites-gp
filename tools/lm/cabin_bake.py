#!/usr/bin/env python3
"""Bakes the inside of the endurance car: python3 tools/lm/cabin_bake.py [--fast]   ->  assets/car/cabin0.bin (parts: cabin.py, shown by js/car/cabin.js). With --gt the one of the GT car: tools/gt/inside.py -> gtcabin0.bin, with --rally the one of the rally car: tools/rally/inside.py -> tremalzocabin0.bin (--rally pasubio or zugna: tools/rally1/inside.py -> pasubiocabin0.bin, zugnacabin0.bin; --rally marmolada: tools/marmolada/inside.py)"""
import sys, os, time, hashlib, pickle, tempfile, inspect
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[0:1] = [os.path.join(HERE, '../car')]; OF = 'gt' if '--gt' in sys.argv else 'rally' if '--rally' in sys.argv else ''; NAME = OF and next((a for a in sys.argv[1:] if a in ('pasubio', 'zugna', 'marmolada')), 'tremalzo' if OF == 'rally' else OF); OF = dict(pasubio='rally1', zugna='rally1', marmolada='marmolada').get(NAME, OF); sys.path += [os.path.join(HERE, '../' + OF)] * bool(OF) + [HERE]      # tools/car first: "body" is the one of the V10 car
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pack
if OF: import inside as C
else: import cabin as C
from geo import *
from wheels import bone
FAST = '--fast' in sys.argv; OUT = os.path.join(os.environ.get('LM_OUT', os.path.join(HERE, '../../assets/car')), NAME + 'cabin0.bin'); CACHE = os.environ.get('LM_CCACHE', os.path.join(tempfile.gettempdir(), (NAME or 'lm') + '-cabin')); os.makedirs(CACHE, exist_ok=True); T0 = time.time()
def say(*a): print('%6.1fs' % (time.time() - T0), *a, flush=True)
text = lambda p: open(os.path.join(HERE, p)).read()
SRC = {k: inspect.getsource(f) for k, f in C.PARTS.items()}; head = text('cabin.py')
for q in SRC.values(): head = head.replace(q, '')
BASE = head + text('../car/geo.py') + ((text('../rally/inside.py') if OF in ('rally1', 'marmolada') else '') + text(f'../{OF}/inside.py') + text(f'../{OF}/dims.py') if OF else text('dims.py')); SHAPE = text(f'../{OF}/shape.py') if OF else text('shape.py') if os.path.exists(os.path.join(HERE, 'shape.py')) else ''
def make(k):
    """One part, cached by its own source text (and by the shape of the body, if it depends on it)."""
    h = hashlib.sha1((BASE + SRC[k] + ('' if k in C.FIXED else SHAPE)).encode()).hexdigest()[:16]; p = f'{CACHE}/{k}-{h}.pkl'
    if os.path.exists(p): return k, pickle.load(open(p, 'rb')), 0
    t = time.time(); r = C.PARTS[k](); [os.remove(f'{CACHE}/{f}') for f in os.listdir(CACHE) if f.startswith(k + '-')]; pickle.dump(r, open(p + '.tmp', 'wb')); os.replace(p + '.tmp', p); return k, r, time.time() - t

# ------------------------------------------------------------------ rest pose of the bones, only for the baked shadows
def ik(S, W, l1, l2, pole):
    d = W - S; L = min(np.linalg.norm(d), (l1 + l2) * .999); d /= np.linalg.norm(d); a = (l1 * l1 - l2 * l2 + L * L) / (2 * L); p = pole - d * (pole @ d); return S + d * a + p / np.linalg.norm(p) * np.sqrt(max(l1 * l1 - a * a, 0))
def rest():
    R = {i: np.eye(4) for i in C.B.values()}; R[C.B['wheel']] = R[C.B['haL']] = R[C.B['haR']] = C.WH; R[C.B['head']] = T4(C.HEAD); R[C.B['lever']] = T4(C.PIVOT, rz=-C.TILT)
    if 'pull' in C.B: R[C.B['pull']] = T4(C.PULL[:3])
    for s, u, f in ((1, 'uaR', 'faR'), (-1, 'uaL', 'faL')):
        W = (C.WH @ np.r_[C.WRIST * [s, 1, 1], 1])[:3]; S = C.SHO * [s, 1, 1] + [C.X0, 0, 0]; E = ik(S, W, C.L1, C.L2, np.array([C.POLE[0] * s, C.POLE[1], C.POLE[2]])); fr = lambda a, b: frame(a, x=np.cross((b - a) / np.linalg.norm(b - a), [0, 0, 1.]), y=b - a); R[C.B[u]] = fr(S, E); R[C.B[f]] = fr(E, W)
    return R
def shell():
    """Roof, pillars, doors and floor as seen from inside, with the windows open: keeps the light out."""
    if C.ROUGH: W = []
    else: W = [C.SH.view, C.SH.WINDOWS['side']]
    z = np.linspace(-1.07, C.D.C_WALL - .002, 56); a = np.linspace(0, 2 * np.pi, 72, endpoint=False); Z, A = np.meshgrid(z, a, indexing='ij'); d = np.stack([np.cos(A), np.sin(A), A * 0], -1).reshape(-1, 3); o = np.stack([Z * 0, np.interp(Z, [-1.07, -.85, -.5, 0, .4], [.30, .36, .50, .60, .60]), Z], -1).reshape(-1, 3); lo, hi = np.zeros(len(d)), np.full(len(d), 1.)
    for _ in range(18): m = (lo + hi) / 2; i = C.inside_(o + d * m[:, None]) < .010; lo = np.where(i, m, lo); hi = np.where(i, hi, m)
    m = grid((o + d * lo[:, None]).reshape(56, 72, 3), cv=True); c = m.v[m.f].mean(1); w = np.zeros(len(c), bool)
    for f in W: w |= f(c) > -.004
    return m.pick(~w)

if __name__ == '__main__':
    G = {k: [] for k in ('trim', 'carbon', 'cloth', 'helmet')}; STAT = {}; R = rest(); parts = {}
    with ProcessPoolExecutor(3) as ex:
        for k, r, t in ex.map(make, sorted(C.PARTS, key=lambda k: -len(SRC[k]))): parts[k] = r; t and say('%s %.1f s' % (k, t))
    say('parts')
    for k in C.PARTS:
        for g, m, b, *at in parts[k]:
            m = m.copy(); bone(m, C.B[b]); [m.set(a, v) for a, v in (at[0] if at else {}).items()]; STAT.setdefault(k, {}); STAT[k][g] = STAT[k].get(g, 0) + m.tris
            if 'uv' not in m.at or (g in ('carbon', 'cloth') and np.ptp(m.at['uv'], axis=0).max() < 1e-6): m = boxuv(m)
            G[g].append(m)
    keep = dict(trim=('uv', 'pl', 'bone'), carbon=('uv', 'bone'), cloth=('uv', 'pl', 'ci', 'bone'), helmet=('uv', 'pl', 'ci', 'bone')); occ = [shell()]; M = {}
    def slots(m):
        """Glow slot of the trim from the place in the sheet: 1 display, 2 shift lights, 3 lamps, 4 labels and gauges that are lit from behind at night."""
        u = m.at['uv'] * [1, -1] * C.SIZE + [0, C.SIZE]; p = np.zeros(len(u)); inr = lambda n: (lambda r: (u[:, 0] >= r[0]) & (u[:, 0] <= r[0] + r[2]) & (u[:, 1] >= r[1]) & (u[:, 1] <= r[1] + r[3]))(C.REG[n])
        for s, ns in ((1, ('lcd',)), (2, ('leds',)), (4, ('gauge', 'panel', 'side'))):
            for n in ns: p[inr(n)] = s
        i = (u // C.CELL).astype(int); sw = i[:, 0] + i[:, 1] * C.PER; lamp = [C.NAMES.index(n) for n in C.NAMES if n.startswith('lamp') and n != 'lampoff']; p[(u[:, 1] < 192) & np.isin(sw, lamp)] = 3; return p[:, None] / 255
    KIND = dict(suede=1, mark=1, glove=2, glove2=2, foam=3, seat=3, pad=3, suitdark=3, shoe=3, belt=4); NAME = list(C.SLOTS)      # 0 woven suit, 1 suede, 2 leather, 3 foam, 4 webbing
    def posed(m): b = m.at['bone'][:, 0].astype(int); A = np.stack([R[i] for i in range(len(R))])[b]; return (A[:, :3, :3] @ m.v[:, :, None])[:, :, 0] + A[:, :3, 3], (A[:, :3, :3] @ m.n[:, :, None])[:, :, 0]
    for g, ms in G.items():
        ms = [m.copy() for m in ms]
        for m in ms:
            if g == 'trim': m.at['pl'] = slots(m)
            if g == 'cloth': m.at['pl'] = np.array([KIND.get(NAME[int(c)], 0) for c in m.at['ci'][:, 0]], float)[:, None] / 255
            if g == 'helmet': m.at['pl'] = np.full((len(m.v), 1), 1. if 'vis' in m.at else 0.)
            m.at = {k: m.at[k] for k in keep[g]}
        M[g] = weld(join(ms)); P, _ = posed(M[g]); occ.append(Mesh(P, M[g].f, M[g].n))
    say('geometry', sum(m.tris for m in M.values()))
    for g, m in M.items(): P, N = posed(m); a = ao(P, N, occ, 48 if FAST else 224); m.at['ao'] = .08 + .92 * np.clip(np.asarray(a).reshape(-1, 1), 0, 1) ** .62      # lifted: light that is thrown about inside the cabin
    say('shadows'); r = lambda v: [round(float(x), 5) for x in np.ravel(v)]
    H = dict(**getattr(C, 'HEAD_', {}), palette=C.PALETTE, slots=list(C.SLOTS), metal=C.METAL, sheet=dict(size=C.SIZE, per=C.PER, cell=C.CELL, sw=C.SW, reg=C.REG), rig=dict(swc=r(C.SWC), swt=C.D.SWT * C.RAD, rim=C.RIM, grip=C.GRIP, head=r(C.HEAD), sho=r(C.SHO), l=[C.L1, C.L2], pole=r(C.POLE), wrist=r(C.WRIST), pivot=r(C.PIVOT), knob=C.KNOB, tilt=C.TILT, x0=C.X0, lcd=r(C.LCD.T), panel=r(C.PANEL.T), eye=r(C.EYE)))
    raw, gz = pack.write(OUT + '.tmp', [(g, M[g]) for g in ('trim', 'carbon', 'cloth', 'helmet')], H); os.replace(OUT + '.tmp', OUT)
    for k, v in STAT.items(): print('  %-9s %6d' % (k, sum(v.values())), v)
    say('%d triangles, %d parts, %.0f KB raw, %.0f KB' % (sum(m.tris for m in M.values()), len(M), raw / 1024, gz / 1024), {g: m.tris for g, m in M.items()})
