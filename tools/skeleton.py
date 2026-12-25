# Straight skeleton of a polygon with holes -> one planar roof face per edge. faces(rings) -> list of (ring index, edge index, [(x,z,d), ...]) or None if the result is not a clean partition.
# d = distance from the edge line (roof height = eaves + slope * d). Interior must be on the left of every edge in (x, z) maths axes: outer rings counter-clockwise, holes clockwise.
import heapq, itertools, math, random
class V:
    __slots__=('x','z','t','vx','vz','l','r','p','n','ok')
def faces(rings, seed=1):
    rnd=random.Random(seed); E=[]; loops=[]
    for ri,r in enumerate(rings):
        q=[(x+rnd.uniform(-.004,.004),z+rnd.uniform(-.004,.004)) for x,z in r]; m=len(q); base=len(E)
        for i in range(m):
            a,b=q[i],q[(i+1)%m]; dx,dz=b[0]-a[0],b[1]-a[1]; L=math.hypot(dx,dz)
            if L<.02: return None
            dx/=L; dz/=L; nx,nz=-dz,dx; E.append((nx,nz,nx*a[0]+nz*a[1],dx,dz,a,b,ri,i))
        loops.append((q,base,m))
    arcs=[[] for _ in E]; heap=[]; tick=itertools.count(); active=[[] for _ in E]   # active[e]: vertices whose right edge is e
    def vel(l,r):
        a,b=E[l],E[r]; D=a[0]*b[1]-a[1]*b[0]
        if abs(D)<1e-9:
            if a[0]*b[0]+a[1]*b[1]>0: return a[0],a[1]
            return None
        return (b[1]-a[1])/D,(a[0]-b[0])/D
    def meet(i,j,k):   # point at equal offset t from three edges
        a,b,c=E[i],E[j],E[k]; m=((a[0],a[1],-1.),(b[0],b[1],-1.),(c[0],c[1],-1.)); s=(a[2],b[2],c[2])
        D=m[0][0]*(m[1][1]*m[2][2]-m[1][2]*m[2][1])-m[0][1]*(m[1][0]*m[2][2]-m[1][2]*m[2][0])+m[0][2]*(m[1][0]*m[2][1]-m[1][1]*m[2][0])
        if abs(D)<1e-10: return None
        X=(s[0]*(m[1][1]*m[2][2]-m[1][2]*m[2][1])-m[0][1]*(s[1]*m[2][2]-m[1][2]*s[2])+m[0][2]*(s[1]*m[2][1]-m[1][1]*s[2]))/D
        Z=(m[0][0]*(s[1]*m[2][2]-m[1][2]*s[2])-s[0]*(m[1][0]*m[2][2]-m[1][2]*m[2][0])+m[0][2]*(m[1][0]*s[2]-s[1]*m[2][0]))/D
        T=(m[0][0]*(m[1][1]*s[2]-s[1]*m[2][1])-m[0][1]*(m[1][0]*s[2]-s[1]*m[2][0])+s[0]*(m[1][0]*m[2][1]-m[1][1]*m[2][0]))/D
        return X,Z,T
    def new(x,z,t,l,r):
        v=V(); v.x,v.z,v.t,v.l,v.r,v.ok=x,z,t,l,r,True; w=vel(l,r)
        if w is None: w=(0.,0.)
        v.vx,v.vz=w; active[r].append(v); return v
    def arc(v,x,z,t):
        if abs(v.x-x)+abs(v.z-z)<1e-7: pass
        s=((v.x,v.z,v.t),(x,z,t)); arcs[v.l].append(s); arcs[v.r].append(s)
    def link(a,b): a.n=b; b.p=a
    def edge_ev(a):
        b=a.n
        if b is a: return
        m=meet(a.l,a.r,b.r)
        if m and m[2]>=max(a.t,b.t)-1e-6: heapq.heappush(heap,(m[2],next(tick),0,a,b,m))
    def split_ev(v):
        a,b=E[v.l],E[v.r]
        if a[3]*b[4]-a[4]*b[3]>=-1e-7: return   # convex
        for e in range(len(E)):
            if e==v.l or e==v.r or not active[e]: continue
            c=E[e]
            if v.vx*c[0]+v.vz*c[1]>=1-1e-9: continue
            m=meet(v.l,v.r,e)
            if m and m[2]>v.t+1e-7: heapq.heappush(heap,(m[2],next(tick),1,v,e,m))
    def settle(v):     # small loops end here; returns False when finished
        if v.n is v: v.ok=False; return False
        if v.n.n is v: 
            w=v.n; arc(v,w.x,w.z,w.t); v.ok=w.ok=False; return False
        return True
    for q,base,m in loops:
        vs=[new(q[i][0],q[i][1],0.,base+(i-1)%m,base+i) for i in range(m)]
        for i in range(m): link(vs[i],vs[(i+1)%m])
    first=[v for a in active for v in a]
    for v in first: edge_ev(v); split_ev(v)
    guard=0
    while heap:
        guard+=1
        if guard>60000: return None
        t,_,k,a,b,m=heapq.heappop(heap); x,z,t=m
        if k==0:
            if not(a.ok and b.ok and a.n is b): continue
            if a.p is b.n:
                c=a.p; [arc(q,x,z,t) for q in (a,b,c)]; a.ok=b.ok=c.ok=False; continue
            arc(a,x,z,t); arc(b,x,z,t); a.ok=b.ok=False; w=new(x,z,t,a.l,b.r); link(a.p,w); link(w,b.n)
            if settle(w): edge_ev(w); edge_ev(w.p); split_ev(w)
        else:
            if not a.ok: continue
            v=a; e=b; c=E[e]; hit=None
            for u in active[e]:
                if not u.ok: continue
                y=u.n
                if u is v or y is v: continue
                s=x*c[3]+z*c[4]; s0=(u.x+u.vx*(t-u.t))*c[3]+(u.z+u.vz*(t-u.t))*c[4]; s1=(y.x+y.vx*(t-y.t))*c[3]+(y.z+y.vz*(t-y.t))*c[4]
                if s0-1e-5<=s<=s1+1e-5: hit=(u,y); break
            if not hit: continue
            u,y=hit; arc(v,x,z,t); v.ok=False; p,n=v.p,v.n; v1=new(x,z,t,v.l,e); v2=new(x,z,t,e,v.r); link(p,v1); link(v1,y); link(u,v2); link(v2,n)
            for w in (v1,v2):
                if settle(w): edge_ev(w); edge_ev(w.p); split_ev(w)
    out=[]; A=0.
    for i,e in enumerate(E):
        pts={}
        for s in arcs[i]:
            for X,Z,T in s:
                if T>1e-6: pts[(round(X,3),round(Z,3))]=(X,Z,T)
        a,b=e[5],e[6]; q=sorted(pts.values(),key=lambda w:-(w[0]*e[3]+w[1]*e[4])); poly=[(a[0],a[1],0.),(b[0],b[1],0.)]+q
        s=0.
        for j in range(len(poly)): u,w=poly[j],poly[(j+1)%len(poly)]; s+=u[0]*w[1]-w[0]*u[1]
        A+=s/2; out.append((e[7],e[8],poly))
        if len(poly)<3: return None
    P=0.
    for r in rings:
        for j in range(len(r)): u,w=r[j],r[(j+1)%len(r)]; P+=(u[0]*w[1]-w[0]*u[1])/2
    return out if abs(A-P)<.02*P+.3 else None
