# Closed lap polyline in local metres: OSM street geometry for the drawn route, hand-placed control points where the streets need joining.
import json, sys, math, numpy as np
sys.path.insert(0,'tools')
import geo
d=json.load(open('raw/roads.json'))['elements']; W={e['id']:e for e in d if e['type']=='way' and 'geometry' in e}
ND={}
for e in W.values():
    X,Z=geo.ll2xz([p['lat'] for p in e['geometry']],[p['lon'] for p in e['geometry']])
    for n,x,z in zip(e['nodes'],X,Z): ND[n]=(float(x),float(z))
M=[ND[n] for n in json.load(open('raw/matched.json'))]
def way(i,rev=False):
    P=[ND[n] for n in W[i]['nodes']]; return P[::-1] if rev else P
def named(name,box=None):
    return [(i,ND[W[i]['nodes'][0]],ND[W[i]['nodes'][-1]]) for i in W if W[i]['tags'].get('name')==name]
if __name__=='__main__':
    for nm in ['Via Rodolfo Belenzani','Via Roma','Via Andrea Pozzo','Via Torre Vanga','Via San Lorenzo','Via della Prepositura','Piazza Santa Maria Maggiore','Via Camillo Benso Cavour','Via Verruca','Via Papiria','Via Brescia']:
        print(nm)
        for i,a,b in named(nm): print('  ',i,tuple(round(v) for v in a),tuple(round(v) for v in b),len(W[i]['nodes']),W[i]['tags'].get('oneway'),W[i]['tags'].get('lanes'))
