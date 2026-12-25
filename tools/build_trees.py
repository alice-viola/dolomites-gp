# Tree positions, heights and crown sizes: OpenStreetMap trees + LiDAR canopy maxima -> assets/trees.bin  records of 16 B: f32 x,y,z ; u8 height*6, crown radius*20, type (0 broad,1 tall broad,2 columnar,3 conifer,4 shrub), seed ; sorted by 128 m cell, index in assets/trees.json
import json, sys, numpy as np; sys.path.insert(0,'tools'); from scipy import ndimage as nd; from scipy.spatial import cKDTree; import utm, bld
C=.5; X0,Z0=-2000.,-2500.; dtm=np.load('raw/dtm.npy').astype(np.float32)/100; dsm=np.load('raw/dsmf.npy').astype(np.float32)/100; bad=(dtm<=0)|(dsm<=0); chm=np.where(bad,0,dsm-dtm); chm=np.clip(chm,0,42)
B=np.load('data/solidraster.npy'); inb=nd.binary_dilation(B>0 if B.shape==chm.shape else np.kron(B>0,np.ones((1,1))),iterations=3) if B.shape==chm.shape else None; print('raster',B.shape,chm.shape)
if inb is None: inb=nd.binary_dilation(bld.raster(bld.load(),X0,Z0,9000,.5)>0,iterations=3)
chm[inb]=0; op=nd.minimum_filter(chm,3); chm=np.where(op>1.2,chm,0) # wires, poles, thin edges
S=nd.gaussian_filter(chm,1.6); T=np.load('data/track.npz'); tr=cKDTree(T['p']); G=np.load('data/ground_s.npy'); water=np.load('data/water.npy')
def peaks(sm,win,hmin): m=nd.maximum_filter(sm,win); j,i=np.where((sm>=m)&(sm>hmin)); return j,i
j1,i1=peaks(S,9,2.8); x=X0+(i1+.5)*C; z=Z0+(j1+.5)*C; D,K=tr.query(np.c_[x,z]); near=D<260
S2=nd.gaussian_filter(chm,3.0); j2,i2=peaks(S2,17,3.0); x2=X0+(i2+.5)*C; z2=Z0+(j2+.5)*C; D2,K2=tr.query(np.c_[x2,z2]); far=D2>=260
J=np.r_[j1[near],j2[far]]; I=np.r_[i1[near],i2[far]]; dist=np.r_[D[near],D2[far]]; h=np.maximum(nd.maximum_filter(chm,5)[J,I],3); ring=np.mean([nd.shift(np.zeros(1),0)[0]*0+chm[np.clip(J+a,0,8999),np.clip(I+b,0,8999)] for a,b in((4,0),(-4,0),(0,4),(0,-4),(3,3),(-3,3),(3,-3),(-3,-3))],0)
slope=(h-ring)/2.0; conif=(slope>2.0)&(h>8); XY=np.c_[X0+(I+.5)*C,Z0+(J+.5)*C]
# crown radius from the distance to neighbouring peaks
t=cKDTree(XY); d3,_=t.query(XY,k=4); r=np.clip(d3[:,1:].mean(1)*.62,1.1,5.5); r=np.minimum(r,h*.42); typ=np.where(conif,3,np.where(h/np.maximum(r,1)>4.2,1,0)); typ[h<3.6]=4
# OpenStreetMap trees that LiDAR did not see (planted later)
els=[e for e in json.load(open('raw/osm3.json'))['elements'] if e['type']=='node' and e.get('tags',{}).get('natural')=='tree']; E,N=utm.ll2utm(np.array([e['lat'] for e in els]),np.array([e['lon'] for e in els])); ox,oz=E-664500,-(N-5102500); q=np.c_[ox,oz]; dd,kk=t.query(q); tg=[e['tags'] for e in els]
ot=np.array([3 if g.get('leaf_type')=='needleleaved' else 2 if any(s in (g.get('genus','')+g.get('species','')+g.get('taxon','')) for s in('Cupressus','Populus nigra')) else 0 for g in tg]); m=dd<2.6; typ[kk[m]]=np.where(ot[m]>0,ot[m],typ[kk[m]]); miss=~m&(np.abs(ox)<2040)&(oz>-2540)&(oz<2030); rng=np.random.default_rng(5); hh=rng.uniform(5.5,9.5,miss.sum())
XY=np.r_[XY,q[miss]]; h=np.r_[h,hh]; r=np.r_[r,hh*.32]; typ=np.r_[typ,ot[miss]]; D,K=tr.query(XY); d=((XY-T['p'][K])*T['nr'][K]).sum(1); b=np.where(d<0,T['bl'][K],T['br'][K]); e=np.where(D<30,np.abs(d)-b,99)
st=np.zeros(len(T['p']),bool); 
for a,b_,k in json.load(open('assets/track.json'))['structures']: st[a-2:b_+3]=True
gi=np.clip(np.round(XY-[-2048,-2560]).astype(int),0,4607); wet=water[gi[:,1],gi[:,0]]>0; keep=~((e<.75))&~wet&~(st[K]&(D<9)); keep&=~((h>30)&(D<40))
# LiDAR peaks on towers, domes and the fountain are not trees: clear the landmark rings plus 3 m, keep only surveyed trees in Piazza Duomo
from PIL import Image, ImageDraw
_L=json.load(open('data/landmarks.json')); _L=_L if isinstance(_L,list) else _L.get('landmarks',list(_L.values())); _im=Image.new('L',(4608,4608)); _d=ImageDraw.Draw(_im)
for l in _L:
    for ring in l['outer']: _d.polygon([(a+2048,b+2560) for a,b in ring],fill=1)
