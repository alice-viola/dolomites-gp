"""Inside of the GT car: the cabin of the endurance car (tools/lm/cabin.py) fitted to this body, with an own steering wheel, paddles instead of a gear lever, switches of today, bars across the doors. Baked by python3 tools/lm/cabin_bake.py --gt"""
import os, sys, types
HERE = os.path.dirname(os.path.abspath(__file__)); import dims as D, shape as S
import numpy as np
lifted = lambda f: (lambda P: f(np.ascontiguousarray(np.asarray(P, float).reshape(-1, 3) + (0, D.LIFT, 0))))
# the body as cabin.py asks for it, LIFT lower
B_ = types.ModuleType('shape'); B_.TAB = S.TAB; B_.cabin_in, B_.screen, B_.VIEW = lifted(S.cabin_in), lifted(S.screen), lifted(S.VIEW); B_.WINDOWS = dict(screen=B_.screen, side=lifted(S.side)); B_.PILLAR = [(z, y - D.LIFT) for z, y in S.PILLAR]; B_.EDGE = S.EDGE; B_.BODY = types.SimpleNamespace(pts=lambda P, T: S.BODY.pts(np.ascontiguousarray(np.asarray(P, float) + (0, D.LIFT, 0)), T))
sys.modules['shape'] = B_; sys.path += [os.path.join(HERE, '../lm')] * (os.path.join(HERE, '../lm') not in sys.path)
import cabin as C
from cabin import *
sys.modules['shape'] = S
HEAD_ = dict(text=dict(tag=['CAREGA GT', 'CHASSIS 01   530 PS'], hub='58', dials=['TC', 'ABS', 'MAP'], lamps=['OIL', 'ALT', 'TEMP', 'PIT'], keys=['IGN', 'START', 'PUMP', 'LIGHT', 'RAIN', 'WIPER', 'RADIO', 'MAIN']))
for k, v in dict(helm='#24124a', helm2='#e2521c', helmsep='#f1f1ec', suit='#26272c', suit1='#e2521c', suit2='#6a1550', belt='#d8432f', glove2='#e2521c', mark='#e2521c').items(): PALETTE[PAL[k]] = v

# ------------------------------------------------------------------ switches on the panel of the dash: three rotary ones for the aids, keys that are lit
def dial(M, u, v, k, r=.0150):
    p = (M @ np.r_[u, v, 0, 1])[:3]; n = M[:3, 2]; a = (-.6, .2, .5)[k]; d = M[:3, 1] * math.cos(a) + M[:3, 0] * math.sin(a); P = [rev(p, n, [(r + .0030, 0), (r + .0030, .0030), (r, .0045), (r, .0045), (r * .92, .0150), (r * .80, .0165), (r * .80, .0165), (0, .0165)], 20, 'black')]
    P.append(rod(p + n * .0168 + d * r * .20, p + n * .0168 + d * r * .86, .0014, seg=5, name='white')); P += [rod(p + n * .0045 + (M[:3, 0] * math.cos(t) + M[:3, 1] * math.sin(t)) * r * .99, p + n * .0140 + (M[:3, 0] * math.cos(t) + M[:3, 1] * math.sin(t)) * r * .95, .0012, seg=4, name='black') for t in np.arange(12) * math.pi / 6]; return join(P)
def toggle(M, u, v, up=1, name='steel', guard=False):
    p = M @ T4((u, v + .002, 0)); lit = 'lampred' if guard else ('lampgreen' if up > 0 else 'lampoff'); return join([dye(box(.0215, .0215, .0060, .0020, 1).xf(p @ T4((0, 0, .0030))), 'black'), dye(box(.0165, .0165, .0050, .0018, 1).xf(p @ T4((0, 0, .0066))), 'grey'), dye(box(.0110, .0026, .0010, .0003, 1).xf(p @ T4((0, .0042, .0093))), lit)])
C.dial, C.toggle = dial, toggle

