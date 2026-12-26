"""Fields of the rider in the rest pose of js/car/rider.js (frame of the bike, metres). Right side; the left one is its mirror image."""
import sys, os, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../people'), os.path.join(HERE, '../car')]
from core import *
from core import _loft
REST = json.loads(subprocess.run(['node', os.path.join(HERE, 'rest.mjs')], capture_output=True, check=True).stdout); B, NB, LEN = REST['B'], REST['NB'], REST['LEN']; FR = np.array(REST['F']).reshape(NB, 4, 4).transpose(0, 2, 1)
bn = lambda k, side=1: B[k][side] if isinstance(B[k], list) else B[k]
def loc(P, k): M = FR[bn(k)]; return ((P - M[:3, 3].astype(f32)) @ M[:3, :3].astype(f32)).astype(f32)       # to the frame of a bone (right side)
def glob(p, k): M = FR[bn(k)]; return M[:3, :3] @ np.asarray(p, float) + M[:3, 3]
def tube(k, keys, L=None):
    """Superellipse sections along a bone. keys: (share of the length, ox, oz, x-, x+, z-, z+, exponent)"""
    M = FR[bn(k)]; K = np.array(keys, float); L = LEN[k] if L is None else L; T = PchipInterpolator(K[:, 0], K[:, 1:])(np.linspace(0, 1, 129)); return lambda P: _loft(P, M[:3, 3], M[:3, 0], M[:3, 1], M[:3, 2], L, T)
def ball(k, c, r): return lambda P: ell(loc(P, k), A(*c), A(*r))

# ---------------------------------------------------------------- trunk: sections along a bent spine
S0, S1 = -.15, .64; ES = PchipInterpolator([S0, 0, .06, .21, .37, .49, .56, S1], np.radians([66.5, 56.5, 52.5, 34, 12.5, 10.5, 31, 46.5])); _n = 317; SS = np.linspace(S0, S1, _n); _a = ES(SS)
def _spine():
    ds = SS[1] - SS[0]; y = np.cumsum(np.sin(_a)) * ds; z = np.cumsum(-np.cos(_a)) * ds; i = np.searchsorted(SS, 0); return np.stack([y - y[i] + FR[0, 1, 3], z - z[i] + FR[0, 2, 3]], 1)
CV = _spine()
@njit(parallel=True, **J)
def _onspine(P, C, a, S):
    """arc length, distance to the back (+) or the belly (-)"""
    o = np.empty((len(P), 2), np.float32); m = len(C)
    for i in prange(len(P)):
        y, z = P[i, 1], P[i, 2]; b = 0; q = 1e9
        for j in range(0, m, 6):
            d = (y - C[j, 0]) ** 2 + (z - C[j, 1]) ** 2
            if d < q: q = d; b = j
        for j in range(max(0, b - 6), min(m, b + 7)):
            d = (y - C[j, 0]) ** 2 + (z - C[j, 1]) ** 2
            if d < q: q = d; b = j
        ty, tz = math.sin(a[b]), -math.cos(a[b]); u = (y - C[b, 0]) * ty + (z - C[b, 1]) * tz; w = (y - C[b, 0]) * -tz + (z - C[b, 1]) * ty; o[i, 0] = S[b] + u; o[i, 1] = w
    return o
onspine = lambda P: _onspine(P, CV, _a, SS)
TR = np.array([ # s, half width, belly side, back side, exponent
    (-.135, .050, .040, .055, 2.0), (-.11, .105, .072, .098, 2.1), (-.06, .158, .098, .130, 2.2), (0, .176, .104, .138, 2.2), (.05, .170, .106, .124, 2.25), (.11, .157, .106, .104, 2.3), (.17, .150, .106, .097, 2.35), (.24, .157, .110, .106, 2.4), (.32, .172, .117, .117, 2.45), (.40, .183, .117, .121, 2.45), (.455, .176, .108, .116, 2.4), (.495, .146, .092, .104, 2.2), (.53, .098, .074, .086, 2.0), (.565, .072, .064, .071, 2.0), (.60, .066, .061, .064, 2.0), (.63, .064, .060, .062, 2.0)])
