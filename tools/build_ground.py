# 1 m ground model of the whole play area, conformed to the road -> data/ground.npy (y in metres, 4609 x 4609, node (i,j) = x -2048+i, z -2560+j) and data/trackfield.npz (nearest track sample per node)
import sys; sys.path.insert(0,'tools'); import numpy as np; from scipy import ndimage as nd; from scipy.spatial import cKDTree; import far,json
N=4609; X0,Z0=-2048,-2560; Y0=190.
raw=np.load('raw/dtm.npy').astype(np.float32)/100; raw[raw<=0]=np.nan
# node = mean of the four 0.5 m cells around it
P=np.pad(raw,1,constant_values=np.nan); q=np.nanmean if False else None
c=np.stack([P[:-1,:-1],P[:-1,1:],P[1:,:-1],P[1:,1:]]); ok=np.isfinite(c); s=np.where(ok,c,0).sum(0)/np.maximum(ok.sum(0),1); s[ok.sum(0)==0]=np.nan; s=s[::2,::2]  # nodes every metre, x=-2000..2500
H=np.full((N,N),np.nan,np.float32); H[60:60+s.shape[0],48:48+s.shape[1]]=s[:N-60,:N-48]
gx,gz=np.meshgrid(np.arange(N)+X0,np.arange(N)+Z0); t=np.arange(0,N,4); m=far.mosaic('dem',14); F=nd.zoom(far.sample(m,*np.meshgrid(t+X0,t+Z0)).astype(np.float32),(N-1)/(len(t)-1),order=1,grid_mode=False)[:N,:N]
valid=np.isfinite(H); d=(H-F)[valid]; print('LiDAR minus far model: median',np.median(d).round(2),'p5/p95',np.percentile(d,[5,95]).round(2)); F+=np.median(d)
dist=nd.distance_transform_edt(~valid,return_indices=True); near=H[tuple(dist[1])]-F[tuple(dist[1])]; near=nd.gaussian_filter(np.nan_to_num(near),6); w=np.exp(-dist[0]/40); H=np.where(valid,H,F+near*w)
H=np.where(np.hypot(gx+431.7,gz+1238.2)<8,np.minimum(H,Y0+4.2),H)  # Neptune fountain: the survey contains its real steps, the model brings its own
T=np.load('data/track.npz'); p,nr,t_,y,cf,bl,br=[T[k] for k in('p','nr','t','y','cf','bl','br')]; n=len(p); meta=json.load(open('assets/track.json')); st=np.zeros(n,np.uint8)
for a,b,k in meta['structures']: st[a:b+1]=1 if k=='bridge' else 2
tree=cKDTree(p); mask=np.zeros((N,N),bool); ii=np.round(p-[X0,Z0]).astype(int); mask[ii[:,1],ii[:,0]]=True; reach=24; near=nd.distance_transform_edt(~mask)<reach; J,I=np.where(near); Q=np.c_[I+X0,J+Z0].astype(float)
# among the 40 nearest samples prefer the one whose corridor edge is closest, so crossing roads at different levels do not fight
D,K=tree.query(Q,k=1); dv=((Q-p[K])*nr[K]).sum(1); al=((Q-p[K])*t_[K]).sum(1); b=np.where(dv<0,bl[K],br[K]); e=np.abs(dv)-b
yr=y[K]+cf[K]*np.clip(dv,-b-1,b+1)+np.gradient(y)[K]*al
h=H[J,I]-Y0; g=yr-h; skip=st[K]>0
# buildings: the LiDAR ground under them is invented, ignore it when looking for retaining walls
import bld; Bl=bld.load(); inb=nd.binary_dilation(bld.raster(Bl,X0-.5,Z0-.5,N,1.)>0)[J,I]
# retaining walls: ground just outside the barrier compared with the road edge, per side
def rwall(side):
    m=(np.sign(dv)==side)&(e>.8)&(e<2.6)&~inb; top=np.full(n,-9.); np.maximum.at(top,K[m],-(g[m])); v=np.where(top>-8,top,0); v=nd.maximum_filter1d(v,5,mode='wrap'); v=nd.gaussian_filter1d(nd.median_filter(v,11,mode='wrap'),3,mode='wrap'); v[st>0]=0; on=v>.55
    on=nd.binary_opening(np.r_[on,on],np.ones(5))[:n]|nd.binary_opening(np.r_[on,on],np.ones(5))[n:]; on=nd.binary_closing(np.r_[on,on,on],np.ones(9))[n:2*n]; return np.where(on,np.maximum(v,.3)+.18,0).astype(np.float32)
RW={-1:rwall(-1),1:rwall(1)}; rw=np.where(dv<0,RW[-1][K],RW[1][K])
W=np.clip(2.5+1.6*np.abs(g),3,13); W=np.where(rw>0,1.0,W); u=np.clip((e-.9)/W,0,1); k=1-u*u*(3-2*u); under=e<.45
z=h+g*k; z=np.where(under,yr-.30,z); z=np.where(skip,h,z)
z=np.where((st[K]==1)&(e<2.5),np.minimum(h,yr-.9),z)
G=(H-Y0).astype(np.float32); G[J,I]=z
# tunnel mouths: cells between the open ramp and the cover are cut out of the mesh
hole=np.zeros((N,N),bool)
for a,b_,kk in meta['structures']:
    if kk!='tunnel': continue
    for c in (a,b_): q=(np.abs(((K-c+n//2)%n)-n//2)<=2)&(e<.6); hole[J[q],I[q]]=True
np.save('data/ground.npy',G); np.savez('data/retain.npz',l=RW[-1],r=RW[1]); np.save('data/hole.npy',hole)
E1=np.full((N,N),99.,np.float32); E1[J,I]=np.where(skip,3.,e); np.save('data/edge.npy',E1)
np.savez('data/trackfield.npz',J=J.astype(np.int16),I=I.astype(np.int16),s=K.astype(np.int32),d=dv.astype(np.float32),e=e.astype(np.float32))
print('ground',G.min().round(1),G.max().round(1),'conformed nodes',len(J),'retaining walls: left',int((RW[-1]>0).sum()),'m, right',int((RW[1]>0).sum()),'m, max height',max(RW[1].max(),RW[-1].max()).round(1),'hole nodes',hole.sum())
