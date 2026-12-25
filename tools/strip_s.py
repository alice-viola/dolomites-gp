# Debug: orthophoto window with the lap, distance marks and optional building outlines. strip.py x z size out px
import sys, json, math; sys.path.insert(0,'tools')
from ortho import *; from PIL import Image, ImageDraw, ImageFont; import numpy as np
x,z,size=map(float,sys.argv[1:4]); out=sys.argv[4]; px=int(sys.argv[5])
f=f'raw/view/{x:.0f}_{z:.0f}_{size:.0f}_{px}.jpg'; fetch([(url(x-size/2,z-size/2,size,px),f)])
im=Image.open(f).convert('RGB'); dr=ImageDraw.Draw(im); k=px/size; ft=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',15); L=json.load(open('raw/lap_s.json')); P=np.c_[L['x'],L['z']]; q=(P-[x-size/2,z-size/2])*k
dr.line([tuple(a) for a in q]+[tuple(q[0])],fill=(255,30,30),width=2)
s=np.r_[0,np.cumsum(np.hypot(*(np.roll(P,-1,0)-P).T))]; PP=np.r_[P,P[:1]]
for m in range(0,int(s[-1]),50):
    a=np.interp(m,s,PP[:,0]);b=np.interp(m,s,PP[:,1]);u,v=(a-x+size/2)*k,(b-z+size/2)*k
    if 0<u<px and 0<v<px:
        dr.ellipse([u-3,v-3,u+3,v+3],fill=(255,255,0))
        if m%100==0: dr.text((u+6,v-8),str(m),font=ft,fill=(255,255,255),stroke_width=2,stroke_fill=(0,0,0))
im.save(out,quality=86)
