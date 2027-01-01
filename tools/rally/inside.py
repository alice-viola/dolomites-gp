"""Inside of the rally car, as far as it moves or is lit: driver, seat, steering wheel, sequential lever, handbrake, display and switches, taken from the cabin of the endurance car (tools/lm/cabin.py). Floor, dash, cage and the other seat belong to the mesh of the car (parts.py). Baked by python3 tools/lm/cabin_bake.py --rally"""
import os, sys, types
HERE = os.path.dirname(os.path.abspath(__file__)); import dims as D, shape as S
import numpy as np
sys.modules['shape'] = None; sys.path += [os.path.join(HERE, '../lm')] * (os.path.join(HERE, '../lm') not in sys.path)      # cabin.py does without a body
import cabin as C
from cabin import *
sys.modules['shape'] = S
# the body, seen from the frame of the cabin; for the baked shadows the windows all round are open
inside_ = C.inside_ = lambda P: S.WHOLE.pts(np.ascontiguousarray(np.asarray(P, float).reshape(-1, 3) + D.CABIN), S.TAB) + .03
open_ = lambda P: np.minimum(P[:, 1] + D.CABIN[1] - .88, 1.21 - P[:, 1] - D.CABIN[1]); ROUGH = C.ROUGH = False; SH = C.SH = types.SimpleNamespace(view=open_, WINDOWS=dict(side=open_))
RING = 'green'; PULL = (.585, .352, -.440, .360); B['pull'] = 10          # handbrake: where its lever turns, its length
HEAD_ = dict(seq=1, pull=PULL, text=dict(tag=['TREMALZO R5', 'CHASSIS 07   285 PS'], hub='07', revs=8, dials=['MAP', 'ALS', 'LAUNCH'], lamps=['OIL', 'ALT', 'TEMP', 'DIFF'], keys=['IGN', 'START', 'PUMP', 'LIGHT', 'FAN', 'WIPER', 'INTERC', 'MAIN']))
for k, v in dict(helm='#f1f1ec', helm2='#14ad1f', helmsep='#101113', suit='#e2e2dc', suit1='#14ad1f', suit2='#17181a', belt='#14a81f', glove2='#14ad1f', mark='#14ad1f', seat='#1b1c1f').items(): PALETTE[PAL[k]] = v
LCD = C.LCD = T4((X0, .6050, -.5480), rx=-14 * RAD); PANEL = C.PANEL = T4((X0 + .345, .5750, -.5450), rx=-16 * RAD, ry=-12 * RAD)
# ------------------------------------------------------------------ steering wheel: the one of the endurance car, larger
WIDE = 1.16
RIM0 = C.RIM; RIM = C.RIM * WIDE
def steering():
    """Wheel and hands for the larger rim: the hands close round it where it is."""
    small = [(g, m.xf(np.diag([WIDE, WIDE, 1., 1.])), b) for g, m, b in C.steering() if b == 'wheel']; C.RIM, C.HT = RIM, np.array([RIM, GRIP])
    try: hands = [q for q in C.steering() if q[2] != 'wheel']
    finally: C.RIM, C.HT = RIM0, np.array([RIM0, GRIP])
    return small + hands
C.RIM = RIM; WRIST = C.bent(CK.WRIST); C.RIM = RIM0
# ------------------------------------------------------------------ lever for the five gears: pull for the next one, push for the one before
def lever():
    k = KNOB; P = [rod((0, -.02, 0), (0, k - .045, 0), .0085, .0070, 10, 'blackalu'), rev((0, k - .050, 0), (0, 1, 0), [(.0110, 0), (.0150, .006), (.0165, .022), (.0168, .060), (.0150, .084), (.0100, .096), (0, .100)], 16, 'black'), rev((0, k - .054, 0), (0, 1, 0), [(.0125, 0), (.0130, .003), (.0125, .006), (.0125, .006), (0, .006)], 14, 'red'), rev((0, -.030, 0), (0, 1, 0), [(.0240, 0), (.0240, .012), (.0160, .034), (.0100, .046), (0, .046)], 14, 'black')]
    return [('trim', join(P), 'lever')]
