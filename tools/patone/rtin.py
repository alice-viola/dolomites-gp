"""Right-triangulated irregular terrain, same functions as in build_mesh.py of the lap"""
import numpy as np, numba as nb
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
