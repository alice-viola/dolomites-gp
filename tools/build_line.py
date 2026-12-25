# Racing line (minimum curvature inside the track limits), speed profile and kerbs -> assets/line.bin (f32: offset d, speed m/s, longitudinal accel, rubber 0..1 per metre) + assets/line.json
import numpy as np, json, scipy.sparse as sp, scipy.sparse.linalg as sl
from scipy import ndimage as nd
T=np.load('data/track.npz'); p,nr,t,y,cf,wl,wr,bl,br,kap,surf=[T[k] for k in('p','nr','t','y','cf','wl','wr','bl','br','kap','surf')]; n=len(p)
P1=sp.csr_matrix((np.ones(n),(np.arange(n),(np.arange(n)+1)%n)),shape=(n,n)); I=sp.identity(n,format='csr'); D2=P1-2*I+P1.T; D1=P1-I
Nx,Nz=sp.diags(nr[:,0]),sp.diags(nr[:,1]); A=[D2@Nx,D2@Nz]; c=[D2@p[:,0],D2@p[:,1]]; Q=sum(a.T@a for a in A)+1e-5*D1.T@D1+1e-9*I; q=sum(a.T@b for a,b in zip(A,c))
room=lambda b,w: np.where(b-w>.7,.75,1.02); lo=-(wl-room(bl,wl)); hi=wr-room(br,wr); lo=np.minimum(lo,-.2); hi=np.maximum(hi,.2)
rho=2e-4; K=sl.splu((Q+rho*I).tocsc()); z=np.zeros(n); u=np.zeros(n)
for it in range(6000):
    x=K.solve(rho*(z-u)-q); z=np.clip(x+u,lo,hi); u+=x-z
    if it in(1500,3000): rho*=.25; u*=4; K=sl.splu((Q+rho*I).tocsc())
d=nd.gaussian_filter1d(np.clip(x,lo,hi),2.5,mode='wrap'); L=p+nr*d[:,None]; T1=np.roll(L,-1,0)-np.roll(L,1,0); ds=np.linalg.norm(T1,axis=1)/2; T1/=2*ds[:,None]; T2=np.roll(L,-1,0)-2*L+np.roll(L,1,0); k=(T1[:,0]*T2[:,1]-T1[:,1]*T2[:,0])/ds**2; k=nd.gaussian_filter1d(k,2,mode='wrap')
print('line length',ds.sum().round(1),'min radius',(1/np.abs(k).max()).round(1),'centre line min radius',(1/np.abs(kap).max()).round(1))
# speed profile
m,g,rho_a,ClA,CdA,Pw=640,9.81,1.2,3.7,1.25,655e3; mu=np.where(surf==1,1.30,1.60); yy=y+cf*d; s1=np.gradient(yy)/ds; kv=nd.gaussian_filter1d(np.gradient(s1)/ds,4,mode='wrap'); bank=cf*np.sign(-k)*1.0
F=lambda v,i: np.maximum(m*(g+v*v*kv[i])+.5*rho_a*ClA*v*v,m*2.0)
v=np.full(n,95.)
for _ in range(60): N=F(v,np.arange(n)); v=.5*v+.5*np.minimum(95.,np.sqrt(np.maximum(9,(mu*N/m)*.97/np.maximum(np.abs(k),1e-5))))
vlat=v.copy()
def grip(v,i): N=F(v,i); a=v*v*abs(k[i]); G=mu[i]*N/m; return np.sqrt(max(.04,1-(a/G)**2))*G
for lap in range(2):
    for i in range(n-1,-1,-1):
        j=(i+1)%n; a=grip(v[j],j)*.90+.5*rho_a*CdA*v[j]**2/m+g*s1[j]; v[i]=min(v[i],np.sqrt(v[j]**2+2*max(a,1)*ds[i]))
for lap in range(2):
    for i in range(n):
        j=(i+1)%n; a=min(grip(v[i],i)*.62,Pw/max(v[i],8)/m)-.5*rho_a*CdA*v[i]**2/m-g*s1[i]; v[j]=min(v[j],np.sqrt(max(v[i]**2+2*a*ds[i],25)))
ax=(np.roll(v,-1)**2-v**2)/(2*ds); lap=(ds/v).sum(); print('ideal lap',int(lap//60),'min',round(lap%60,1),'s | speed km/h min/mean/max',(v.min()*3.6).round(),(ds.sum()/lap*3.6).round(),(v.max()*3.6).round())
rub=np.clip(np.maximum(-nd.gaussian_filter1d(ax,6,mode='wrap')/30,np.abs(k)*v*v/38),0,1); rub=np.clip(.28+.72*nd.gaussian_filter1d(rub,10,mode='wrap'),0,1)
np.c_[d,v,ax,rub].astype('<f4').tofile('assets/line.bin')
# kerbs: where the line uses the edge around a corner and there is run-off behind it
R=[]; ks=nd.gaussian_filter1d(np.abs(k),8,mode='wrap'); st=np.zeros(n,bool)
for a,b,_ in json.load(open('assets/track.json'))['structures']: st[a-3:b+4]=True
for side,(w,b,e) in enumerate(((wl,bl,wl+d),(wr,br,wr-d))):
    on=(e<1.75)&(ks>1/170)&(b-w>.62)&(surf==0)&~st; on=nd.binary_closing(np.r_[on,on,on],np.ones(15))[n:2*n]; on=nd.binary_opening(np.r_[on,on,on],np.ones(9))[n:2*n]; on=nd.binary_dilation(np.r_[on,on,on],np.ones(9))[n:2*n]&(b-w>.5)&~st; lab,c=nd.label(on)
    for q in range(1,c+1): i=np.where(lab==q)[0]; (len(i)>=9) and R.append([int(i[0]),int(i[-1]),side])
corners=[]; on=ks>1/110; lab,c=nd.label(on)
for q in range(1,c+1): i=np.where(lab==q)[0]; j=i[np.argmax(ks[i])]; corners.append([int(i[0]),int(j),int(i[-1]),int(np.sign(k[j])),round(float(v[i].min()*3.6))])
json.dump(dict(ideal=round(float(lap),2),kerbs=R,corners=corners),open('assets/line.json','w')); print('kerbs',len(R),'total',sum(b-a for a,b,_ in R),'m | corners',len(corners)); print('slowest',sorted((c[4],c[1]) for c in corners)[:10]); f=np.where(v*3.6>270)[0]; print('metres above 270 km/h:',len(f),'above 200:',int((v*3.6>200).sum()))
