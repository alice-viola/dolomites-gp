"""Inside of the endurance car: tub, dash, steering wheel, gear lever, driver, seat, belts, roll cage, doors and what stands on the passenger's side.
Every function returns [(group, mesh, bone[, attributes]), ...]; groups = materials of js/car/cabin.js: trim, carbon, cloth, helmet. Frame: dims.py. Baked by cabin_bake.py."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); CAR = os.path.join(HERE, '../car')
sys.path[:0] = [CAR]; sys.path.append(HERE) if HERE not in sys.path[1:] else None      # "body" has to be the one of the V10 car here: the helmet and the gloves come from there
import numpy as np
from numba import njit
from geo import *
import trim, cockpit as CK, livery as CL, dims as D
from wheels import bone

RAD = math.pi / 180; X0 = D.C_EYE[0]; EYE = np.array(D.C_EYE, float); LOW = .028; SWC = np.array(D.C_SWC, float) - [0, LOW, 0]; WH = T4(SWC, rx=D.SWT * RAD)
B = dict(root=0, wheel=1, haL=2, haR=3, uaL=4, uaR=5, faL=6, faR=7, head=8, lever=9)
HEAD = np.array([X0, .656, .125]); SHO = np.array([.176, .634, .118]); L1, L2 = .290, .262; POLE = np.array([.38, -1., .10])    # neck, shoulder (x counted from the driver), upper and lower arm
RIM, TUBE, GRIP = .138, .0155, 9 * RAD                                                          # steering wheel: radius, thickness, height of the hands
PIVOT, KNOB, TILT = np.array([.522, .352, -.345]), .196, -2 * RAD                                # gear lever: its joint, height of the grip above it, how far it leans to the driver

# ------------------------------------------------------------------ colours: the swatches of the V10 car keep their places, the rest is new
SW = {k: v for k, v in trim.SW.items() if k not in ('gold', 'caliper', 'wood', 'tcam', 'soot', 'radiator', 'kevlar', 'lens')}; SW.update(cage=('#a7abb0', .46, 0), sheet=('#a4a8ad', .40, .92), blackalu=('#202226', .44, .55), extred=('#b4130f', .30, 0), hose=('#23262b', .70, 0), hosered=('#b01c18', .32, .8), hoseblue=('#1d4fb0', .32, .8),
    lampred=('#ff2a1c', .25, 0), lampamber=('#ff9a1a', .25, 0), lampgreen=('#28e070', .25, 0), lampblue=('#3a8cff', .25, 0), lampoff=('#3a0c0a', .22, 0), paper=('#ded6b8', .80, 0), wireyellow=('#caa21c', .60, 0))
NAMES = list(SW); PER, SIZE, CELL = trim.PER, trim.SIZE, trim.CELL; assert len(NAMES) <= 48
def sw(name): i = NAMES.index(name); return np.array([(i % PER + .5) * CELL / SIZE, 1 - (i // PER + .5) * CELL / SIZE])
# drawn areas in pixels (x, y from the top, w, h); js/car/cabin.js draws them
REG = dict(lcd=(0, 192, 672, 224), glyph=(0, 416, 672, 84), leds=(0, 500, 672, 12), tag=(672, 192, 352, 64), ext=(672, 256, 176, 128), warn=(848, 256, 176, 128), hub=(672, 384, 128, 128), vent=(800, 384, 224, 128), panel=(0, 512, 640, 274), gauge=(640, 512, 384, 128), side=(640, 640, 384, 146), brush=(0, 786, 512, 238), black=(512, 786, 512, 238))
def region(name, uv):
    x, y, w, h = REG[name]; uv = np.clip(np.asarray(uv, float), 0, 1); return np.stack([(x + 1.5 + uv[:, 0] * (w - 3)) / SIZE, 1 - (y + 1.5 + (1 - uv[:, 1]) * (h - 3)) / SIZE], 1)
SUIT = dict(helm=('#0b4a58', 0), helm2=('#e0517a', 0), helmsep=('#f1f1ec', 0), suit=('#c9c8c1', 0), suit1=('#0b4a58', 0), suit2=('#e0517a', 0), belt=('#a01713', 0), suede=('#1d1e21', 0), glove=('#1a1b1f', 0), pad=('#141518', 0), suitdark=('#131316', 0))
SLOTS = dict(CL.SLOT); SLOTS.update(SUIT); SLOTS.update(rubber=('#2a2b30', 0), mark=('#e2a40c', 0), seat=('#1b1c20', 0), foam=('#101114', 0), glove2=('#d9580f', 0), shoe=('#17181b', 0)); PAL = {k: i for i, k in enumerate(SLOTS)}; PALETTE = [v[0] for v in SLOTS.values()]; METAL = [v[1] for v in SLOTS.values()]

# ------------------------------------------------------------------ the space inside the body: distance to its inner skin, negative inside (shape.py of the body; before it exists a rough one)
def _rough(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; w = np.interp(y, [0, .56, .72, .86, .965, .99], [.62, .62, .555, .455, .33, .10]); t = np.clip((y - .655) / .30, 0, 1); front = -.905 + .60 * t ** 1.15 + .34 * (x / .56) ** 2.4 * (1 - t); front = np.where(y < .655, -1.05, front)
    return np.maximum(np.maximum((x - w) * .9, y - (.985 - .16 * np.maximum(z - .1, 0))), np.maximum((front - z) * .55, z - D.C_WALL))
try:
    import shape as BODY_; moved = lambda P: np.ascontiguousarray(np.asarray(P, float) + (0, 0, D.CABIN)); there = lambda f: staticmethod(lambda P: f(moved(P)))
    class SH:
        """The body, seen from the frame of the cabin."""
        TAB = BODY_.TAB; cabin_in, screen, view = there(BODY_.cabin_in), there(BODY_.screen), there(BODY_.VIEW); WINDOWS = {k: (lambda f: lambda P: f(moved(P)))(f) for k, f in BODY_.WINDOWS.items()}
        PILLAR = [(z - D.CABIN, y) for z, y in BODY_.PILLAR]; edge = staticmethod(lambda x: np.interp(np.abs(x), BODY_.EDGE[:, 0], BODY_.EDGE[:, 1]) - D.CABIN)
        class BODY: pts = staticmethod(lambda P, T: BODY_.BODY.pts(moved(P), T))
    inside_ = SH.cabin_in; ROUGH = False
except Exception as e:
    if not isinstance(e, ImportError): print('shape.py cannot be used yet:', repr(e)[:200])
    inside_, ROUGH = _rough, True
def skin_x(y, z, off=.004, lo=.0, hi=.80):
    """Half width of the cabin at height y and depth z, off metres away from the skin."""
    y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); s = y.shape; y, z = y.ravel(), z.ravel(); a, b = np.full(len(y), lo), np.full(len(y), hi)
    for _ in range(26): m = (a + b) / 2; i = inside_(np.stack([m, y, z], 1)) < -off; a = np.where(i, m, a); b = np.where(i, b, m)
    return a.reshape(s)
def skin_y(x, z, off=.004, lo=.70, hi=1.10):
    """Height of the roof or of the windscreen above (x, z)."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); s = x.shape; x, z = x.ravel(), z.ravel(); a, b = np.full(len(x), lo), np.full(len(x), hi)
    for _ in range(26): m = (a + b) / 2; i = inside_(np.stack([x, m, z], 1)) < -off; a = np.where(i, m, a); b = np.where(i, b, m)
    return a.reshape(s)
def within(m, off=.003):
    """Cut away what would stick through the body."""
    if inside_(m.v).max() <= -off: return m
    m, out = cut(m, lambda P: inside_(P) + off); return m.pick(~out)

