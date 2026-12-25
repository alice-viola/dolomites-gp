# LiDAR inspector. python3 tools/dsm_view.py <x> <z> <size m> <out.png> [ids=1,2] [ortho=1] : height above local ground (colour bands, 0.5 m cells) with footprints, 10 m grid labels and the race line
import sys,json; sys.path.insert(0,'tools'); import numpy as np
from PIL import Image,ImageDraw,ImageFont
x,z,size=map(float,sys.argv[1:4]); out=sys.argv[4]; opt=dict(a.split('=') for a in sys.argv[5:])
i0,j0,n=int((z-size/2+2500)*2),int((x-size/2+2000)*2),int(size*2); f=lambda k:np.load(f'raw/{k}.npy',mmap_mode='r')[i0:i0+n,j0:j0+n].astype(float)/100
s,g=f('dsmf'),f('dtm'); base=np.median(g[g>0]); h=s-base; k=max(1,int(1100/n)); W=n*k
if opt.get('ortho'):
    from ortho import url,fetch; fn=f'raw/view/{x:.0f}_{z:.0f}_{size:.0f}_1100.jpg'; fetch([(url(x-size/2,z-size/2,size,1100),fn)]); im=Image.open(fn).convert('RGB').resize((W,W))
else:
    gy,gx=np.gradient(s,.5); sh=np.clip(.75+.35*(gx*.7+gy*.7),.25,1.25); t=np.clip(h/45,0,1); c=np.stack([np.interp(t,[0,.1,.25,.45,.7,1],v) for v in ([60,90,190,235,250,255],[70,140,190,150,90,240],[80,120,90,50,60,240])],-1)*sh[...,None]; im=Image.fromarray(np.clip(c,0,255).astype(np.uint8)).resize((W,W),Image.NEAREST)
dr=ImageDraw.Draw(im); ft=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',12); q=lambda p:((p[0]-x+size/2)*2*k,(p[1]-z+size/2)*2*k)
L=json.load(open('data/landmarks.json')); T=np.load('data/track.npz')
for e in L:
    for r in e['outer']+e['holes']: dr.line([q(p) for p in r+[r[0]]],fill=(255,255,255),width=2)
P=T['p']; m=np.abs(P-[x,z]).max(1)<size/2; [dr.point(q(p),fill=(255,0,0)) or dr.ellipse([q(p)[0]-1,q(p)[1]-1,q(p)[0]+1,q(p)[1]+1],fill=(255,0,0)) for p in P[m]]
st=10 if size<=160 else 25
for v in np.arange(np.ceil((x-size/2)/st)*st,x+size/2,st): u=q((v,z))[0]; dr.line([u,0,u,W],fill=(0,0,0,60)); dr.text((u+2,2),f'{v:.0f}',font=ft,fill=(255,255,255),stroke_width=1,stroke_fill=(0,0,0))
for v in np.arange(np.ceil((z-size/2)/st)*st,z+size/2,st): u=q((x,v))[1]; dr.line([0,u,W,u],fill=(0,0,0,60)); dr.text((2,u+2),f'{v:.0f}',font=ft,fill=(255,255,255),stroke_width=1,stroke_fill=(0,0,0))
if not opt.get('ortho'):
    e=max(6,int(round(size/28))); 
    for a in range(e//2,n,e):
        for b in range(e//2,n,e):
            if h[a,b]>2: dr.text((b*k-8,a*k-6),f'{h[a,b]:.0f}',font=ft,fill=(255,255,255),stroke_width=1,stroke_fill=(0,0,0))
im.save(out); print('ground altitude',round(base,2),'-> y =',round(base-190,2),'; numbers are metres above that ground; red = race line; saved',out)