def pull():
    """The upright lever of the hydraulic handbrake, in front of the gear lever and close to the wheel."""
    k = PULL[3]; P = [rod((0, -.02, 0), (0, k - .11, 0), .0095, .0085, 10, 'blackalu'), rev((0, k - .130, 0), (0, 1, 0), [(.0120, 0), (.0150, .006), (.0155, .050), (.0150, .110), (.0110, .126), (0, .130)], 16, 'black'), rev((0, k - .136, 0), (0, 1, 0), [(.0125, 0), (.0150, .003), (.0125, .007), (.0125, .007), (0, .007)], 14, RING), rod((0, .045, 0), (0, .038, -.085), .0070, .0070, 8, 'alu'), rev((0, .038, -.070), (0, 0, -1), [(.0120, 0), (.0120, .060), (.0100, .064), (0, .064)], 12, 'blackalu')]
    return [('trim', join(P), 'pull')]
# ------------------------------------------------------------------ display behind the wheel, panel with switches in the middle
def dial(M, u, v, k, r=.0150):
    p = (M @ np.r_[u, v, 0, 1])[:3]; n = M[:3, 2]; a = (-.6, .2, .5)[k]; d = M[:3, 1] * math.cos(a) + M[:3, 0] * math.sin(a); return join([rev(p, n, [(r + .0030, 0), (r + .0030, .0030), (r, .0045), (r, .0045), (r * .92, .0150), (r * .80, .0165), (r * .80, .0165), (0, .0165)], 20, 'black'), rod(p + n * .0168 + d * r * .20, p + n * .0168 + d * r * .86, .0014, seg=5, name='white')])
def dash():
    P = [instrument(LCD)]; shells = [boxuv(box(.262, .118, .050, .012, 1).xf(LCD @ T4((0, .0040, -.0480)))), boxuv(box(.300, .140, .046, .012, 1).xf(PANEL @ T4((0, 0, -.0250))))]
    o = outline([(-.140, -.060), (.140, -.060), (.140, .060), (-.140, .060)], .010, .035); q = plate(o, .0034, lambda p: np.stack([p[:, 0], p[:, 1], np.zeros(len(p))], 1), step=.05, edge=1).xf(PANEL); L = np.linalg.inv(PANEL); l = q.v @ L[:3, :3].T + L[:3, 3]; q.at['uv'] = region('panel', np.stack([l[:, 0] / .280 + .5, l[:, 1] / .120 + .5], 1)); P.append(q); M = PANEL @ T4((0, 0, .0017))
    P += [screw((M @ np.r_[a * .131, b * .051, 0, 1])[:3], M[:3, 2], .0034, 'blackalu') for a in (-1, 1) for b in (-1, 1)] + [dial(M, u, .0280, k) for k, u in enumerate((-.1060, -.0540, -.0020))]
    P += [knob(M, .0420 + .0215 * i, .0390, .0052, .0062, c_, seg=10) for i, c_ in enumerate(('lampoff', 'lampoff', 'lampamber', 'lampoff'))] + [knob(M, .0400 + .0190 * i, .0130, .0050, .0085, c_, 'white', 10) for i, c_ in enumerate(('black', 'black', 'black', 'red', 'black'))] + [toggle(M, -.1130 + .0323 * i, -.0270, u_, guard=i == 7) for i, u_ in enumerate((1, 1, 1, -1, -1, -1, 1, -1))]
    return [('trim', join(P), 'root'), ('carbon', join(shells), 'root')]
PARTS = dict(steering=steering, lever=lever, pull=pull, dash=dash, driver=C.driver, helmet=C.helmet, seat=C.seat); FIXED = ('driver', 'helmet')
