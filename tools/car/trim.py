"""Layout of the shared trim sheet (drawn at runtime by js/car/textures.js). Written into the pack header so both sides agree."""
import numpy as np
SIZE = 1024
# name: (sRGB hex, roughness, metalness)
SW = dict(black=('#0b0b0c', .62, 0), rubber=('#101011', .80, 0), magnesium=('#b2b5ba', .30, .88), darkmetal=('#3a3b3d', .42, .85), steel=('#8d9094', .28, 1), titanium=('#8f8a84', .30, 1), alu=('#b9bcc0', .32, 1), gold=('#c89a3c', .28, 1), nut=('#d8a21a', .30, .95), caliper=('#a9852f', .38, .9),
          yellow=('#ffc20a', .38, 0), blue=('#0b2f9c', .38, 0), white=('#e9e9e4', .42, 0), red=('#c01414', .40, 0), green=('#159a3c', .42, 0), orange=('#ef6a10', .42, 0), mirror=('#e8edf2', .035, 1), wood=('#4a3423', .78, 0), carbonblack=('#141518', .40, .0), interior=('#0d0d0f', .85, 0), radiator=('#1b1c1e', .55, .7),
          lens=('#5a0508', .18, 0), foam=('#17181b', .92, 0), hole=('#020202', .95, 0), cream=('#cfc7b2', .60, 0), grey=('#4a4c50', .55, 0), bluemetal=('#1c4fd0', .26, .95), redmetal=('#c2202a', .28, .95), screw=('#9a9da1', .30, 1), kevlar=('#8d7a2c', .55, 0), lcdframe=('#08090a', .30, 0), copper=('#a5643a', .35, 1), tcam=('#0b0b0d', .30, 0), soot=('#161413', .85, .2), braid=('#6f7276', .45, .85))
NAMES = list(SW); PER = 16; CELL = SIZE // PER
def sw(name): i = NAMES.index(name); return np.array([(i % PER + .5) * CELL / SIZE, 1 - (i // PER + .5) * CELL / SIZE])
# textured regions in pixels (x, y from the top, w, h)
REG = dict(heat=(0, 192, 1024, 64), rad=(0, 256, 256, 256), disc=(256, 256, 512, 128), knurl=(256, 384, 256, 128), mesh=(512, 384, 256, 128), gear=(768, 256, 256, 256), dash=(0, 512, 512, 512), misc=(512, 512, 512, 512))
def region(name, uv):
    x, y, w, h = REG[name]; uv = np.clip(np.asarray(uv, float), 0, 1); return np.stack([(x + 2 + uv[:, 0] * (w - 4)) / SIZE, 1 - (y + 2 + (1 - uv[:, 1]) * (h - 4)) / SIZE], 1)
# small stickers and screw heads inside 'misc': name -> pixels
STK = dict(screw=(512, 512, 64, 64), estop=(640, 512, 128, 128), flash=(768, 512, 128, 128), nostep=(512, 640, 256, 64), jack=(768, 640, 256, 64))
def sticker_uv(name, uv): x, y, w, h = STK[name]; uv = np.asarray(uv, float); return np.stack([(x + 1 + uv[:, 0] * (w - 2)) / SIZE, 1 - (y + 1 + (1 - uv[:, 1]) * (h - 2)) / SIZE], 1)
