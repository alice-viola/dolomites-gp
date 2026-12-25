# Debug: orthophoto crop with OSM street names.  names.py x z size out
import sys, json; sys.path.insert(0,'tools')
from ortho import *; from PIL import Image, ImageDraw, ImageFont; import geo, numpy as np
x,z,size=map(float,sys.argv[1:4]); out=sys.argv[4]; px=1240
f=f'raw/view/{x:.0f}_{z:.0f}_{size:.0f}_{px}.jpg'; fetch([(url(x-size/2,z-size/2,size,px),f)])
im=Image.open(f).convert('RGB'); dr=ImageDraw.Draw(im); k=px/size; ft=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',15)
col={'secondary':(255,60,60),'tertiary':(255,170,0),'residential':(255,255,0),'pedestrian':(0,255,255),'service':(170,170,255),'living_street':(255,120,255),'unclassified':(0,255,0)}
done=set()
for w in json.load(open('raw/roads.json'))['elements']:
    if w['type']!='way': continue
    t=w['tags']; h=t.get('highway')
    if h not in col: continue
    X,Z=geo.ll2xz([p['lat'] for p in w['geometry']],[p['lon'] for p in w['geometry']]); P=[((a-x+size/2)*k,(b-z+size/2)*k) for a,b in zip(X,Z)]
    if not any(0<p[0]<px and 0<p[1]<px for p in P): continue
    dr.line(P,fill=col[h],width=2); m=P[len(P)//2]; nm=t.get('name')
    if nm and (nm,round(m[0]/160),round(m[1]/90)) not in done and 0<m[0]<px and 0<m[1]<px: done.add((nm,round(m[0]/160),round(m[1]/90))); dr.text((m[0]+4,m[1]-8),nm.replace('Via ',''),font=ft,fill=(255,255,255),stroke_width=2,stroke_fill=(0,0,0))
im.save(out,quality=86)
