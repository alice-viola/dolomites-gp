# OSM building outlines in local metres, with holes, plus a raster of them.
import json, numpy as np, sys
sys.path.insert(0,'tools')
import geo
from PIL import Image, ImageDraw
def rings(members, role):
    segs=[[(round(g['lat'],7),round(g['lon'],7)) for g in m['geometry']] for m in members if m.get('role','outer')==role and m.get('geometry')]; out=[]
    while segs:
        r=segs.pop(); grown=True
        while r[0]!=r[-1] and grown:
            grown=False
            for k,s in enumerate(segs):
                if s[0]==r[-1]: r+=s[1:]
                elif s[-1]==r[-1]: r+=s[::-1][1:]
                elif s[-1]==r[0]: r=s[:-1]+r
                elif s[0]==r[0]: r=s[::-1][:-1]+r
                else: continue
                segs.pop(k); grown=True; break
        if len(r)>3: out.append(r)
    return out
def xz(r): X,Z=geo.ll2xz([a[0] for a in r],[a[1] for a in r]); return np.c_[X,Z][:-1] if r[0]==r[-1] else np.c_[X,Z]
def load():
    B=[]
    for e in json.load(open('raw/osm2.json'))['elements']:
        t=e['tags']
        if e['type']=='way':
            if 'geometry' in e and len(e['geometry'])>3: B.append(dict(id=e['id'],t=t,o=[xz([(p['lat'],p['lon']) for p in e['geometry']])],h=[]))
        else: B.append(dict(id=-e['id'],t=t,o=[xz(r) for r in rings(e['members'],'outer')],h=[xz(r) for r in rings(e['members'],'inner')]))
    return [b for b in B if b['o']]
def raster(B,x0=-2000,z0=-2500,n=9000,c=.5,val=1):
    im=Image.new('L',(n,n)); dr=ImageDraw.Draw(im)
    for b in B:
        for r in b['o']: dr.polygon([((x-x0)/c,(z-z0)/c) for x,z in r],fill=val)
        for r in b['h']: dr.polygon([((x-x0)/c,(z-z0)/c) for x,z in r],fill=0)
    return np.asarray(im)
def inside(p,r):
    x,z=p; a=r; b=np.roll(r,-1,0); c=(a[:,1]>z)!=(b[:,1]>z); return (np.where(c,(b[:,0]-a[:,0])*(z-a[:,1])/np.where(b[:,1]==a[:,1],1e-9,b[:,1]-a[:,1])+a[:,0],-1e9)>x).sum()%2==1
if __name__=='__main__':
    B=load(); L=json.load(open('raw/lap.json')); P=np.c_[L['x'],L['z']]; P=np.r_[P,P[:1]]; s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; q=np.arange(0,s[-1],1.); X=np.interp(q,s,P[:,0]); Z=np.interp(q,s,P[:,1])
    for b in B:
        lo=np.min([r.min(0) for r in b['o']],0); hi=np.max([r.max(0) for r in b['o']],0); k=np.where((X>lo[0])&(X<hi[0])&(Z>lo[1])&(Z<hi[1]))[0]
        k=[i for i in k if any(inside((X[i],Z[i]),r) for r in b['o']) and not any(inside((X[i],Z[i]),r) for r in b['h'])]
        if k: print(b['id'],{a:c for a,c in b['t'].items() if a in('building','name','layer','building:part','man_made','bridge','building:levels','amenity')},'s',k[0],'-',k[-1],len(k))
