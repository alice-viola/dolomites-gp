# Merge the 0.5 m LiDAR tiles of one product into a single grid (uint16 centimetres, 0 = no data).
import sys, io, zipfile, glob, numpy as np
from concurrent.futures import ProcessPoolExecutor
X0,Z0,N=-2000,-2500,9000  # west edge, north edge (m), cells of 0.5 m
def one(a):
    zf,name=a; inner=zipfile.ZipFile(io.BytesIO(zipfile.ZipFile(zf).read(name))); t=inner.read(inner.namelist()[0]); h={}
    pos=0
    for _ in range(6):
        e=t.index(b'\n',pos); k,v=t[pos:e].split(); h[k.lower()]=float(v); pos=e+1
    v=np.fromstring(t[pos:].decode(),sep=' ',dtype=np.float32).reshape(int(h[b'nrows']),int(h[b'ncols']))
    return h[b'xllcenter'],h[b'yllcenter'],np.where(v<0,0,np.round(v*100)).astype(np.uint16)
if __name__=='__main__':
    p=sys.argv[1]; jobs=[(f,n) for f in sorted(glob.glob(f'raw/lidar/{p}[0-9].zip')) for n in zipfile.ZipFile(f).namelist() if n.endswith('.zip')]
    out=np.zeros((N,N),np.uint16)
    with ProcessPoolExecutor(6) as ex:
        for x,y,v in ex.map(one,jobs):
            c=round((x-.25-664500-X0)*2); r1=round((5102500-(y-.25)-Z0)*2); r=r1-v.shape[0]
            r_,c_=max(r,0),max(c,0); re,ce=min(r1,N),min(c+v.shape[1],N)
            if re>r_ and ce>c_: out[r_:re,c_:ce]=np.maximum(out[r_:re,c_:ce],v[r_-r:re-r,c_-c:ce-c])
    np.save(f'raw/{p}.npy',out); ok=out>0; print(p,len(jobs),'tiles, filled',ok.mean().round(3),'range',out[ok].min()/100,out[ok].max()/100)
