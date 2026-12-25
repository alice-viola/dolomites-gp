# Mosaics of the far elevation / satellite tiles, sampled in local coordinates
import sys,math,glob,re; sys.path.insert(0,'tools'); import numpy as np, imagecodecs
from scipy import ndimage as nd
from geo import E0,N0
def xz2ll(x,z):
    # inverse UTM32 (Snyder), vectorised, enough precision for texturing
    E=np.asarray(x,float)+E0-500000; N=N0-np.asarray(z,float); a=6378137.; f=1/298.257222101; e2=f*(2-f); k0=.9996; ep=e2/(1-e2); M=N/k0; mu=M/(a*(1-e2/4-3*e2**2/64-5*e2**3/256)); e1=(1-math.sqrt(1-e2))/(1+math.sqrt(1-e2))
    p=mu+(3*e1/2-27*e1**3/32)*np.sin(2*mu)+(21*e1**2/16-55*e1**4/32)*np.sin(4*mu)+151*e1**3/96*np.sin(6*mu); s,c,t=np.sin(p),np.cos(p),np.tan(p); C=ep*c*c; T=t*t; Nn=a/np.sqrt(1-e2*s*s); R=a*(1-e2)/(1-e2*s*s)**1.5; D=E/(Nn*k0)
    lat=p-(Nn*t/R)*(D**2/2-(5+3*T+10*C-4*C*C-9*ep)*D**4/24); lon=(D-(1+2*T+C)*D**3/6+(5-2*C+28*T)*D**5/120)/c; return np.degrees(lat),np.degrees(lon)+9
def mosaic(kind,z):
    F=glob.glob(f'raw/far/{kind}/{z}_*'); K=[tuple(map(int,re.findall(r'(\d+)_(\d+)\.',f)[0])) for f in F]; x0=min(k[0] for k in K); y0=min(k[1] for k in K); w=max(k[0] for k in K)-x0+1; h=max(k[1] for k in K)-y0+1; out=None
    for f,(x,y) in zip(F,K):
        im=imagecodecs.imread(f)[...,:3]; S=im.shape[0]
        if kind=='dem': im=im.astype(np.float32); im=im[...,0]*256+im[...,1]+im[...,2]/256-32768
        if out is None: out=np.zeros((h*S,w*S)+im.shape[2:],np.float32)
        out[(y-y0)*S:(y-y0+1)*S,(x-x0)*S:(x-x0+1)*S]=im
    return out,x0,y0,S,z
def sample(m,x,z,order=1):
    a,x0,y0,S,zz=m; lat,lon=xz2ll(x,z); n=2**zz; u=((lon+180)/360*n-x0)*S-.5; v=((1-np.arcsinh(np.tan(np.radians(lat)))/math.pi)/2*n-y0)*S-.5
    f=lambda q: nd.map_coordinates(q,[v,u],order=order,mode='nearest'); return f(a) if a.ndim==2 else np.stack([f(a[...,k]) for k in range(3)],-1)
