# What the engine sound bounces off: distance to the facades left/right, their height, water nearby -> assets/acoustic.bin, f32 x4 every 4 m
import json, numpy as np
T=np.load('data/track.npz'); p,nr,y,bl,br=[T[k] for k in('p','nr','y','bl','br')]; n=len(p); dsm=np.load('raw/dsmf.npy').astype(np.float32)/100-190; B=np.load('data/solidraster.npy')>0
S=lambda a,x,z: a[np.clip(((z+2500)*2).astype(int),0,8999),np.clip(((x+2000)*2).astype(int),0,8999)]
i=np.arange(0,n,4); r=np.arange(1.5,60,.5)[None,:]; D=[];H=[]
for sd in(-1,1):
    X=p[i,0][:,None]+sd*nr[i,0][:,None]*r; Z=p[i,1][:,None]+sd*nr[i,1][:,None]*r; hit=S(B,X,Z); any_=hit.any(1); k=hit.argmax(1); d=np.where(any_,r[0][k],60.); kk=np.clip(k+4,0,r.shape[1]-1); h=np.where(any_,S(dsm,X[np.arange(len(i)),kk],Z[np.arange(len(i)),kk])-y[i],0.); D.append(d); H.append(np.clip(h,0,60))
raw=open('assets/water.bin','rb').read(); nv=int(np.frombuffer(raw,'<u4',2)[0]); W=np.frombuffer(raw,'<f4',nv*3,8).reshape(-1,3)
from scipy.spatial import cKDTree
dist=cKDTree(W[:,[0,2]]).query(p[i])[0]; riv=np.clip(1-dist/70,0,1)
near=np.minimum(D[0],D[1]); h=np.where(D[0]<D[1],H[0],H[1]); sm=lambda a: np.convolve(np.r_[a[-2:],a,a[:2]],np.ones(5)/5,'valid')
out=np.c_[sm(D[0]),sm(D[1]),sm(h),sm(riv)].astype('<f4'); out.tofile('assets/acoustic.bin'); print('samples',len(i),'canyon share',float((near<8).mean().round(2)),'river share',float((riv>.2).mean().round(2)),'median facade height',float(np.median(h[near<12]).round(1)))
for s in(150,700,1800,2940,7000,11800,12040,13300): j=s//4; print(s,out[j].round(2).tolist())