if __name__=='__main__':
    import sys,time; sys.path.insert(0,'tools'); import bld, numpy as np
    B=bld.load(); t0=time.time(); ok=bad=0; big=[]
    def area(r): return sum(r[j][0]*r[(j+1)%len(r)][1]-r[(j+1)%len(r)][0]*r[j][1] for j in range(len(r)))/2
    def clean(r):
        q=[]
        for p in r:
            if not q or math.hypot(p[0]-q[-1][0],p[1]-q[-1][1])>.12: q.append((float(p[0]),float(p[1])))
        while len(q)>3 and math.hypot(q[0][0]-q[-1][0],q[0][1]-q[-1][1])<.12: q.pop()
        return q
    for b in B[:3000]:
        r=[clean(q) for q in b['o'][:1]]; h=[clean(q) for q in b['h']]; r=[q if area(q)>0 else q[::-1] for q in r]; h=[q if area(q)<0 else q[::-1] for q in h if len(q)>2]
        if len(r[0])<3: continue
        f=None
        for s in range(4):
            try: f=faces(r+h,s)
            except (ZeroDivisionError,RecursionError): f=None
            if f: break
        if f: ok+=1
        else: bad+=1; big.append((b['id'],len(r[0]),len(h)))
    print('ok',ok,'failed',bad,'time',round(time.time()-t0,1),'s',big[:20])