# ------------------------------------------------------------------ steering wheel: two grips on a carbon plate, open above and below; keys, three small rotary switches, a paddle on each side behind it
def steering():
    # the plate is open above, so that the display stays in sight
    out = [q for q in C.steering() if q[2] in ('haR', 'haL')]; a = np.radians(np.linspace(-47, 45, 26)); g = np.stack([RIM * np.cos(a), RIM * np.sin(a), 0 * a], 1); g[:, 2] = -.010 * np.clip((np.abs(np.degrees(a)) - 30) / 16, 0, 1) ** 2; w = np.interp(np.abs(np.degrees(a)), [0, 34, 47], [1., 1., .62]); G_ = sweep(g, superring(TUBE, TUBE * .94, 10, 2.2), up=(0, 0, 1), scale=w); out += [('cloth', cloth(m, 'suede'), 'wheel') for m in (G_.copy(), G_.mirror())]
    h = [(.050, .023, .020), (.078, .036, .020), (.092, .086, .008), (.112, .096, .008), (.102, .058, .03), (.096, 0, .06), (.102, -.062, .03), (.112, -.112, .010), (.058, -.090, .030)]; o = h + [(-x, y, r) for x, y, r in h[::-1]]; pl = lambda t, z, s: plate(outline([(x * s, y * s, r) for x, y, r in o], .02, .016), t, lambda q: np.stack([q[:, 0], q[:, 1], np.full(len(q), z) - .10 * np.maximum(np.abs(q[:, 0]) - .060, 0)], 1), step=.03, edge=3); out.append(('carbon', boxuv(pl(.0090, -.0100, 1.)), 'wheel')); Z_ = -.0050; P = []
    for x, y, c_ in ((-.084, .014, 'red'), (-.059, .004, 'white'), (.059, .004, 'yellow'), (.084, .014, 'blue'), (-.079, -.015, 'orange'), (.079, -.015, 'green'), (-.076, -.044, 'white'), (.076, -.044, 'white')): z = Z_ - .10 * max(abs(x) - .060, 0); P.append(rev((x, y, z), (0, 0, 1), [(.0092, 0), (.0092, .0020), (.0080, .0028), (.0070, .0028), (.0070, .0028), (.0070, .0054), (.0058, .0064), (.0058, .0064), (0, .0066)], 14, c_)); P.append(rev((x, y, z), (0, 0, 1), [(.0096, 0), (.0096, .0024), (.0074, .0032)], 14, 'black'))
    for x, y, c_ in ((-.041, -.062, 'yellow'), (0, -.071, 'red'), (.041, -.062, 'blue')): P.append(rev((x, y, Z_), (0, 0, 1), [(.0130, 0), (.0130, .0024), (.0108, .0036), (.0108, .0036), (.0098, .0110), (.0088, .0120), (.0088, .0120), (0, .0120)], 16, 'black')); P.append(rod((x, y + .002, Z_ + .0122), (x, y + .0094, Z_ + .0122), .0013, seg=5, name=c_))
    P.append(rev((0, -.014, Z_ - .001), (0, 0, 1), [(.0240, 0), (.0240, .0040), (.0225, .0055), (.0225, .0055), (0, .0055)], 26, 'black')); P.append(quad(.038, .038, T4((0, -.014, Z_ + .0050)), 'hub')); P += [screw((.0300 * math.cos(q), -.014 + .0300 * math.sin(q), Z_), (0, 0, 1), .0036) for q in (np.arange(6) + .5) * math.pi / 3]
    P.append(dye(lathe([(.030, -.0150), (.034, -.0335), (.034, -.044), (.026, -.048), (.026, -.060), (.030, -.062), (.030, -.074), (.021, -.078), (.019, -.095), (.019, -.24)][::-1], 16, 'z'), 'darkmetal'))
    k = plate(outline([(.020, .030, .01), (.070, .058, .02), (.124, .062, .014), (.134, .020, .02), (.126, -.030, .016), (.080, -.026, .02), (.020, .000, .01)], .012, .02), .0030, lambda q: np.stack([q[:, 0], q[:, 1], -.0300 + .06 * np.maximum(q[:, 0] - .09, 0)], 1), step=.03, edge=1); out += [('carbon', boxuv(m), 'wheel') for m in (k, k.mirror())]; out.append(('trim', join(P), 'wheel')); return out
def seal(): return C.seal(5)
def pillar(off):
    """Front hoop: from the dash up behind the front post, then across behind the dark band above the glass, so that no tube crosses the view."""
    p = np.array(C.SH.PILLAR); d = (p[1] - p[0]) / np.linalg.norm(p[1] - p[0]); q = p[0] + (p[1] - p[0]) * np.linspace(.02, .97, 7)[:, None] + np.array([d[1], -d[0]]) * MIDP; g = np.stack([skin_x(q[:, 1], q[:, 0], .001), q[:, 1], q[:, 0]], 1); x = np.array([.440, .240, 0.]); z = np.interp(x, B_.EDGE[:, 0], B_.EDGE[:, 1]) - D.CABIN + .034; g = np.r_[g, np.stack([x, skin_y(x, z, off), z], 1)[:1]]
    for _ in range(80):      # towards the driver's eye, so that the post hides the tube
        k = inside_(g) + off; m = k > 0
        if not m.any(): break
        u = EYE - g; u /= np.linalg.norm(u, axis=1)[:, None]; g[m] += (u * np.minimum(k + .001, .01)[:, None])[m]
    return np.r_[[[min(.575, float(skin_x(.500, g[0, 2], off))), .500, g[0, 2] - .02]], g, np.stack([x, skin_y(x, z, off), z], 1)[1:]]
C.pillar = pillar
def cage():
    """The one of the endurance car and two bars across each door."""
    T = []
    for s in (1, -1): T += [pipe([(s * .566, y0, D.C_WALL - .058), (s * .574, (y0 + y1) / 2, -.10), (s * .566, y1, -.500)], R_C * .92, 8, 10, 'cage', up=(0, 1, 0)) for y0, y1 in ((.560, .455), (.440, .545))]
    return C.cage() + [('trim', join(T), 'root')]
PARTS = {k: f for k, f in C.PARTS.items() if k not in ('lever', 'gate')}; PARTS.update(steering=steering, seal=seal, cage=cage); FIXED = ('steering', 'driver', 'helmet')