# ------------------------------------------------------------------ small builders
def dye(m, name): return m.set('uv', sw(name))
def cloth(m, slot): m.at.pop('pl', 0); return m.set('ci', PAL[slot])
def rev(o, d, prof, seg=16, name='steel'): return dye(lathe(prof, seg, 'z').xf(frame(o, z=d, y=(0, 1, 0) if abs(np.asarray(d, float)[1]) < .9 * np.linalg.norm(d) else (0, 0, 1))), name)
def rod(a, b, r, r2=None, seg=10, name='steel', c=.0010): a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); r2 = r if r2 is None else r2; return rev(a, b - a, [(r - c, 0), (r, c), (r2, L - c), (r2 - c, L), (r2 - c, L), (0, L)], seg, name)
def pipe(P, r, n=20, seg=8, name='rubber', **k): return dye(sweep(smooth_path(P, n) if n else np.asarray(P, float), ring(r, seg), up=k.pop('up', (.13, .2, .97)), **k), name)
def quad(w, h, M, reg=None, name=None, nu=1, nv=1, u=(0, 1), v=(0, 1)):
    """Flat picture of size w x h in the plane of M, looking along its z axis."""
    a, b = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing='ij'); m = grid(np.stack([(a - .5) * w, (b - .5) * h, a * 0], -1), uv=np.stack([a, b], -1)).xf(M); m.at['uv'] = region(reg, np.stack([u[0] + m.at['uv'][:, 0] * (u[1] - u[0]), v[0] + m.at['uv'][:, 1] * (v[1] - v[0])], 1)) if reg else np.tile(sw(name), (len(m.v), 1)); return m
def facet(P, step=.09, name='sheet', reg=None):
    """One plane of folded sheet metal between four corners (counter-clockwise from the side one sees)."""
    P = np.asarray(P, float); nu = max(1, int(round(np.linalg.norm(P[1] - P[0]) / step))); nv = max(1, int(round(np.linalg.norm(P[3] - P[0]) / step))); a, b = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing='ij'); a, b = a[..., None], b[..., None]
    m = grid(P[0] * (1 - a) * (1 - b) + P[1] * a * (1 - b) + P[2] * a * b + P[3] * (1 - a) * b); n = np.cross(P[1] - P[0], P[3] - P[0]); n /= np.linalg.norm(n); m = m if m.n[0] @ n > 0 else m.flip(); m.n[:] = n
    if reg: L = np.array([np.linalg.norm(P[1] - P[0]), np.linalg.norm(P[3] - P[0])]); q = m.at['uv'] / .55; m.at['uv'] = region(reg, np.stack([.03 + .94 * (q[:, 0] % 1.0001), .05 + .9 * np.clip(q[:, 1] * 2, 0, 1)], 1))
    else: dye(m, name)
    return m
def rivets(a, b, n, pitch=.045, r=.0036, name='alu'):
    """A row of flat rivet heads from a to b on a surface with the normal n."""
    a, b, n = (np.asarray(q, float) for q in (a, b, n)); k = max(2, int(round(np.linalg.norm(b - a) / pitch)) + 1); return join([rev(a + (b - a) * t, n, [(r, 0), (r * .72, r * .42), (0, r * .55)], 6, name) for t in np.linspace(0, 1, k)])
def screw(p, n, r=.0038, name='screw'): return rev(p, n, [(r, 0), (r * .92, r * .7), (r * .48, r * .8), (r * .40, r * .3), (0, r * .3)], 7, name)

# ------------------------------------------------------------------ steering wheel, frame: x right, y up in its plane, z towards the driver
@njit
def _spokes(x, y, z, T):
    r = math.sqrt(x * x + y * y); zc = -.030 * (1 - sst(.036, .128, r)); d = smax(r - .0385, abs(z + .030) - .0032, .0016)
    for k in range(3):
        a = (0., math.pi, -math.pi / 2)[k]; u = x * math.cos(a) + y * math.sin(a); v = -x * math.sin(a) + y * math.cos(a); w = .0190 - .0055 * sst(.036, .080, u) + .0075 * sst(.100, .134, u)
        s = smax(abs(v) - w, max(.02 - u, u - .1335), .004); s = smax(s, abs(z - zc) - .0021, .0012)
        for q in (.0600, .0815, .1025): s = smax(s, .0076 - .0006 * (q > .1) - math.sqrt((u - q) ** 2 + v * v), .0010)
        d = smin(d, s, .003)
    return d
@njit
def _hand(x, y, z, T): r = math.sqrt(x * x + y * y); a = math.atan2(y, x) - T[1]; r -= T[0]; a *= T[0]; s = -.131 * (r - .0165) - .278 * (a + .0365) + .952 * (z - .090); return CK._hand(r + .1265, a, z, T) + .0046 * sst(-.036, -.010, s)      # the glove of the F1 driver, bent round the rim
HT = np.array([RIM, GRIP])
def _along(P):
    """Coordinates on the glove: across the hand and along it, 0 at the end of the cuff, negative towards the fingers."""
    x = np.hypot(P[:, 0], P[:, 1]) - RIM; y = RIM * (np.arctan2(P[:, 1], P[:, 0]) - GRIP); return y, -.131 * (x - .0165) - .278 * (y + .0365) + .952 * (P[:, 2] - .090)
def bent(p): r = p[0] - .1265 + RIM; a = GRIP + p[1] / RIM; return np.array([r * math.cos(a), r * math.sin(a), p[2]])
WRIST = bent(CK.WRIST)
def steering():
    out = []; n, k = 72, 10; a = np.linspace(0, 2 * math.pi, n, endpoint=False); b = np.linspace(0, 2 * math.pi, k, endpoint=False); A, Q = np.meshgrid(a, b, indexing='ij'); t = TUBE - .0006 * np.cos(2 * Q); r = RIM + t * np.cos(Q)
    rim = grid(np.stack([r * np.cos(A), r * np.sin(A), t * np.sin(Q)], -1), cu=True, cv=True, uv=None); c = rim.v[rim.f].mean(1); g = np.cross(rim.v[rim.f[:, 1]] - rim.v[rim.f[:, 0]], rim.v[rim.f[:, 2]] - rim.v[rim.f[:, 0]]); h = np.hypot(c[:, 0], c[:, 1]); core = c * [[1, 1, 0]] / h[:, None] * RIM; rim = rim if ((c - core) * g).sum() > 0 else rim.flip()
    c = rim.v[rim.f].mean(1); an = np.degrees(np.arctan2(c[:, 1], c[:, 0])); mark = np.abs(an - 90) < 5.2; out += [('cloth', cloth(rim.pick(~mark), 'suede'), 'wheel'), ('cloth', cloth(rim.pick(mark), 'mark'), 'wheel')]
    seam = np.stack([(RIM - TUBE - .0002) * np.cos(a), (RIM - TUBE - .0002) * np.sin(a), np.full(n, -.0035)], 1); out.append(('trim', dye(sweep(np.r_[seam, seam[:1]], ring(.0008, 3), up=(0, 0, 1), caps=False), 'grey'), 'wheel'))
    sp = sdf_mesh(vec(_spokes), np.zeros(1), (-.142, -.142, -.040), (.142, .045, .006), .0021, err=2.4e-4, maxlen=.05); out.append(('trim', dye(sp, 'blackalu'), 'wheel'))
    P = []
    for i in range(6): q = i * math.pi / 3 + .52; P.append(screw((.0262 * math.cos(q), .0262 * math.sin(q), -.0268), (0, 0, 1), .0040))
    P.append(rev((0, 0, -.0268), (0, 0, 1), [(.0165, 0), (.0165, .004), (.0150, .0055), (.0150, .0055), (0, .0055)], 18, 'black')); P.append(quad(.027, .027, T4((0, 0, -.0211)), 'hub'))
    P.append(dye(lathe([(.034, -.0335), (.034, -.044), (.026, -.048), (.026, -.060), (.030, -.062), (.030, -.074), (.021, -.078), (.019, -.095), (.019, -.24)][::-1], 16, 'z'), 'darkmetal'))      # quick release and column
    for s in (-1, 1):      # a small box with two buttons on each side, for the thumbs
        M = T4((s * .1010, -.0005, .0055)); P.append(dye(box(.0230, .0330, .0120, .0032, 1).xf(M), 'black'))
        for v, col in ((.0080, 'red' if s < 0 else 'yellow'), (-.0080, 'white' if s < 0 else 'green')): P.append(rev((s * .1010, -.0005 + v, .0110), (0, 0, 1), [(.0056, 0), (.0056, .0018), (.0050, .0018), (.0050, .0018), (.0050, .0040), (.0040, .0048), (.0040, .0048), (0, .0050)], 10, col))
        P.append(pipe([(s * .090, -.012, .001), (s * .070, -.013, -.010), (s * .044, -.010, -.026), (s * .030, -.004, -.036)], .0017, 8, 5, 'black'))
    out.append(('trim', join(P), 'wheel'))
    r = sdf_mesh(vec(_hand), HT, (.075, -.09, -.05), (.225, .115, .125), .0019, err=3.6e-4, maxlen=.025); c = r.v[r.f]; r = r.pick((np.hypot(np.hypot(c[..., 0], c[..., 1]) - RIM, c[..., 2]) - TUBE).max(1) > .0006); u, w = _along(r.v); r.at['uv'] = np.stack([u, w], 1)
    for a, b in ((-.0085, 'glove'), (-.0225, 'glove2'), (-9., 'glove')):      # black edge, coloured band, hand
        r, k = cut(r, lambda P, a=a: _along(P)[1] - a); m = r.pick(k); r = r.pick(~k); out += [('cloth', cloth(m.copy(), b), 'haR'), ('cloth', cloth(m.mirror(), b), 'haL')] if len(m.f) else []
    return out