_t = PchipInterpolator(TR[:, 0], TR[:, 1:]); TT = _t(np.linspace(TR[0, 0], TR[-1, 0], 256))
@njit(parallel=True, **J)
def _trunk(P, U, T, s0, s1):
    o = np.empty(len(P), np.float32); m = len(T) - 1
    for i in prange(len(P)):
        t = min(max((U[i, 0] - s0) / (s1 - s0), 0.), 1.) * m; j = min(int(t), m - 1); f = t - j; g = 1 - f; ra = T[j, 0] * g + T[j + 1, 0] * f; rb = T[j, 1] * g + T[j + 1, 1] * f if U[i, 1] < 0 else T[j, 2] * g + T[j + 1, 2] * f; n = T[j, 3] * g + T[j + 1, 3] * f; x, z = P[i, 0], U[i, 1]
        rho = (abs(x / ra) ** n + abs(z / rb) ** n) ** (1 / n); r = math.sqrt(x * x + z * z); d = r * (1 - 1 / rho) if rho > .05 else -min(ra, rb); e = max(s0 - U[i, 0], U[i, 0] - s1); o[i] = math.sqrt(d * d + e * e) if d > 0 and e > 0 else max(d, e)
    return o
def trunk(P): return _trunk(P, onspine(P), TT, TR[0, 0], TR[-1, 0])

# ---------------------------------------------------------------- limbs. arms: -z is the side of the elbow cap; legs: +z is the side of the knee cap; x+ points away from the body
SH = FR[bn('ua')][:3, 3]; EL = FR[bn('el')][:3, 3]; HP = FR[bn('th')][:3, 3]; KN = FR[bn('kn')][:3, 3]; WR = glob((0, LEN['fa'], 0), 'fa')
_ua = tube('ua', [(0, 0, 0, .054, .066, .064, .062, 2.1), (.2, .002, 0, .057, .065, .063, .061, 2.1), (.45, 0, .002, .054, .058, .059, .060, 2.1), (.7, 0, .001, .050, .052, .054, .053, 2.1), (1, 0, 0, .045, .046, .048, .046, 2)])
_fa = tube('fa', [(0, 0, 0, .046, .046, .048, .046, 2), (.2, .001, .002, .049, .051, .048, .050, 2.1), (.45, 0, .002, .045, .047, .044, .046, 2.1), (.75, 0, 0, .037, .038, .035, .036, 2), (1, 0, 0, .033, .033, .030, .031, 2)])
_elb = ball('el', (0, -.002, -.010), (.045, .058, .049)); _del = ball('ua', (.004, .012, -.002), (.067, .078, .071))
def arm(P): return union(.022, _ua(P), _fa(P), _elb(P))
_tz = lambda P: cap(P, glob((.040, .232, .030), 'chest'), glob((.150, .214, .004), 'chest'), .052, .055)
_th = tube('th', [(0, .000, -.005, .080, .086, .098, .086, 2.15), (.15, .003, -.005, .085, .092, .100, .092, 2.2), (.35, .002, -.002, .082, .087, .092, .090, 2.2), (.6, 0, 0, .070, .074, .076, .078, 2.2), (.82, 0, 0, .060, .063, .064, .068, 2.1), (1, 0, 0, .056, .058, .058, .062, 2)])
_sh = tube('sh', [(0, 0, -.002, .054, .056, .056, .060, 2), (.12, 0, -.006, .054, .057, .060, .056, 2.1), (.30, 0, -.010, .054, .057, .062, .050, 2.1), (.5, 0, -.006, .048, .049, .054, .045, 2.1), (.75, 0, 0, .038, .038, .042, .038, 2), (1, 0, 0, .034, .034, .038, .036, 2)])
_kne = ball('kn', (.002, 0, .014), (.056, .070, .057))
def leg(P): return union(.026, _th(P), _sh(P), _kne(P))
def pads(P):  # protectors under the leather: hips, shoulders, forearms, shins
    return np.minimum.reduce([ball('pelvis', (.150, .015, .022), (.040, .075, .062))(P), ball('fa', (.006, .105, -.018), (.036, .085, .036))(P), ball('ua', (.016, .008, -.014), (.063, .070, .066))(P)])
def suit(P):
    """The leather suit as a smooth body, whole figure."""
    Q = mirror(P); t = smin(trunk(P), _tz(Q), .05); a = smin(arm(Q), _del(Q), .03); d = smin(smin(t, a, .045), leg(Q), .036); return smin(d, pads(Q), .024)
LO, HI = (-.56, .12, -.62), (.56, 1.42, .66)
if __name__ == '__main__':
    import time; t = time.time(); V, F = mesh(suit, LO, HI, .006); print(len(V), len(F), 'box', V.min(0), V.max(0), '%.1f s' % (time.time() - t)); area = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1).sum() / 2; print('area', area); import geo, pack; m = geo.Mesh(V, F, normals(V, F), ci=0., ao=1.); print(pack.write(os.path.join(HERE, '../../lab/rider/view.bin'), [('a', m)], dict(palette=[[.02, .06, .35, 0]])))
