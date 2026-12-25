# Mountains around the city (16 km at 16 m, 67 km at 66 m) as adaptive meshes + colour and normal maps, and the river surfaces -> assets/far*.bin, assets/water.bin
import json, sys, numpy as np; sys.path.insert(0,'tools'); from scipy import ndimage as nd; import far, bc1, numba as nb, importlib.util
from concurrent.futures import ThreadPoolExecutor
src=open('tools/build_mesh.py').read(); a=src.index('@nb.njit'); b=src.index('e=errors('); ns=dict(np=np,nb=nb); exec(src[a:b].replace('cache=True',''),ns); errors,tile=ns['errors'],ns['tile']
Y0=190.; G=np.load('data/ground.npy')
def ring(name,cx,cz,step,zd,zi,tol0,tolk,px):
    N=1025; x=cx+(np.arange(N)-512)*step; z=cz+(np.arange(N)-512)*step; X,Z=np.meshgrid(x,z); md=far.mosaic('dem',zd); H=far.sample(md,X,Z).astype(np.float64)-Y0; H=nd.gaussian_filter(H,.6)
    return N,x,z,X,Z,H
def build(name,cx,cz,step,zd,zi,tol0,tolk,inner,px):
    N,x,z,X,Z,H=ring(name,cx,cz,step,zd,zi,tol0,tolk,px)
    R=np.hypot(X-0,Z+250); tol=tol0+tolk*R; x0,x1,z0,z1=inner; ins=np.minimum(np.minimum(X-x0,x1-X),np.minimum(Z-z0,z1-Z)); H=H-np.clip(ins/step,0,3)*step*.12-(ins>0)*2.
    hole=np.zeros((N,N),bool); e=errors(H,tol,hole); buf=bytearray(); meta=[]; st=np.zeros((4096,6),np.int64); tot=0
    for j in range(4):
        for i in range(4):
            a0,b0=i*256,j*256; out=np.zeros((140000,6),np.int64); k=tile(e,a0,b0,None,out,st); t=out[:k].reshape(-1,3,2); XX,YY=t[...,0]+a0,t[...,1]+b0; t=t[~(ins[YY,XX]>step*3).all(1)]
            if not len(t): continue
            key=t[...,1]*257+t[...,0]; u,inv=np.unique(key,return_inverse=True); inv=inv.reshape(-1,3); v=np.c_[u%257,u//257]; p,q,r=v[inv[:,0]],v[inv[:,1]],v[inv[:,2]]; ar=(q[:,0]-p[:,0])*(r[:,1]-p[:,1])-(q[:,1]-p[:,1])*(r[:,0]-p[:,0]); inv[ar>0]=inv[ar>0][:,::-1]
            y=H[v[:,1]+b0,v[:,0]+a0].astype('<f4'); o=len(buf); buf+=v.astype('<u2').tobytes()+y.tobytes()+inv.astype('<u4').tobytes(); meta.append([float(x[a0]),float(z[b0]),len(v),len(inv)*3,o,float(y.min()),float(y.max())]); tot+=len(inv)
    open(f'assets/{name}.bin','wb').write(buf)
    # normal map (one texel per node) and colour
    h2=far.sample(far.mosaic('dem',zd),X[:-1,:-1]+step/2,Z[:-1,:-1]+step/2).astype(np.float32); gz,gx=np.gradient(nd.gaussian_filter(h2,.5),step); L=np.sqrt(1+gx*gx+gz*gz); (np.stack([-gx/L*.5+.5,-gz/L*.5+.5],-1)*255).round().astype(np.uint8).tofile(f'assets/{name}_n.bin')
    q=(np.arange(px)+.5)/px*1024*step; XX,ZZ=np.meshgrid(x[0]+q,z[0]+q); mi=far.mosaic('s2',zi); im=far.sample(mi,XX,ZZ).astype(np.float32)
    c=np.clip(im/255.,0,1); c=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4); lum=c.mean(-1,keepdims=True); c=np.clip((lum+(c-lum)*1.15)*.80,0,.5); s=np.sqrt(np.clip(c*2,0,1))
    out=bc1.chain((s*255).round().astype(np.uint8))
    open(f'assets/{name}.bc1','wb').write(out); return dict(step=step,px=px,x=float(x[0]),z=float(z[0]),size=1024*step,tiles=meta),tot,(c.mean((0,1))).round(3)
if __name__=='__main__':
    print({k:getattr(far,k).__doc__ for k in('mosaic','sample')}); near=(-2048+8,2560-8,-2560+8,2048-8)
    A,ta,ca=build('far0',256,-256,16,14 if False else 12,13,1.2,.0011,near,2048); hb=8192-40; B,tb,cb=build('far1',256,-256,66,10,11,8,.0011,(256-hb,256+hb,-256-hb,-256+hb),2048); json.dump(dict(far0=A,far1=B),open('assets/far.json','w')); print('triangles',ta,tb,'mean colour',ca,cb)
    # rivers: level = smoothed low ground along the water mask, on an 8 m grid that reaches under the banks
    w=np.load('data/water.npy')>0; g=G[:-1,:-1]; w8=w.reshape(576,8,576,8).mean((1,3)); gg=np.where(w,g,np.nan).reshape(576,8,576,8); import warnings; warnings.simplefilter('ignore'); lv=np.nanpercentile(gg.transpose(0,2,1,3).reshape(576,576,64),35,axis=2); ok=np.isfinite(lv)&(w8>.12); d,ix=nd.distance_transform_edt(~ok,return_indices=True); f=lv[tuple(ix)]; a=nd.gaussian_filter(np.where(ok,f,0),2.2); b=nd.gaussian_filter(ok.astype(float),2.2); f=np.where(b>.02,a/np.maximum(b,1e-6),f); cell=d<=1.5; lab,k=nd.label(ok); sz=nd.sum(ok,lab,range(1,k+1)); big=np.isin(lab,[i+1 for i,s in enumerate(sz) if s>=12]); cell=nd.distance_transform_edt(~big)<=1.5
    P=np.pad(f,((0,1),(0,1)),mode='edge'); Y=(P+np.roll(P,1,0)+np.roll(P,1,1)+np.roll(np.roll(P,1,0),1,1))/4; js,is_=np.where(cell); vid=-np.ones((577,577),int); need=np.zeros((577,577),bool); 
    for a_,b_ in((0,0),(0,1),(1,0),(1,1)): need[js+a_,is_+b_]=True
    vj,vi=np.where(need); vid[vj,vi]=np.arange(len(vj)); V=np.c_[-2048+vi*8,Y[vj,vi]+.22,-2560+vj*8].astype('<f4'); I=np.c_[vid[js,is_],vid[js+1,is_],vid[js+1,is_+1],vid[js,is_],vid[js+1,is_+1],vid[js,is_+1]].astype('<u4'); np.r_[len(V),I.size].astype('<u4').tofile('assets/water.bin'); open('assets/water.bin','ab').write(V.tobytes()+I.tobytes()); print('water',len(V),'vertices',len(js),'cells, level range',V[:,1].min().round(1),V[:,1].max().round(1))