# ------------------------------------------------------------------ gear lever: frame of its bone = joint, y along the lever
def lever():
    k = KNOB; P = [rod((0, .06, 0), (0, k - .045, 0), .0062, .0052, 10, 'steel'), rev((0, k - .050, 0), (0, 1, 0), [(.0100, 0), (.0135, .006), (.0150, .022), (.0148, .060), (.0132, .084), (.0090, .094), (0, .097)], 16, 'black'), rev((0, k - .054, 0), (0, 1, 0), [(.0112, 0), (.0118, .003), (.0112, .006), (.0112, .006), (0, .006)], 14, 'alu')]
    return [('trim', join(P), 'lever')]
def gate():
    """Box beside the driver's right leg with an open gate for five gears and reverse."""
    x0, x1, y1, z0, z1 = .466, .582, .436, -.500, -.205; C = [facet([(x0, .30, z0), (x0, .30, z1), (x0, y1, z1), (x0, y1, z0)], .07), facet([(x0, .30, z1), (x1, .30, z1), (x1, y1, z1), (x0, y1, z1)], .07), facet([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], .045)]
    c = PIVOT[[0, 2]] + [-(y1 - PIVOT[1]) * math.tan(TILT) * -1, 0]; P = []; w, L = .0070, .0235; S = .0165
    H = [(-S - w, -L), (-S + w, -L), (-S + w, -w), (-w, -w), (-w, -L), (w, -L), (w, -w), (S - w, -w), (S - w, -L), (S + w, -L), (S + w, L), (S - w, L), (S - w, w), (w, w), (w, L), (-w, L), (-w, w), (-S + w, w), (-S + w, L), (-S - w, L)]
    hole = outline([(a, b, .002) for a, b in H], .002, .02); o = outline([(-.043, -.055), (.043, -.055), (.043, .055), (-.043, .055)], .008, .03); p = plate(o, .004, lambda q: np.stack([q[:, 0] + c[0], np.full(len(q), y1 + .0065), q[:, 1] + c[1]], 1), step=.03, edge=1, holes=[hole]); p.at['uv'] = region('brush', np.stack([(p.v[:, 0] - c[0]) / .30 + .5, (p.v[:, 2] - c[1]) / .16 + .5], 1)); P.append(p)
    P.append(quad(.062, .082, T4((c[0], y1 + .0012, c[1]), rx=-math.pi / 2), name='hole')); P += [screw((c[0] + a * .036, y1 + .0085, c[1] + b * .047), (0, 1, 0)) for a in (-1, 1) for b in (-1, 1)]; P.append(rivets((x0 + .008, y1, z1 - .010), (x1 - .012, y1, z1 - .010), (0, 1, 0), .036)); P.append(rivets((x0 - .0002, y1 - .018, z0 + .012), (x0 - .0002, y1 - .018, z1 - .012), (-1, 0, 0), .045))
    return [('carbon', join(C), 'root'), ('trim', join(P), 'root')]

# ------------------------------------------------------------------ dash
LCD = T4((X0, .5890, -.6000), rx=-16 * RAD); PANEL = T4((-.030, .5785, -.5750), rx=-27 * RAD, ry=13 * RAD); SIDE = T4((.500, .5820, -.5480), rx=-24 * RAD, ry=-17 * RAD)
@njit
def _dash(x, y, z, T):
    """Beam from door to door with a hood over the display; the front edge follows the foot of the windscreen (cut later)."""
    u = (x - .27); back = -.600 - .012 * sst(.10, -.10, x) - .020 * sst(-.15, -.48, x) + .040 * sst(.40, .54, x); top = .640 - .055 * max(-z - .60, 0.) - 1.3 * max(-z - .80, 0.) ** 2 - .006 * sst(.45, .56, x); d = smax(smax(y - top, .536 - y, .010), z - back, .014); d = smax(d, abs(x - .010) - .600, .01); d = smax(d, -.99 - z, .01); d = smax(d, .568 - y, .012)
    c, s = math.cos(-.279), math.sin(-.279); dy, dz = y - .5738, z + .6529; v, w = dy * c + dz * s, -dy * s + dz * c; h = rbox(u, v - .0045, w, .1400, .0585, .0800, .024); d = smin(d, h, .026); r = rbox(u, v - .0030, w - .090, .1250, .0530, .0400, .010); d = smax(d, -r, .003)
    return d
DASH = vec(_dash); NONE = np.zeros(1)
def instrument(M):
    """Digital display: housing, picture, row of shift lights, two buttons."""
    P = [dye(box(.2440, .1010, .0220, .0060, 1).xf(M @ T4((0, .0045, -.0110))), 'lcdframe'), quad(.2250, .0750, M @ T4((0, -.0035, .0006)), 'lcd', nu=2), quad(.1160, .0086, M @ T4((0, .0395, .0006)), 'leds')]
    P += [rev((M @ np.r_[a, -.0465 + .0005, 0, 1])[:3], M[:3, 2], [(.0030, 0), (.0030, .0024), (.0022, .0030), (0, .0030)], 8, 'grey') for a in (-.030, -.010, .010, .030)]; return join(P)
def disc(r, M, reg, u=(0, 1), n=22):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False); v = np.r_[[[0, 0, 0]], np.stack([r * np.cos(a), r * np.sin(a), a * 0], 1)]; f = np.stack([np.zeros(n, int), 1 + np.arange(n), 1 + (np.arange(n) + 1) % n], 1); m = Mesh(v, f, np.tile([0, 0, 1.], (n + 1, 1))); q = v[:, :2] / (2 * r) + .5; m.at['uv'] = region(reg, np.stack([u[0] + q[:, 0] * (u[1] - u[0]), q[:, 1]], 1)); return m.xf(M)
def face_z(m, x, y):
    """Depth of the front of the dash at a place (x, y)."""
    c = m.v[m.f].mean(1); k = np.argsort(np.hypot(c[:, 0] - x, c[:, 1] - y) + (m.n[m.f].mean(1)[:, 2] < .6) * 9)[:4]; return float(c[k, 2].max())
