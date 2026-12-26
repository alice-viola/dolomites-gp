"""Aerial photo 2015 of the province: every 512 m block of the strip at 768 px, and the valley around it in squares of 2048 m at 1024 px"""
import sys, os, json, numpy as np; sys.path[:0] = ['tools', 'tools/stage']; import grid, ortho; P = np.load('data/rovereto/centerline.npz')['p']; B = grid.blocks(P, 350); json.dump(B, open('data/rovereto/blocks.json', 'w'))
near = [(ortho.url(grid.X0 + b * 512, grid.Z0 + a * 512, 512, 768), f'raw/rovereto/ortho/n_{a}_{b}.jpg') for a, b in B]
S = sorted({(int((z + d) // 2048), int((x + c) // 2048)) for x, z in P[::40] for c in (-1700, 0, 1700) for d in (-1700, 0, 1700)}); json.dump(S, open('data/rovereto/mid.json', 'w'))
mid = [(ortho.url(b * 2048, a * 2048, 2048, 1024), f'raw/rovereto/ortho/m_{a}_{b}.jpg') for a, b in S]
print(len(near), 'near', len(mid), 'mid'); ortho.fetch(near + mid); F = [f for _, f in near + mid]; print('MB', sum(os.path.getsize(f) for f in F if os.path.exists(f)) / 1e6, 'missing', sum(not os.path.exists(f) or os.path.getsize(f) < 1500 for f in F))