_lm=nd.binary_dilation(np.asarray(_im)>0,iterations=3); keep&=~_lm[gi[:,1],gi[:,0]]; _osm=t.query(q)[1][m]; _sq=(XY[:,0]>-472)&(XY[:,0]<-394)&(XY[:,1]>-1264)&(XY[:,1]<-1186); _real=np.zeros(len(XY),bool); _real[_osm]=True; print('removed on landmarks',int(_lm[gi[:,1],gi[:,0]].sum()),'in the square',int((_sq&~_real).sum())); keep&=~(_sq&~_real)
# nothing in the main squares except real street trees; the crown must clear the racing surface
XY,h,r,typ,e=XY[keep],h[keep],r[keep],typ[keep],e[keep]; close=e<r; h=np.where(close&(h<6),np.maximum(h,6.5),h); r=np.where(e<3,np.minimum(r,e+2.6),r); typ=np.where((typ==4)&(e<2.5),0,typ)
cls=np.load('data/class.npy'); ci=np.clip(np.floor(XY-[-2048,-2560]).astype(int),0,4607); wood=cls[ci[:,1],ci[:,0]]==8; Dt=tr.query(XY)[0]; rs=np.random.default_rng(9).random(len(typ)); demote=(typ==3)&((Dt<45)|(~wood&(rs<.8))|(wood&(rs<.35))); typ=np.where(demote,np.where(rs<.25,1,0),typ); r=np.where(typ==3,np.minimum(r,np.minimum(h*.24,np.maximum(e+.2,.8))),r); r=np.where(demote,np.maximum(r,h*.24),r)
y=nd.map_coordinates(G,[XY[:,1]+2560,XY[:,0]+2048],order=1,mode='nearest'); cell=(np.floor((XY[:,1]+2560)/128)*36+np.floor((XY[:,0]+2048)/128)).astype(int); o=np.argsort(cell,kind='stable'); n=len(o)
rec=np.zeros(n,dtype=[('p','<f4',3),('b','u1',4)]); rec['p']=np.c_[XY[:,0],y-.05,XY[:,1]][o]; rec['b']=np.c_[np.clip(h*6,0,255),np.clip(r*20,0,255),typ,rng.integers(0,256,n)].astype(np.uint8)[o]; rec.tofile('assets/trees.bin'); cs=cell[o]; u,s,c=np.unique(cs,return_index=True,return_counts=True); json.dump(dict(cell=128,n=n,cells=[[int(a%36),int(a//36),int(b),int(c_)] for a,b,c_ in zip(u,s,c)]),open('assets/trees.json','w'),separators=(',',':'))
print('trees',n,'by type',np.bincount(typ.astype(int)),'near track (<60 m)',int((tr.query(XY)[0]<60).sum()),'median height',np.median(h).round(1),'median radius',np.median(r).round(1),'from OSM only',int(miss.sum()),'removed',int((~keep).sum()))
