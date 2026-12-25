# Widths, barriers, elevation, crossfall and sections for the frozen centreline -> data/track.npz + assets/track.bin/json
import json, sys, numpy as np
sys.path.insert(0,'tools')
from scipy import ndimage as nd
C=.5; X0,Z0=-2000,-2500; Y0=190.0
d=np.load('data/centerline.npz'); p,t,nr,kap,fl,fr=[d[k] for k in ('p','t','nr','kap','fl','fr')]; n=len(p); LEN=float(d['LEN'])
dtm=np.load('raw/dtm.npy').astype(np.float32)/100
def H(q): return nd.map_coordinates(dtm,[(q[:,1]-Z0)/C-.5,(q[:,0]-X0)/C-.5],order=1,mode='nearest')
G=lambda a,s: nd.gaussian_filter1d(a,s,mode='wrap')
h=np.median([H(p+nr*o) for o in (-1.6,-.8,0,.8,1.6)],0)
# (from, to, kind): places where the ground model is not the road
FIX=[(2896,2994,'bridge'),(4114,4136,''),(7304,7364,'tunnel'),(7690,7745,''),(7873,7902,'bridge'),(8028,8050,''),(8196,8304,''),(9246,9284,'bridge'),(10779,10964,'tunnel'),(11982,12100,'bridge'),(12122,12174,''),(12506,12556,''),(12562,12686,'bridge'),(12797,12862,'bridge')]
hs=h.copy()
for a,b,k in FIX:
    m0,m1=[np.polyfit(np.arange(q0,q1),h[q0:q1],1)[0] for q0,q1 in ((a-14,a),(b+1,b+15))]; L=b-a; u=np.arange(L+1)/L; lim=2.2*abs(h[b]-h[a])/L+.02; m0,m1=np.clip([m0,m1],-lim,lim)
    if k=='bridge': m0=m1=(h[b]-h[a])/L
    hs[a:b+1]=(2*u**3-3*u**2+1)*h[a]+(u**3-2*u**2+u)*L*m0+(-2*u**3+3*u**2)*h[b]+(u**3-u**2)*L*m1
y=G(hs,6.0)-Y0
# Believable at 300 km/h: closest profile to the ground with bounded slope and bounded crest / dip curvature (ADMM on the closed lap)
import scipy.sparse as sp, scipy.sparse.linalg as sl_
I=sp.identity(n,format='csr'); P1=sp.csr_matrix((np.ones(n),(np.arange(n),(np.arange(n)+1)%n)),shape=(n,n)); D1=P1-I; D2=P1-2*I+P1.T
W=np.ones(n)
for a,b,k in FIX:
    if k: W[a-4:b+5]=8
CR,SG,UP,DN=1/215,1/170,.135,-.158; r1,r2=30.,3000.; y_in=y.copy(); K=sl_.splu((sp.diags(W)+r1*D1.T@D1+r2*D2.T@D2).tocsc()); z1=D1@y; z2=D2@y; u1=0*y; u2=0*y
for it in range(3000):
    y=K.solve(W*y_in+r1*D1.T@(z1-u1)+r2*D2.T@(z2-u2)); d1=D1@y; d2=D2@y; z1=np.clip(d1+u1,DN,UP); z2=np.clip(d2+u2,-CR,SG); u1+=d1-z1; u2+=d2-z2
