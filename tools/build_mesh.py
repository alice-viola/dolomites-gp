# Right-triangulated irregular terrain: 18 x 18 tiles of 256 m, crack-free, error tolerance grows with the distance from the race line -> assets/terrain.bin + index in assets/terrain.json
import json, numpy as np, numba as nb
from scipy import ndimage as nd
N=4609; G=np.load('data/ground.npy').astype(np.float64); E=np.load('data/edge.npy'); hole=np.load('data/hole.npy'); T=np.load('data/track.npz')
m=np.ones((N,N),bool); ii=np.round(T['p']-[-2048,-2560]).astype(int); m[ii[:,1],ii[:,0]]=False; D=nd.distance_transform_edt(m)
tol=np.interp(D,[0,12,30,60,200,600,1500],[.04,.07,.18,.45,1.1,2.2,4.0]); tol[E<-.9]=.5
S=nd.gaussian_filter(G,1.6); w=np.clip((D-30)/60,0,1); w[E<14]=0; G=G*(1-w)+S*w; np.save('data/ground_s.npy',G.astype(np.float32))
@nb.njit(cache=True)
def errors(h,tol,hole):
    n=h.shape[0]; e=np.zeros((n,n),np.float32); half=1
    while half<=128:
        s=2*half
        for y in range(0,n):
            for x in range(0,n):
                pass
            break
        for y in range(0,n,half):
            oy=(y//half)&1
            for x in range((1-oy)*half,n,s):
                if oy: v=abs((h[y-half,x]+h[y+half,x])*.5-h[y,x])
                else: v=abs((h[y,x-half]+h[y,x+half])*.5-h[y,x])
                v/=tol[y,x]
                if hole[y,x]: v=1e9
                if half>1:
                    q=half//2
                    for a in (-q,q):
                        for b in (-q,q):
                            if 0<=y+a<n and 0<=x+b<n and e[y+a,x+b]>v: v=e[y+a,x+b]
                e[y,x]=v
        for y in range(half,n,s):
            for x in range(half,n,s):
                # diagonal points to the centre of the parent square
                if half<128:
                    px=((x//(2*s))*2*s+s); py=((y//(2*s))*2*s+s); dx=half if px>x else -half; dy=half if py>y else -half
                else: dx=half; dy=half
                v=abs((h[y-dy,x-dx]+h[y+dy,x+dx])*.5-h[y,x])/tol[y,x]
                if hole[y,x]: v=1e9
                for a,b in ((-half,0),(half,0),(0,-half),(0,half)):
                    if e[y+a,x+b]>v: v=e[y+a,x+b]
                e[y,x]=v
        half*=2
    return e
@nb.njit(cache=True)
def tile(e,x0,y0,idx,out,st):
    k=0; sp=0
    for q in ((0,0,256,256,256,0),(256,256,0,0,0,256)):
        for i in range(6): st[sp,i]=q[i]
        sp+=1
    while sp:
        sp-=1; ax,ay,bx,by,cx,cy=st[sp]; mx=(ax+bx)>>1; my=(ay+by)>>1
        if abs(ax-cx)+abs(ay-cy)>1 and e[y0+my,x0+mx]>1:
            st[sp,0]=cx; st[sp,1]=cy; st[sp,2]=ax; st[sp,3]=ay; st[sp,4]=mx; st[sp,5]=my; sp+=1
            st[sp,0]=bx; st[sp,1]=by; st[sp,2]=cx; st[sp,3]=cy; st[sp,4]=mx; st[sp,5]=my; sp+=1
        else:
            out[k]=(ax,ay,bx,by,cx,cy); k+=1
    return k
e=errors(G,tol,hole); gy,gx=np.gradient(G); L=np.sqrt(gx*gx+gy*gy+1); nx,nz,ny=-gx/L,-gy/L,1/L
buf=bytearray(); meta=[]; st=np.zeros((4096,6),np.int64); TT=TV=0
import sys
for j in range(18):
    for i in range(18):
        x0,y0=i*256,j*256; out=np.zeros((140000,6),np.int64); k=tile(e,x0,y0,None,out,st); t=out[:k].reshape(-1,3,2)
        X,Y=t[...,0]+x0,t[...,1]+y0; cx,cy=X.mean(1),Y.mean(1); 
        drop=(E[Y,X]<-.95).all(1)|(hole[Y,X].any(1)&(np.ptp(G[Y,X],axis=1)>1.2)); t=t[~drop]
        key=t[...,1]*257+t[...,0]; u,inv=np.unique(key,return_inverse=True); inv=inv.reshape(-1,3); v=np.c_[u%257,u//257]
        # counter-clockwise seen from above (x east, z south): flip so that the normal points up
        a,b,c=v[inv[:,0]],v[inv[:,1]],v[inv[:,2]]; ar=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]); inv[ar>0]=inv[ar>0][:,::-1]
        X,Y=v[:,0]+x0,v[:,1]+y0; y=G[Y,X].astype('<f4'); nq=np.round(np.c_[nx[Y,X],ny[Y,X],nz[Y,X]]*127).astype('<i1')
        o=len(buf); buf+=np.c_[v].astype('<u2').tobytes()+y.tobytes()+np.c_[nq,np.zeros(len(v),'<i1')].tobytes(); 
        I=inv.astype('<u4' if len(v)>65535 else '<u2').tobytes(); buf+=I; buf+=b'\0'*(-len(buf)%4)
        meta.append([i*256-2048,j*256-2560,len(v),len(inv)*3,o,round(float(y.min()),1),round(float(y.max()),1),1 if len(v)>65535 else 0]); TT+=len(inv); TV+=len(v)
open('assets/terrain.bin','wb').write(buf); json.dump(dict(tile=256,tiles=meta),open('assets/terrain.json','w')); print('triangles',TT,'vertices',TV,'MB',round(len(buf)/1e6,1),'largest tile',max(m[3]//3 for m in meta))
