# Ground under bridges, zebra crossings, lamps, trees and street furniture referenced to the lap -> assets/props.json
import json, sys, numpy as np; sys.path.insert(0,'tools'); from scipy.spatial import cKDTree; from scipy import ndimage as nd; import utm
T=np.load('data/track.npz'); p,nr,t,wl,wr,bl,br,y,cf,surf=[T[k] for k in('p','nr','t','wl','wr','bl','br','y','cf','surf')]; n=len(p); G=np.load('data/ground_s.npy'); tree=cKDTree(p); meta=json.load(open('assets/track.json'))
g=lambda x,z: float(nd.map_coordinates(G,[[z+2560],[x+2048]],order=1,mode='nearest')[0])
els=json.load(open('raw/osm3.json'))['elements']; xy={}
def loc(e): 
    E,N=utm.ll2utm(e['lat'],e['lon'])[:2]; return float(E)-664500, -(float(N)-5102500)
out=dict(bridges=[],zebra=[],lamps=[],signals=[],benches=[],bins=[],cabinets=[])
for a,b,k in meta['structures']:
    if k=='bridge': out['bridges'].append(dict(a=a,b=b,g=[round(min(g(*(p[i]+nr[i]*q)) for q in(-3,0,3)),1) for i in range(a-2,b+3)]))
for e in els:
    if e['type']!='node': continue
    tg=e.get('tags',{}); x,z=loc(e); D,i=tree.query([x,z]); d=float((np.array([x,z])-p[i])@nr[i]); w=wl[i] if d<0 else wr[i]; b=bl[i] if d<0 else br[i]
    if tg.get('highway')=='crossing' and abs(d)<w+1.5 and D<w+2 and surf[i]==0: out['zebra'].append(int(i))
    k={'street_lamp':'lamps','traffic_signals':'signals'}.get(tg.get('highway')) or {'bench':'benches','waste_basket':'bins'}.get(tg.get('amenity')) or {'street_cabinet':'cabinets'}.get(tg.get('man_made'))
    if not k or D>140: continue
    m=.75 if k!='lamps' else .62
    if abs(d)<b+m and D<30: # inside the circuit: move behind the barrier
        q=p[i]+nr[i]*np.sign(d if d else 1)*(b+m); x,z=q; yy=float(y[i]+cf[i]*np.sign(d)*(b+m)); 
    else: yy=g(x,z)
    out[k].append([round(float(x),2),round(yy,2),round(float(z),2),round(float(np.arctan2(p[i][0]-x,-(p[i][1]-z))),2),round(float(D),1)])
z=sorted(set(out['zebra'])); keep=[]
for q in z:
    if not keep or q-keep[-1]>7: keep.append(q)
out['zebra']=keep; json.dump(out,open('assets/props.json','w'),separators=(',',':')); print({k:len(v) for k,v in out.items()})
