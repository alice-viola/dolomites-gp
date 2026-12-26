"""Small helpers for ground pictures: photo window, mip chain for 768 px squares, layout of a texture array"""
import sys, os, numpy as np; sys.path[:0] = ['tools', 'tools/polsa']; import grid, bc1, fill; from PIL import Image
def chain(im):
    """768 px sRGB-like uint8 -> list of BC1 mip levels 768 ... 12"""
    a = im.astype(np.float32); out = []
    while a.shape[0] >= 12: out.append(bc1.enc(a).astype('<u2').tobytes()); b = a * a; a = np.sqrt((b[::2, ::2] + b[1::2, ::2] + b[::2, 1::2] + b[1::2, 1::2]) * .25)
    return out
def array(chains): return b''.join(b''.join(c[l] for c in chains) for l in range(len(chains[0]))) # all squares of one level follow each other
def photo(i0, j0, m):
    """aerial photo, linear light, of nodes i0-m ... i0+512+m at 1.5 px per metre"""
    k = m * 3 // 2; n = 768 + 2 * k; O = np.zeros((n, n, 3), np.uint8); bi, bj = i0 // 512, j0 // 512
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            f = grid.photo(bi + di, bj + dj)
            if os.path.exists(f): im = fill.load(f, grid.X0 + (bj + dj) * 512, grid.Z0 + (bi + di) * 512, 512)
            else:
                x, z = grid.X0 + (bj + dj) * 512, grid.Z0 + (bi + di) * 512; g = f'raw/polsa/ortho/m_{z // 2048}_{x // 2048}.jpg'
                if not os.path.exists(g): im = np.zeros((768, 768, 3), np.uint8) + 70
                else: u, v = (x % 2048) // 2, (z % 2048) // 2; im = np.asarray(Image.fromarray(fill.load(g, x // 2048 * 2048, z // 2048 * 2048, 2048)).crop((u, v, u + 256, v + 256)).resize((768, 768), Image.BICUBIC))
            r, c = k + di * 768, k + dj * 768; a, b, e, h = max(r, 0), max(c, 0), min(r + 768, n), min(c + 768, n)
            if e > a and h > b: O[a:e, b:h] = im[a - r:e - r, b - c:h - c]
    return O