def toggle(M, u, v, up=1, name='steel', guard=False):
    p = (M @ np.r_[u, v, 0, 1])[:3]; n, y = M[:3, 2], M[:3, 1]; d = n + y * .42 * up; d /= np.linalg.norm(d); P = [rev(p, n, [(.0066, 0), (.0066, .0022), (.0052, .0030), (.0040, .0030), (.0040, .0030), (.0036, .0058), (0, .0058)], 6, 'steel'), rod(p + n * .004, p + d * .0225, .0019, .0031, 7, name, .0012)]
    if guard: P.append(dye(box(.0115, .0250, .0080, .0025, 1).xf(M @ T4((u, v + .0070, .0195), rx=-.55)), 'red')); P += [dye(box(.0016, .0180, .0170, .0006, 1).xf(M @ T4((u + s * .0066, v + .0060, .0090))), 'redmetal') for s in (-1, 1)]
    return join(P)
def knob(M, u, v, r, h, name, ring_='darkmetal', seg=12):
    p = (M @ np.r_[u, v, 0, 1])[:3]; return join([rev(p, M[:3, 2], [(r + .0022, 0), (r + .0022, .0016), (r + .0010, .0026), (r, .0026)], seg, ring_), rev(p, M[:3, 2], [(r, .001), (r, h * .70), (r * .80, h), (r * .80, h), (0, h)], seg, name)])
def dial(M, u, v, k, r=.0215):
    p = (M @ np.r_[u, v, 0, 1])[:3]; f = quad(2 * r, 2 * r, M @ T4((u, v, .0022)), 'gauge', u=(k / 3, (k + 1) / 3)); return join([rev(p, M[:3, 2], [(r + .0026, 0), (r + .0026, .0050), (r + .0012, .0066), (r - .0006, .0056), (r - .0010, .0020)], 22, 'black'), f, rev(p + M[:3, 2] * .0024, M[:3, 2], [(.0022, 0), (.0022, .0014), (0, .0018)], 8, 'black')])
