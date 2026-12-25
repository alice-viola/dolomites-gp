# Small BC1 (DXT1) encoder with mip chain, parallel numba
import numpy as np, numba as nb
@nb.njit(parallel=True,cache=True,fastmath=True)
def enc(im):
    H,W=im.shape[0]//4,im.shape[1]//4; out=np.zeros((H,W,4),np.uint16)
    for by in nb.prange(H):
        p=np.empty((16,3),np.float32)
        for bx in range(W):
            m0=m1=m2=0.
            for k in range(16):
                for c in range(3): p[k,c]=im[by*4+(k>>2),bx*4+(k&3),c]
                m0+=p[k,0]; m1+=p[k,1]; m2+=p[k,2]
            m0/=16; m1/=16; m2/=16; xx=xy=xz=yy=yz=zz=0.
            for k in range(16): a=p[k,0]-m0; b=p[k,1]-m1; c=p[k,2]-m2; xx+=a*a; xy+=a*b; xz+=a*c; yy+=b*b; yz+=b*c; zz+=c*c
            vx,vy,vz=.6,1.,.4
            for _ in range(4):
                a=xx*vx+xy*vy+xz*vz; b=xy*vx+yy*vy+yz*vz; c=xz*vx+yz*vy+zz*vz; L=max(abs(a),abs(b),abs(c))
                if L<1e-6: break
                vx,vy,vz=a/L,b/L,c/L
            n=vx*vx+vy*vy+vz*vz; lo=1e9; hi=-1e9
            for k in range(16): t=((p[k,0]-m0)*vx+(p[k,1]-m1)*vy+(p[k,2]-m2)*vz)/n; lo=min(lo,t); hi=max(hi,t)
            s=(hi-lo)/16; lo+=s; hi-=s
            def_=0
            r1=min(255.,max(0.,m0+hi*vx)); g1=min(255.,max(0.,m1+hi*vy)); b1=min(255.,max(0.,m2+hi*vz)); r0=min(255.,max(0.,m0+lo*vx)); g0=min(255.,max(0.,m1+lo*vy)); b0=min(255.,max(0.,m2+lo*vz))
            A=(int(r1*31/255+.5)<<11)|(int(g1*63/255+.5)<<5)|int(b1*31/255+.5); B=(int(r0*31/255+.5)<<11)|(int(g0*63/255+.5)<<5)|int(b0*31/255+.5)
            if A<B: A,B=B,A
            if A==B:
                out[by,bx,0]=A; out[by,bx,1]=B; continue
            ar,ag,ab=(A>>11)*255/31,((A>>5)&63)*255/63,(A&31)*255/31; br,bg,bb=(B>>11)*255/31,((B>>5)&63)*255/63,(B&31)*255/31; dx,dy,dz=ar-br,ag-bg,ab-bb; q=1/(dx*dx+dy*dy+dz*dz); bits=0
            for k in range(16):
                t=((p[k,0]-br)*dx+(p[k,1]-bg)*dy+(p[k,2]-bb)*dz)*q; i=1 if t<1/6 else 3 if t<.5 else 2 if t<5/6 else 0; bits|=i<<(2*k)
            out[by,bx,0]=A; out[by,bx,1]=B; out[by,bx,2]=bits&65535; out[by,bx,3]=(bits>>16)&65535
    return out
def chain(im):
    """uint8 sRGB image -> bytes of all mip levels down to 4x4 (box filter in linear-ish space)"""
    a=im.astype(np.float32); out=[]; 
    while True:
        out.append(enc(a).astype('<u2').tobytes())
        if a.shape[0]<=4: break
        b=a*a; a=np.sqrt((b[::2,::2]+b[1::2,::2]+b[::2,1::2]+b[1::2,1::2])*.25)
    return b''.join(out)
