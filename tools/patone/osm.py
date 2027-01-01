"""OpenStreetMap ways along the road in local metres. x east, z south, same origin as the lap in Trento."""
import os, json, sys, numpy as np; sys.path.insert(0, 'tools'); from geo import ll2xz
def geom(g): a = np.array([(q['lat'], q['lon']) for q in g if q]); x, z = ll2xz(a[:, 0], a[:, 1]); return np.stack([x, z], 1)
def ways(name, cond=lambda t: True):
    for e in json.load(open(f'raw/patone/{name}.json'))['elements']:
        t = e.get('tags', {})
        if e['type'] == 'way' and 'geometry' in e and cond(t): yield e, t, geom(e['geometry'])
def route(n): c = np.array(json.load(open(f'raw/patone/r{n}.json'))['routes'][0]['geometry']['coordinates']); x, z = ll2xz(c[:, 1], c[:, 0]); return np.stack([x, z], 1)
NEW = set() # houses that stand on the road because they are newer than the heights and the photo
MOVE = {71121756: [-1.4, .3], 71121674: [1.5, -.3], 71121769: [1.5, -.3], 71121608: [1.5, -.5]} # the last street before the square of Patone is 4.1 m wide between its houses: these four stand back a little, so that the cars of the game get through
def houses(raw=False):
    """outlines of all buildings with holes, like bld.load()"""
    import bld; B = []
    for e in json.load(open('raw/patone/houses.json'))['elements']:
        t = e.get('tags', {})
        if e['type'] == 'way':
            if len(e.get('geometry', [])) > 3: B.append(dict(id=e['id'], t=t, o=[bld.xz([(p['lat'], p['lon']) for p in e['geometry']])], h=[]))
        else: B.append(dict(id=-e['id'], t=t, o=[bld.xz(r) for r in bld.rings(e['members'], 'outer')], h=[bld.xz(r) for r in bld.rings(e['members'], 'inner')]))
    B = [b for b in B if b['o'] and b['id'] not in NEW]
    if not raw and os.path.exists('data/patone/shift.json'): # to the place where the heights show the roof
        S = json.load(open('data/patone/shift.json'))
        for b in B:
            if str(b['id']) in S: b['o'] = [np.asarray(r) + S[str(b['id'])] for r in b['o']]; b['h'] = [np.asarray(r) + S[str(b['id'])] for r in b['h']]
    if not raw:
        for b in B:
            if b['id'] in MOVE: b['o'] = [np.asarray(r) + MOVE[b['id']] for r in b['o']]; b['h'] = [np.asarray(r) + MOVE[b['id']] for r in b['h']]
    return B