LX = np.linspace(-.60, .60, 61)
def sst_(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def lip():
    """Height of the front edge of the cover on the glass, over LX: from every place of the driver's head it just covers the foot of the glass, and nothing of the road."""
    if ROUGH: return np.full(61, .634)
    from scipy.ndimage import gaussian_filter1d
    def top_(x, z):
        a, b = np.full(x.shape, .10), np.full(x.shape, 1.1)
        for _ in range(20): m = (a + b) / 2; i = SH.BODY.pts(np.ascontiguousarray(np.stack([x, m, z], -1).reshape(-1, 3)), SH.TAB).reshape(x.shape) < 0; a = np.where(i, m, a); b = np.where(i, b, m)
        return a
    ph = np.arange(-60, 32.1, 2.) * RAD; r = np.arange(.30, 1.20, .008); s = np.arange(.30, 1.40, .004); Q = []
    for d in ((0, 0), (.05, 0), (-.05, 0), (0, -.0605), (.036, -.043), (-.036, -.043), (0, .022), (.045, .010), (-.045, .010)):      # sideways in curves, forward when braking
        e = EYE + [d[0], .004, d[1]]; A, R = np.meshgrid(ph, r, indexing='ij'); x, z = e[0] + R * np.sin(A), e[2] - R * np.cos(A); ok = (np.abs(x) < .60) & (z > -1.30); y = np.where(ok, top_(np.clip(x, -.60, .60), np.maximum(z, -1.30)), -1.); w = SH.screen(np.stack([x, y, z], -1).reshape(-1, 3)).reshape(x.shape); el = np.arctan2(y - e[1], R)
        hit = (w > 0) & (z < -.35); q = hit.any(1); hit, el, a = hit[q], el[q], ph[q]; n = np.arange(len(a)); k = np.array([np.flatnonzero(i).max() + 1 for i in hit]); t = el[n, k] + .30 * RAD
        P = np.stack([e[0] + s * np.sin(a)[:, None], e[1] + s * np.tan(t)[:, None], e[2] - s * np.cos(a)[:, None]], -1); g = inside_(P.reshape(-1, 3)).reshape(P.shape[:2]) + .0045; j = np.argmax((g > 0) & (P[..., 2] < -.35), 1); f = (g[n, j - 1] / (g[n, j - 1] - g[n, j]))[:, None]; Q.append(P[n, j - 1] * (1 - f) + P[n, j] * f)
    Q = np.concatenate(Q); h = np.array([Q[np.abs(Q[:, 0] - x) < .022, 1].max(initial=0) for x in LX]); k = h > 0; h = gaussian_filter1d(np.interp(LX, LX[k], h[k]), 1.2, mode='nearest') + .001; return h
def dash():
    m = sdf_mesh(DASH, NONE, (-.615, .505, -1.0), (.635, .715, -.530), .0050, err=5.5e-4, maxlen=.085); m, w = cut(within(m, .0035), lambda P: P[:, 2] + .742); m = m.pick(w); slope = lambda P: (lambda g: np.maximum(np.minimum(g[:, 1] / np.linalg.norm(g, axis=1) - .55, (P[:, 1] - .592) * 30), (P[:, 1] - .627) * 30))(grad(DASH, NONE, P, 1e-3)); m, lid = cut(m, slope); top, face = m.pick(lid), m.pick(~lid)
    # cover from the front of the dash to the glass: it rises to the edge lip() and then follows the glass down to its foot, so that nobody looks into the footwell from outside
    u = np.linspace(-.590, .590, 49); L = np.interp(u, LX, lip()); z0 = -.676; zg = np.linspace(z0 - .02, -1.05, 120); G = skin_y(*np.meshgrid(u, zg, indexing='ij'), .0045, .40); zl = np.array([zg[np.flatnonzero(g > l).max(initial=0)] for g, l in zip(G, L)]); t = np.linspace(0, 1, 8); y0 = .6404 - .055 * (-z0 - .60) - .006 * np.clip((u - .45) / .11, 0, 1)
    Z = np.concatenate([z0 + (zl[:, None] - z0) * t, zl[:, None] + (-1.05 - zl[:, None]) * np.linspace(0, 1, 8)[1:]], 1); H = np.concatenate([y0[:, None] + (L - y0)[:, None] * (t * t * (3 - 2 * t)), np.repeat(L[:, None], 7, 1)], 1); X = np.repeat(u[:, None], 15, 1); Y = np.minimum(H, skin_y(X, Z, .0045, .40)); c = grid(np.stack([X, Y, Z], -1)); c = c if c.n[len(c.n) // 2, 1] > 0 else c.flip(); f = c.v[c.f]; c = c.pick((f[:, :, 1].min(1) > .455) & (np.ptp(f[:, :, 1], axis=1) < .10)); top = join([boxuv(top), boxuv(c)])
    out = [('cloth', cloth(top, 'foam'), 'root'), ('carbon', face, 'root'), ('trim', instrument(LCD), 'root')]; P = []
    # panel with the switches, left of the display
    o = outline([(-.140, -.060), (.140, -.060), (.140, .060), (-.140, .060)], .010, .035); q = plate(o, .0034, lambda p: np.stack([p[:, 0], p[:, 1], np.zeros(len(p))], 1), step=.05, edge=1).xf(PANEL); L = np.linalg.inv(PANEL); l = q.v @ L[:3, :3].T + L[:3, 3]; q.at['uv'] = region('panel', np.stack([l[:, 0] / .280 + .5, l[:, 1] / .120 + .5], 1)); P.append(q); S = PANEL @ T4((0, 0, .0017))
    P += [screw((S @ np.r_[a * .131, b * .051, 0, 1])[:3], S[:3, 2], .0034, 'blackalu') for a in (-1, 1) for b in (-1, 1)]; P += [dial(S, u, .0280, k) for k, u in enumerate((-.1060, -.0540, -.0020))]
    P += [knob(S, .0420 + .0215 * i, .0390, .0052, .0062, c_, seg=10) for i, c_ in enumerate(('lampgreen', 'lampoff', 'lampamber', 'lampoff'))]; P += [knob(S, .0400 + .0190 * i, .0130, .0050, .0085, c_, 'white', 10) for i, c_ in enumerate(('black', 'black', 'black', 'red', 'black'))]
    P += [toggle(S, -.1130 + .0323 * i, -.0270, u_, guard=i == 7) for i, u_ in enumerate((1, 1, -1, 1, -1, -1, 1, -1))]
    # small panel at the right-hand end: starter, ignition, wiper
    o = outline([(-.052, -.036), (.052, -.036), (.052, .036), (-.052, .036)], .008, .03); q = plate(o, .0030, lambda p: np.stack([p[:, 0], p[:, 1], np.zeros(len(p))], 1), step=.05, edge=1).xf(SIDE); L = np.linalg.inv(SIDE); l = q.v @ L[:3, :3].T + L[:3, 3]; q.at['uv'] = region('side', np.stack([l[:, 0] / .104 + .5, l[:, 1] / .072 + .5], 1)); P.append(q); S = SIDE @ T4((0, 0, .0015))
    P += [knob(S, -.030, .010, .0100, .0080, 'green', 'alu', 16), toggle(S, .002, .006, 1, guard=True), knob(S, .034, .010, .0085, .0130, 'black', 'alu', 14)]; P += [screw((S @ np.r_[a * .046, b * .030, 0, 1])[:3], S[:3, 2], .0030, 'blackalu') for a in (-1, 1) for b in (-1, 1)]
    for x in (-.255, -.345): z = face_z(face, x, .592) + .0015; P += [disc(.0245, T4((x, .592, z)), 'vent', (0, .57)), rev((x, .592, z - .002), (0, 0, 1), [(.0290, 0), (.0290, .005), (.0262, .008), (.0240, .0065), (.0235, .002)], 22, 'black')]
    P.append(quad(.0880, .0160, T4((-.300, .5520, face_z(face, -.300, .552) + .0012)), 'tag'))                      # name plate
    P += [rivets((-.46, .6280, face_z(face, -.46, .624) + .0002), (-.17, .6280, face_z(face, -.17, .624) + .0002), (0, 0, 1), .042), pipe([(-.20, .536, -.66), (-.12, .521, -.62), (.0, .516, -.625), (.12, .524, -.65), (.20, .528, -.69)], .0085, 16, 7, 'black'), pipe([(-.22, .528, -.655), (-.10, .509, -.615), (.03, .507, -.62), (.14, .517, -.66)], .0045, 12, 5, 'wireyellow'), pipe([(-.21, .542, -.655), (-.08, .529, -.61), (.02, .527, -.615), (.12, .535, -.65)], .0040, 12, 5, 'red')]
    out.append(('trim', join(P), 'root')); return out

# ------------------------------------------------------------------ seat
@njit
def _seat(x, y, z, T):
    x = abs(x); c, s = .9543, .2988; u = (y - .160) * c + (z - .060) * s; w = -(y - .160) * s + (z - .060) * c; d = rbox(x, u - .285, w - .060, .215, .310, .030, .028); d = smin(d, rbox(x - .226, u - .250, w - .000, .024, .245 - .03 * sst(.02, -.08, w), .085, .022), .035); d = smin(d, rbox(x, y - .112, z + .110, .222, .036, .190, .030), .05)
    d = smin(d, rbox(x - .222, y - .180, z + .140, .024, .075, .190, .022), .03); h = rbox(x, u - .672, w - .052, .120, .080, .026, .024); h = smin(h, rbox(x - .134, u - .665, w + .004, .017, .078 - .02 * sst(.0, -.06, w), .070, .016), .03); d = smin(d, h, .02); return d + .0012 * math.cos(u * 62.) * sst(.10, .16, u) * sst(.17, .13, x)

# ------------------------------------------------------------------ driver: x counted from the middle of the seat
@njit
def _body(x, y, z, T):
    x = abs(x); d = capsule(x, y, z, 0., .632, .122, .148, .627, .119, .070, .063); d = smin(d, ellipsoid(x, y - .500, z - .062, .168, .180, .112), .06); d = smin(d, ellipsoid(x, y - .335, z + .032, .150, .140, .112), .06); d = smin(d, ellipsoid(x, y - .225, z + .080, .165, .105, .120), .06); d = smin(d, capsule(x, y, z, 0., .64, .118, 0., .745, .098, .060, .057), .035)
    d = smin(d, capsule(x, y, z, .092, .205, -.12, .130, .380, -.530, .080, .061), .05); d = smin(d, capsule(x, y, z, .130, .380, -.530, .088, .190, -.905, .060, .043), .03)
    return d + .0026 * math.sin(y * 74. + 5 * math.sin(x * 15.) + 9 * z) * sst(.16, .28, y) * (1 - .6 * sst(.60, .66, y)) + .0021 * math.sin(z * 58. + 2.2 * math.sin(x * 26. + y * 12.)) * sst(-.10, -.25, z)
BODY = vec(_body)
def onbody(P, off=.004):
    P = np.asarray(P, float).copy(); P[:, 0] -= X0
    for _ in range(8): P = project(BODY, NONE, P, .03, 2)
    n = grad(BODY, NONE, P, 4e-3); n /= np.linalg.norm(n, axis=1)[:, None]; return P + n * off + [X0, 0, 0], n
def strap(P, k, n=18, w=.0365):
    """Belt over the body: the first k points hang free, the others lie on the suit."""
    P = smooth_path(P, n); f = int(round(k * n)); Q, N = onbody(P); N[:f] = N[f] if f < n else (0, 1, 0); P[f:] = Q[f:]; t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; N = N - (N * t).sum(1)[:, None] * t; N /= np.linalg.norm(N, axis=1)[:, None]
    for _ in range(2): N[1:-1] = (N[:-2] + N[1:-1] * 2 + N[2:]) / 4
    m = sweep(P, superring(w, .0014, 8, 5), up=N); m.at['uv'] = m.at['uv']; return m
SEAT = vec(_seat)
def driver():
    t = sdf_mesh(BODY, NONE, (-.26, .10, -.97), (.26, .76, .26), .0068, err=1.5e-3, maxlen=.060); u = sdf_mesh(CK.ARM, np.array([L1, .058, .0500, 1.]), (-.080, -.07, -.080), (.080, L1 + .06, .080), .0046, err=1.2e-3, maxlen=.05); f = sdf_mesh(CK.ARM, np.array([L2, .0425, .0275, 0.]), (-.06, -.06, -.06), (.06, L2 + .02, .06), .0044, err=1.0e-3, maxlen=.045)
    def stripes(m, side):
        m.at = {}; r = []; m, a = cut(m, lambda P: side * P[:, 2]); back, m = m.pick(~a), m.pick(a); r.append((back, 'suit'))
        for w, c_ in ((.0185, 'suit'), (.0070, 'suit1')):
            for q in (1, -1): m, a = cut(m, lambda P, w=w, q=q: w - q * P[:, 0]); r.append((m.pick(~a), c_)); m = m.pick(a)
        return join([cloth(q.set('uv', (0, 0)), c_) for q, c_ in r + [(m, 'suit2')] if len(q.f)])
    out = []; u, f = stripes(u, -1), stripes(f, 1)
    for m in (t, u, f): m.at['uv'] = np.stack([m.v[:, 1], m.v[:, 0] + m.v[:, 2]], 1); m.at.pop('pl', 0)
    q = SEAT.pts(t.v[t.f].reshape(-1, 3), NONE).reshape(-1, 3).max(1); t = t.pick(q > -.001); t, neck = cut(t.xf(T4((X0, 0, 0))), lambda P: P[:, 1] - .668); out += [('cloth', cloth(t.pick(~neck), 'suit'), 'root'), ('cloth', cloth(t.pick(neck), 'suitdark'), 'root')]; out += [('cloth', m.copy(), b) for m, b in ((u, 'uaR'), (u, 'uaL'), (f, 'faR'), (f, 'faL'))]
    shoes = [sweep(smooth_path([(X0 + s * .088, .150, -.900), (X0 + s * .088, .200, -.925), (X0 + s * .087, .290, -.950)], 5), superring(.040, .034, 10, 2.6), up=(0, .3, 1.)) for s in (-1, 1)]; out.append(('cloth', cloth(join(shoes), 'shoe'), 'root'))
    S = []; b, nb = onbody([[X0, .372, -.16]], .010); b, nb = b[0], nb[0]
    for s in (-1, 1):
        S.append(strap([(X0 + s * .088, .668, .302), (X0 + s * .090, .706, .215), (X0 + s * .090, .705, .120), (X0 + s * .082, .640, .030), (X0 + s * .066, .530, -.055), (X0 + s * .036, .425, -.105), b + [s * .018, .022, .002]], .34))
        S.append(strap([(X0 + s * .200, .165, .055), (X0 + s * .178, .225, -.030), (X0 + s * .110, .300, -.105), b + [s * .020, -.012, .002]], 0., 10, .0255)); S.append(strap([(X0 + s * .035, .235, -.215), (X0 + s * .028, .290, -.160), b + [s * .012, -.024, .002]], 0., 6, .0200))
    out.append(('cloth', cloth(join(S), 'belt'), 'root')); P = [rev(b, nb, [(.0310, 0), (.0310, .009), (.0285, .012), (.0285, .012), (.0100, .0135), (0, .0135)], 20, 'steel'), rev(b + nb * .013, nb, [(.0190, 0), (.0190, .004), (.0170, .006), (0, .006)], 14, 'redmetal')]
    for s in (-1, 1): q, n = onbody([[X0 + s * .078, .600, .000]], .0055); P.append(dye(box(.058, .034, .0050, .002, 1).xf(frame(q[0], z=n[0], y=(0, 1, 0))), 'steel'))
    out.append(('trim', join(P), 'root')); return out
def helmet():
    sh, vis, inn = CK.helmet(); lut = {CL.PAL[k]: PAL[k] for k in CL.PAL}; sh.at['ci'] = np.array([lut[int(v)] for v in sh.at['ci'][:, 0]], float)[:, None]; sh.at.pop('pl', 0)
    c = sh.v[sh.f].mean(1) - np.array(CK.HC); out = np.array([CK._shell(*p) for p in c]) > .0025; neck, sh = sh.pick(out), sh.pick(~out); neck.at['ci'][:] = PAL['suitdark']; sh = join([sh, neck])      # the collar below the shell is black here
    sh, vis = decimate_ci(sh, 3.0e-4), decimate(vis, 5e-4, .05, border_w=20.); vis.set('ci', PAL['visor']); vis.at.pop('pl', 0); seal = dye(decimate(CK.visor_seal(), 6e-4, .06), 'black')
    return [('helmet', sh, 'head'), ('helmet', vis, 'head', dict(vis=1)), ('trim', seal, 'head')]
def decimate_ci(m, err):
    c = np.round(m.at['ci'][m.f[:, 0], 0]).astype(np.int64); u = np.zeros((len(m.v), 1)); w = Mesh(m.v, m.f, m.n); q = np.round(w.v * 5e5).astype(np.int64); _, i, inv = np.unique(q, axis=0, return_index=True, return_inverse=True); f = inv.ravel()[m.f]; k = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    V, F, N, R = simplify(m.v[i], f[k], m.n[i], 0, err, .05, 14., rid=c[k]); r = Mesh(V, F, N); r, vk = split_by(r, R); r.at['ci'] = vk[:, None].astype(float); r.at['uv'] = r.v[:, :2].copy(); return r

def seat():
    m = sdf_mesh(SEAT, NONE, (-.28, .06, -.34), (.28, .90, .36), .0068, err=1.0e-3, maxlen=.10).xf(T4((X0, 0, 0))); c = m.v[m.f].mean(1); n = m.n[m.f].mean(1); m = m.pick(~((n[:, 2] > .75) & (c[:, 2] > .12)) & ~((n[:, 1] < -.5) & (c[:, 1] < .17))); m = within(m, .002); return [('cloth', cloth(boxuv(m), 'seat'), 'root')]

# ------------------------------------------------------------------ tub of folded sheet, walls, floor
def tub():
    A, C, R = [], [], []; z0, z1, fl = -1.02, D.C_WALL - .004, .102; wx = lambda y: float(skin_x(y, 0., .003)); S = [(wx(.12) - .035, fl), (wx(.125), .125), (wx(.30), .300), (wx(.50) - .002, .500)]
    A.append(facet([(-S[0][0], fl, z1), (S[0][0], fl, z1), (S[0][0], fl, z0), (-S[0][0], fl, z0)], .16, reg='brush'))
    for i in range(3):
        (a, b), (c, d) = S[i], S[i + 1]
        for s in (1, -1): P = [(s * a, b, z1), (s * c, d, z1), (s * c, d, z0), (s * a, b, z0)]; (C if i == 2 else A).append(facet(P if s > 0 else [P[1], P[0], P[3], P[2]], .12, reg=None if i == 2 else 'brush'))
    for s in (1, -1): R += [rivets((s * (wx(y) - .0005), y, -.55), (s * (wx(y) - .0005), y, z1 - .02), (-s, .28, 0), .085) for y in (.312, .488)]
    f = facet([(-.55, fl, z0 + .001), (.55, fl, z0 + .001), (.55, .60, z0 + .001), (-.55, .60, z0 + .001)], .2, 'interior'); A.append(f)
    for x, w, y in ((X0 - .115, .026, .235), (X0 - .020, .026, .235), (X0 + .085, .030, .250)): A += [dye(box(w * 2, .085, .006, .002, 1).xf(T4((x, y, -.985), rx=-.18)), 'sheet'), rod((x, .10, -.965), (x, y, -.990), .006, seg=6, name='steel')]      # pedals
    return [('trim', within(join(A), .002), 'root'), ('carbon', within(join(C), .002), 'root'), ('trim', join(R), 'root')]
def liner():
    """Inner side of the body from the top of the tub to the edge of the windscreen, beside and in front of the dash: closes the corners of the footwell."""
    if ROUGH: return []
    P = []; z = np.linspace(-1.076, -.300, 17); a = np.radians(np.linspace(-34, 74, 17)); Z, A = np.meshgrid(z, a, indexing='ij'); d = np.stack([np.cos(A), np.sin(A), A * 0], -1).reshape(-1, 3); o = np.stack([Z * 0, np.interp(Z, [-1.076, -.85, -.5, 0], [.34, .40, .50, .60]), Z], -1).reshape(-1, 3); lo, hi = np.zeros(len(d)), np.full(len(d), 1.)
    for _ in range(22): m = (lo + hi) / 2; i = inside_(o + d * m[:, None]) < -.0025; lo = np.where(i, m, lo); hi = np.where(i, hi, m)
    m = grid((o + d * lo[:, None]).reshape(17, 17, 3)); m = m if m.n[len(m.n) // 2, 0] < 0 else m.flip(); m, w = cut(m, lambda P: SH.screen(P) + .004); m = m.pick(~w); m, w = cut(m, lambda P: np.maximum(.400 - P[:, 1], P[:, 1] - .690)); m = m.pick(~w); dye(m, 'interior'); return [('trim', join([m, m.mirror()]), 'root')]
def wall():
    """Bulkhead behind the seats, ribs, label, harness bar brackets."""
    z = D.C_WALL - .006; Y = np.r_[np.linspace(.103, .52, 6), np.linspace(.60, .985, 9)]; W = skin_x(Y, np.full(len(Y), z - .002), .003); Y, W = Y[W > .05], W[W > .05]; top = float(skin_y(0., z - .002, .003, .7)); Y = np.r_[Y, top] if top > Y[-1] + .004 else Y; W = np.r_[W, .05] if len(Y) > len(W) else W; U = np.linspace(-1, 1, 13); m = grid(np.stack([W[:, None] * U[None], np.repeat(Y[:, None], 13, 1), np.full((len(Y), 13), z)], -1)); m = m if m.n[0, 2] < 0 else m.flip(); m.n[:] = (0, 0, -1); m.at['uv'] = region('brush', np.stack([m.v[:, 0] / 1.4 + .5, (m.v[:, 1] - .05) / 1.0], 1))
    P = [m]; P += [dye(box(.014, .60, .010, .003, 1).xf(T4((x, .40, z - .005))), 'sheet') for x in (-.42, -.21, .0)]; P.append(dye(box(.95, .014, .010, .003, 1).xf(T4((0, .585, z - .005))), 'sheet')); P += [rivets((-.50, .60 + .0, z), (.50, .60, z), (0, 0, -1), .07), quad(.110, .080, T4((-.315, .690, z - .001), ry=math.pi), 'warn')]
    return [('trim', join(P), 'root')]

# ------------------------------------------------------------------ roll cage: tubes stay behind the pillars and under the roof
R_C, MIDP = .0165, .0245      # radius of the tubes; middle of the pillar behind its front edge
def inward(P, off):
    """Moves points towards the middle of the cabin until they keep the distance off to its skin."""
    P = np.asarray(P, float).copy(); c = np.array([0., .55, 0.])
    for _ in range(60):
        d = inside_(P) + off; m = d > 0
        if not m.any(): break
        q = c * [0, 1, 0] + P * [0, 0, 1] - P; q /= np.linalg.norm(q, axis=1)[:, None]; P[m] += (q * np.minimum(d, .02)[:, None] * .7)[m]
    return P
def cage():
    T, F = [], []; off = R_C + .006; zh = D.C_WALL - .055; k = 34
    y = np.linspace(.10, .80, 9); xs = np.minimum(skin_x(y, np.full(9, zh), off), .560); a = np.linspace(.80, 1., 7)[1:]; hoop = np.r_[np.stack([xs, y, np.full(9, zh)], 1), inward(np.stack([.46 - .16 * np.linspace(0, 1, 5), .86 + .13 * np.linspace(0, 1, 5), np.full(5, zh)], 1), off)]; top = float(skin_y(0., zh, off)); hoop = np.r_[hoop, [[.10, float(skin_y(.10, zh, off)), zh], [0, top, zh]]]; full = np.r_[hoop, hoop[-2::-1] * [-1, 1, 1]]; T.append(pipe(full, R_C, 44, 10, 'cage', up=(0, 0, 1)))
    front = pillar(off); full = np.r_[front, front[-2::-1] * [-1, 1, 1]]; q = smooth_path(full, 40); T.append(pipe(q, R_C, 0, 10, 'cage', up=(.1, .3, 1)))
    for s in (1, -1):
        p = front[-3] * [s, 1, 1]; q = hoop[-3] * [s, 1, 1]; r = np.stack([p + (q - p) * t for t in np.linspace(0, 1, 6)]); r = inward(r + [0, .02, 0], off); T.append(pipe(r, R_C, 12, 10, 'cage', up=(0, 1, 0)))
        if s > 0: F.append(pipe(r[1:], .0290, 10, 10, up=(0, 1, 0)))
    T.append(rod((-.545, .640, zh), (.545, .640, zh), .0165, seg=10, name='cage')); T.append(rod(hoop[9] * [1, 1, 1] - [.03, .02, 0], (-.53, .16, zh), .0165, seg=10, name='cage'))
    s = slice(int(.28 * 44), int(.45 * 44)); F.append(pipe(smooth_path(np.r_[hoop, hoop[-2::-1] * [-1, 1, 1]], 44)[8:17], .0300, 0, 10, up=(0, 0, 1)))
    F = join(F); F.at['uv'] = np.stack([F.v[:, 2], F.v[:, 0] + F.v[:, 1]], 1); return [('trim', join(T), 'root'), ('cloth', cloth(F, 'foam'), 'root')]
def pillar(off):
    """Front hoop from the dash up behind the right-hand pillar to the edge of the roof and across; the body tells where its pillar is, if it can."""
    p = np.asarray(SH.PILLAR, float) if not ROUGH and hasattr(SH, 'PILLAR') else np.array([(-.440, .585), (-.105, .925)]); d = (p[1] - p[0]) / np.linalg.norm(p[1] - p[0]); q = p[0] + (p[1] - p[0]) * np.linspace(.02, .97, 7)[:, None] + np.array([d[1], -d[0]]) * MIDP; g = np.stack([skin_x(q[:, 1], q[:, 0], .001), q[:, 1], q[:, 0]], 1)
    for _ in range(80):      # towards the driver's eye, so that the pillar hides the tube
        k = inside_(g) + off; m = k > 0
        if not m.any(): break
        u = EYE - g; u /= np.linalg.norm(u, axis=1)[:, None]; g[m] += (u * np.minimum(k + .001, .01)[:, None])[m]
    e = g[-1]; y = float(skin_y(.12, e[2], off)); return np.r_[[[min(.575, float(skin_x(.500, g[0, 2], off))), .500, g[0, 2] - .02]], g, [[e[0] * .55, min(y, e[1] + .02), e[2]], [0, float(skin_y(0., e[2], off)), e[2]]]]

# ------------------------------------------------------------------ doors
def doors():
    C, P, F = [], [], []
    for s in (1, -1):
        z = np.linspace(-.500, D.C_WALL - .015, 13); y = np.linspace(.500, sill_top(), 5); Z, Y = np.meshgrid(z, y, indexing='ij'); X = skin_x(Y, Z, .006); X -= .006 * np.sin(np.linspace(0, math.pi, 5))[None]; m = grid(np.stack([X, Y, Z], -1)); m = m if m.n[len(m.n) // 2, 0] < 0 else m.flip(); C.append(m if s > 0 else m.mirror())
        x, h = float(skin_x(.575, .0, .010)), .575; q = [rod((x - .002, h, .040), (x - .032, h, .040), .0065, seg=8, name='blackalu'), dye(box(.012, .020, .105, .005, 1).xf(T4((x - .036, h, .000))), 'blackalu'), rod((x - .004, h + .024, .090), (x - .004, h + .024, .300), .0035, seg=6, name='steel'), *[rivets((float(skin_x(y, a, .0065)), y, a), (float(skin_x(y, b, .0065)), y, b), (-1, .1, 0), .06) for y, a, b in ((.530, -.40, -.05), (.530, .0, .30))]]
        q = join(q); P.append(q if s > 0 else q.mirror()); t = sweep(smooth_path([(x - .003, .580, -.300), (x - .030, .565, -.270), (x - .034, .560, -.215), (x - .003, .575, -.180)], 8), superring(.0014, .0130, 8, 5), up=(0, 1, 0)); F.append(t if s > 0 else t.mirror())
    return [('carbon', join(C), 'root'), ('trim', join(P), 'root'), ('cloth', cloth(join(F), 'pad'), 'root')]
def sill_top(): return .628

# ------------------------------------------------------------------ passenger's side: extinguisher, battery, electronics, pipes and wires
def gear():
    P = []; x = -.300; y = .162; c = [(-.120, y, -.440), (-.440, y, -.440)]; P.append(rev(c[0], (-1, 0, 0), [(0, 0), (.030, .004), (.050, .018), (.0575, .040), (.0575, .285), (.050, .305), (.028, .318), (.016, .322), (.016, .345), (0, .345)], 16, 'extred')); P.append(dye(box(.034, .044, .036, .005, 1).xf(T4((-.473, y, -.440))), 'steel'))
    a = np.linspace(-1.9, .5, 9); l = grid(np.stack([np.stack([np.full(9, u + .03), y + .0579 * np.sin(-a + 1.4), -.440 + .0579 * np.cos(-a + 1.4)], 1) for u in (-.235, -.385)])); c_ = l.v.mean(0); l = l if ((l.v - [-.28, y, -.44]) * l.n).sum() > 0 else l.flip(); l.at['uv'] = region('ext', np.stack([(l.v[:, 0] + .355) / .15, np.clip((l.v[:, 1] - y) / .10 + .5, 0, 1)], 1)); P.append(l)
    for u in (-.175, -.385): b = np.linspace(-.5, math.pi + .5, 14); P.append(dye(sweep(np.stack([np.full(14, u), y + .0595 * np.sin(b), -.440 + .0595 * np.cos(b)], 1), superring(.0100, .0012, 6, 5), up=np.stack([b * 0, np.sin(b), np.cos(b)], 1)), 'steel'))
    P += [dye(box(.230, .150, .170, .010, 1).xf(T4((-.330, .180, .215))), 'black'), dye(box(.240, .020, .180, .004, 1).xf(T4((-.330, .250, .215))), 'grey')]; P += [rev((-.400 + .140 * i, .260, .165), (0, 1, 0), [(.010, 0), (.010, .014), (.008, .018), (0, .018)], 10, n) for i, n in enumerate(('red', 'hoseblue'))]
    P.append(dye(box(.190, .060, .150, .006, 1).xf(T4((-.300, .125, -.120))), 'blackalu')); P += [dye(box(.186, .012, .0035, .001, 1).xf(T4((-.300, .160, -.180 + .017 * i))), 'blackalu') for i in range(8)]; P += [rev((-.205 + .0, .125, -.160 + .038 * i), (1, 0, 0), [(.0125, 0), (.0125, .018), (.0110, .022), (.0110, .022), (0, .022)], 12, 'alu') for i in range(3)]
    for i, (n, r) in enumerate((('black', .0095), ('black', .0065), ('hose', .0080))): P.append(pipe([(-.183, .125, -.160 + .038 * i), (-.130, .130, -.180 + .03 * i), (-.085 - .012 * i, .105, -.300), (-.070 - .02 * i, .110, -.520), (-.090 - .02 * i, .260, -.650), (-.110 - .02 * i, .500, -.690)], r, 15, 6, n))
    for s, n in ((.0, 'hosered'), (.024, 'hoseblue')): P.append(pipe([(-.500 - .3 * s, .185 + s, .340), (-.500 - .3 * s, .185 + s, .100), (-.500 - .3 * s, .185 + s, -.300), (-.500 - .3 * s, .200 + s, -.700), (-.490 - .3 * s, .220 + s, -1.0)], .0088, 9, 7, n)); P += [rev((-.500 - .3 * s, .185 + s, z), (0, 0, 1), [(.0112, 0), (.0118, .003), (.0118, .016), (.0112, .019)], 8, 'nut') for z in (.14, -.26)]
    P.append(pipe([(-.400, .262, .165), (-.430, .285, .060), (-.472, .262, -.060), (-.488, .245, -.340), (-.480, .260, -.700), (-.440, .420, -.900)], .0060, 16, 6, 'red')); P.append(pipe([(-.260, .262, .165), (-.240, .300, .120), (-.130, .200, .000), (-.110, .120, -.080)], .0060, 12, 6, 'black'))
    return [('trim', join(P), 'root')]

# ------------------------------------------------------------------ roof, seen from inside: loom along the edge of the windscreen, two ribs, reading lamp
def roof():
    P = []; edge = lambda x, d=0.: (lambda z: np.stack([x, skin_y(x, z, .0055), z], -1))(SH.edge(x) + .030 + d); x = np.linspace(-.400, .400, 13); l = edge(x); l[[0, -1], 1] += .012; P.append(pipe(l, .0042, 20, 5, 'black')); P += [dye(box(.012, .008, .016, 0, 1).xf(T4(p)), 'blackalu') for p in edge(np.linspace(-.36, .36, 7))]; P += [rev(p, (0, -1, .12), [(.0034, 0), (.0026, .0016), (0, .0020)], 6, 'blackalu') for p in edge(np.linspace(-.40, .40, 13), .020) + [0, .004, 0]]
    for q in (.02, -.30): a = np.linspace(-.22, .30, 8); b = np.full(8, q); y = skin_y(b, a, .004); P.append(dye(sweep(np.stack([b, y, a], 1), superring(.013, .006, 3, 4), up=(0, 1, 0)), 'blackalu'))
    p = edge(np.array([-.02]), .045)[0]; P += [dye(box(.050, .016, .030, .004, 1).xf(T4(p - [0, .006, 0])), 'black'), rev(p + [.012, -.013, .0], (0, -1, .3), [(.0075, 0), (.0075, .004), (0, .006)], 10, 'lampoff')]
    return [('trim', join(P), 'root')]

def seal(a0=0):
    """Rubber strip round the upper edge of the windscreen and down the pillars, on the inner skin: hides the joint between frame and skin."""
    if ROUGH: return []
    a = np.radians(np.linspace(a0, 90, 30)); z = np.linspace(-.72, .0, 181); A, Z = np.meshgrid(a, z, indexing='ij'); d = np.stack([np.cos(A), np.sin(A), A * 0], -1).reshape(-1, 3); o = np.stack([Z * 0, Z * 0 + .615, Z], -1).reshape(-1, 3); lo, hi = np.zeros(len(d)), np.full(len(d), .8)
    for _ in range(20): m = (lo + hi) / 2; i = inside_(o + d * m[:, None]) < -.0035; lo = np.where(i, m, lo); hi = np.where(i, hi, m)
    P = (o + d * lo[:, None]).reshape(*A.shape, 3); F = SH.view(P.reshape(-1, 3)).reshape(A.shape); G = []
    for q in (-.004, -.016, -.030):
        k = np.array([np.flatnonzero(f >= q).max(initial=0) for f in F]).clip(0, len(z) - 2); i = np.arange(len(a)); f0, f1 = F[i, k], F[i, k + 1]; t = np.clip((f0 - q) / np.maximum(f0 - f1, 1e-9), 0, 1)[:, None]; G.append(P[i, k] * (1 - t) + P[i, k + 1] * t)
    G = np.stack(G, 1); m = grid(G); c = np.array([0, .6, -.2]) - m.v; m = m if (m.n * c).sum(1).mean() > 0 else m.flip(); m = join([m, m.mirror()]); m.at['uv'] = np.stack([m.v[:, 2], m.v[:, 0]], 1); return [('cloth', cloth(m, 'rubber'), 'root')]

PARTS = dict(roof=roof, seal=seal, steering=steering, lever=lever, gate=gate, dash=dash, driver=driver, helmet=helmet, seat=seat, tub=tub, liner=liner, wall=wall, cage=cage, doors=doors, gear=gear)
FIXED = ('steering', 'lever', 'driver', 'helmet')      # do not depend on the shape of the body
