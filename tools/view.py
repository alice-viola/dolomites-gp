# Debug: crop of the orthophoto with the lap drawn on top.  view.py x z size out [px]
import sys, json; sys.path.insert(0,'tools')
from ortho import *; from PIL import Image, ImageDraw, ImageFont
x,z,size=map(float,sys.argv[1:4]); out=sys.argv[4]; px=int(sys.argv[5]) if len(sys.argv)>5 else 1000; line=len(sys.argv)<=6
f=f'raw/view/{x:.0f}_{z:.0f}_{size:.0f}_{px}.jpg'; fetch([(url(x-size/2,z-size/2,size,px),f)])
im=Image.open(f).convert('RGB'); dr=ImageDraw.Draw(im); k=px/size
if line:
    L=json.load(open('raw/lap.json')); X,Z=L['x'],L['z']; P=[((a-x+size/2)*k,(b-z+size/2)*k) for a,b in zip(X,Z)]
    dr.line(P+[P[0]],fill=(255,40,40),width=2)
im.save(out,quality=88)