y=G(y,3.0); print('profile moved from the ground by max',np.abs(y-y_in).max().round(2),'m at s',int(np.abs(y-y_in).argmax()),'| over .5 m:',int((np.abs(y-y_in)>.5).sum()),'m of track')
cf=(H(p+nr*2.8)-H(p-nr*2.8))/5.6
for a,b,k in FIX: cf[a-4:b+5]=0
cf=np.clip(G(np.clip(cf,-.12,.12),12),-.07,.07)
TW=[(0,62,5.5),(63,276,5.0),(277,374,3.5),(375,432,3.8),(433,904,5.6),(905,972,6.0),(973,1225,5.2),(1226,1268,3.3),(1269,2895,4.9),(2896,2994,4.6),(2995,3956,4.9),(3957,4612,4.7),(4613,5862,5.1),(5863,7102,4.9),(7103,7636,5.1),(7637,7872,4.3),(7873,7902,3.9),(7903,8232,4.2),(8233,8300,3.8),(8301,9197,4.6),(9198,9398,5.8),(9399,10182,5.0),(10183,10496,5.0),(10497,11783,5.4),(11784,11979,5.2),(11980,12104,3.3),(12105,12282,4.4),(12283,12343,4.2),(12344,12560,5.0),(12561,12690,3.3),(12691,12993,5.0),(12994,13128,4.6),(13129,13257,4.5),(13258,13372,5.0),(13373,13487,3.6),(13488,13517,5.2)]
tw=np.zeros(n)
for a,b,w in TW: tw[a:b+1]=w
tw=G(tw,5)
MINW=3.25; GAP=.3  # narrowest half width of the racing surface, barrier thickness
lim_l=np.maximum(nd.minimum_filter1d(fl,9,mode='wrap')-GAP,MINW); lim_r=np.maximum(nd.minimum_filter1d(fr,9,mode='wrap')-GAP,MINW)
wl=np.minimum(tw,lim_l); wr=np.minimum(tw,lim_r)
wl2=np.minimum(np.minimum(wl+np.maximum(tw-wr,0),tw+1.4),lim_l); wr2=np.minimum(np.minimum(wr+np.maximum(tw-wl,0),tw+1.4),lim_r)
fit=lambda w,l: np.minimum(G(nd.minimum_filter1d(w,11,mode='wrap'),5),l)
wl,wr=fit(wl2,lim_l),fit(wr2,lim_r)
# run-off: a metre by default, more on the outside of slow corners where there is room
k=G(kap,6); slow=np.clip((np.abs(k)-1/70)/(1/22-1/70),0,1); ext=nd.maximum_filter1d(slow,45,mode='wrap'); out_r=G(nd.maximum_filter1d(np.where(k<0,slow,0),45,mode='wrap'),8); out_l=G(nd.maximum_filter1d(np.where(k>0,slow,0),45,mode='wrap'),8)
wide=np.ones(n)
for a,b,_ in TW[:4]: wide[a:b+1]=.25
for a,b in ((1226,1268),(7873,7902),(10779,10964),(11976,12106),(12556,12692),(13373,13487),(7304,7364),(2896,2994),(9246,9284),(12797,12862)): wide[a:b+1]=.0
wide=G(nd.minimum_filter1d(wide,9,mode='wrap'),4)
def bar(w,free,out):
    room=np.maximum(np.minimum(nd.minimum_filter1d(free,9,mode='wrap'),14)-GAP-w,0); want=(1.0+4.5*out)*wide+.12; b=np.minimum(want,room); return np.maximum(G(nd.minimum_filter1d(b,9,mode='wrap'),4),.1)
bl,br=wl+bar(wl,fl,out_l),wr+bar(wr,fr,out_r)
sec=json.load(open('raw/sections.json')); surf=np.zeros(n,np.uint8)
for a,b,nm in sec:
    if nm in('Via Rodolfo Belenzani','Via Roma','Via Andrea Pozzo','Via Camillo Benso Cavour','Piazza Santa Maria Maggiore'): surf[a:b+1]=1
    if nm=='Piazza del Duomo': surf[a:b+1]=1
surf[62:64]=1; surf[1240:1262]=1
sl=np.gradient(y); vc=np.gradient(sl)
print('height',y.min()+Y0,y.max()+Y0,'max slope up/down',sl.max().round(3),sl.min().round(3),'vertical curvature radius min crest/sag',(-1/vc.min()).round(),(1/vc.max()).round())
print('half width min',wl.min().round(2),wr.min().round(2),'total width min/median/max',(wl+wr).min().round(2),np.median(wl+wr).round(2),(wl+wr).max().round(2))
np.savez('data/track.npz',p=p,t=t,nr=nr,kap=kap,y=y,cf=cf,wl=wl,wr=wr,bl=bl,br=br,surf=surf,LEN=LEN,fl=fl,fr=fr)
A=np.c_[p[:,0],y,p[:,1],np.unwrap(np.arctan2(t[:,0],-t[:,1])),kap,cf,wl,wr,bl,br].astype('<f4')
import os; os.makedirs('assets',exist_ok=True); A.tofile('assets/track.bin')
json.dump(dict(n=n,length=round(LEN,3),fields=['x','y','z','yaw','curv','cross','wl','wr','bl','br'],y0=Y0,origin_utm32=[664500,5102500],sections=[[a,b,c] for a,b,c in sec],structures=[[a,b,k] for a,b,k in FIX if k],sett=[[int(g[0]),int(g[-1])] for g in np.split(np.where(surf==1)[0],np.where(np.diff(np.where(surf==1)[0])>1)[0]+1)]),open('assets/track.json','w'),ensure_ascii=False)
