"""The aerial photos of the province end at the regional border: beyond it they are white. Those places get the colours of the satellite picture (10 m), with some grain."""
import sys, glob, re, functools, numpy as np; sys.path[:0] = ['tools', 'tools/garda']; import far, imagecodecs; from PIL import Image; from scipy import ndimage as nd
@functools.lru_cache(1)
def s2():
    F = glob.glob('raw/garda/far/s2/14_*'); K = [tuple(map(int, re.findall(r'14_(\d+)_(\d+)\.', f)[0])) for f in F]; x0, y0 = min(k[0] for k in K), min(k[1] for k in K); O = np.zeros(((max(k[1] for k in K) - y0 + 1) * 256, (max(k[0] for k in K) - x0 + 1) * 256, 3), np.float32)
    F12 = glob.glob('raw/garda/far/s2/12_*'); K12 = [tuple(map(int, re.findall(r'12_(\d+)_(\d+)\.', f)[0])) for f in F12]; u, v = min(k[0] for k in K12), min(k[1] for k in K12); Q = np.zeros(((max(k[1] for k in K12) - v + 1) * 256, (max(k[0] for k in K12) - u + 1) * 256, 3), np.float32)
    for f, (x, y) in zip(F12, K12): Q[(y - v) * 256:(y - v + 1) * 256, (x - u) * 256:(x - u + 1) * 256] = imagecodecs.imread(f)[..., :3]
    for f, (x, y) in zip(F, K):
        im = imagecodecs.imread(f)[..., :3]; assert im.shape[0] == 256; O[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = im
    return (O, x0, y0, 256, 14), (Q, u, v, 256, 12), (min(k[0] for k in K), max(k[0] for k in K))
def load(f, x, z, size):
    """RGB picture of the square (x, z, size) with the white parts replaced"""
    im = np.asarray(Image.open(f).convert('RGB')); m = im.min(-1); L, _ = nd.label(m >= 215); k = np.unique(L[nd.binary_opening(m >= 248, np.ones((9, 9)))]); w = np.isin(L, k[k > 0]) # the whole white piece, with the grey dots of the JPEG at its edge
    if w.mean() < .004: return im
    w = nd.binary_dilation(w, iterations=4); n = im.shape[0]; q = (np.arange(n) + .5) / n * size; X, Z = np.meshgrid(x + q, z + q); a, b, _ = s2(); c14 = far.sample(a, X, Z); c = np.where(c14.sum(-1, keepdims=True) > 20, c14, far.sample(b, X, Z)); g = np.random.default_rng(int(abs(x + z))).normal(0, 1, (n, n)); g = nd.gaussian_filter(g, 1.2) * 3.2 + nd.gaussian_filter(g, 5) * 9; c = 255 * (np.clip(c, 0, 255) / 255) ** .80 * (1 + .16 * np.clip(g, -2, 2))[..., None]; k = nd.gaussian_filter(w.astype(np.float32), 3)[..., None]; k = np.maximum(k, w[..., None]); return np.clip(im * (1 - k) + c * k, 0, 255).astype(np.uint8)
