# Smooth, drivable centreline through the real streets: elastic band pushed off building walls, then widths, elevation and crossfall.
import json, sys, math, numpy as np
sys.path.insert(0,'tools')
from scipy import ndimage as nd, sparse as sp
from scipy.sparse.linalg import splu
import bld
C=.5; X0,Z0,N=-2000,-2500,9000
def resample(P,ds):
    Q=np.r_[P,P[:1]]; s=np.r_[0,np.cumsum(np.hypot(*np.diff(Q,axis=0).T))]; n=int(round(s[-1]/ds)); q=np.arange(n)*s[-1]/n
    return np.c_[np.interp(q,s,Q[:,0]),np.interp(q,s,Q[:,1])],s[-1]
def samp(A,p,order=1): return nd.map_coordinates(A,[(p[:,1]-Z0)/C-.5,(p[:,0]-X0)/C-.5],order=order,mode='nearest')
B=bld.load()
OPEN={72225094,1382400012}  # Torre Aquila gate, underground shelter
solid=[b for b in B if b['id'] not in OPEN and b['t'].get('building')!='roof' and not str(b['t'].get('layer','0')).startswith('-')]
R=bld.raster(solid)
DF=nd.distance_transform_edt(R==0).astype(np.float32)*C - nd.distance_transform_edt(R==1).astype(np.float32)*C
GZ,GX=[nd.sobel(DF,axis=a)/8/C for a in (0,1)]
L=json.load(open('raw/lap.json')); base,_=resample(np.c_[L['x'],L['z']],2.0); p=base.copy(); n=len(p)
def smoothmat(a,b,t):
    e=np.ones(n); D1=sp.diags([-e,e],[0,1],shape=(n,n)).tolil(); D1[n-1,0]=1; D1=D1.tocsr(); D2=D1@D1; D3=D2@D1
    return splu((t*sp.identity(n)+a*(D2.T@D2)+b*(D3.T@D3)).tocsc())
A,Bw,T=60.,900.,1.
pull=np.full(n,.035)
lu=smoothmat(A,Bw,T+.035)
need=4.1
for it in range(1500):
    d=samp(DF,p); need_=np.minimum(need,2+99) ; g=np.c_[samp(GX,p),samp(GZ,p)]; m=np.clip(need-d,0,4)[:,None]; push=np.clip(m*.6,0,1.2)*g
    push=np.c_[nd.gaussian_filter1d(push[:,0],1.5,mode='wrap'),nd.gaussian_filter1d(push[:,1],1.5,mode='wrap')]
    # stay near the real street, but let corners round off freely
    dev=base-p; k=np.hypot(*dev.T)[:,None]; p=lu.solve(p*T+push*1.6+.035*base)
    if it%50==49: p,_=resample(p,2.0) if False else (p,0)
p,LEN=resample(p,1.0) if False else (lambda q:(q[0],q[1]))(resample(p,1.0)); n=len(p); ds=LEN/n
t=(np.roll(p,-1,0)-np.roll(p,1,0)); t/=np.hypot(*t.T)[:,None]; psi=np.unwrap(np.arctan2(t[:,0],-t[:,1])); 
kap=np.gradient(psi)/ds; kap[0]=kap[-1]=(kap[1]+kap[-2])/2; kap=nd.gaussian_filter1d(kap,2,mode='wrap')
nr=np.c_[-t[:,1],t[:,0]]  # right-hand normal (x east, z south): heading north -> +x
clear=samp(DF,p); print('length',LEN,'points',n,'min radius',1/np.abs(kap).max())
tight=[(i,round(1/kap[i],1)) for i in range(n) if abs(kap[i])==np.abs(kap[max(0,i-15):i+16]).max() and abs(kap[i])>1/14]; print('tight corners (s, radius, + right):',tight)
low=np.where(clear<3.4)[0]; grp=np.split(low,np.where(np.diff(low)>3)[0]+1) if len(low) else []
print('clearance under 3.4 m:',[(int(g[0]),int(g[-1]),round(float(clear[g].min()),1)) for g in grp])
def ray(sign,maxd=14):
    out=np.full(n,maxd,float); st=np.arange(0,maxd,.25); 
    V=np.stack([samp(R.astype(np.uint8),p+nr*sign*a,0) for a in st]); hit=V>0; out[hit.any(0)]=st[hit.argmax(0)[hit.any(0)]]; return out
fl,fr=ray(-1),ray(1)
np.savez('raw/track0.npz',p=p,t=t,nr=nr,psi=psi,kap=kap,fl=fl,fr=fr,ds=ds,LEN=LEN,clear=clear)
json.dump({'x':p[:,0].round(2).tolist(),'z':p[:,1].round(2).tolist()},open('raw/lap_s.json','w'))
