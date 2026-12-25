#!/bin/sh
# Download the LiDAR tiles (ground, first-return surface, buildings) around the lap, at most 24 per request like the portal allows.
cd "$(dirname "$0")/../raw" || exit 1
python3 - > lidar/batches.txt <<'P'
import json
L=json.load(open('lap.json')); E0,N0=664500,5102500; need=set()
for x,z in zip(L['x'],L['z']):
    for dx in (-420,0,420):
        for dz in (-420,0,420): need.add((int((E0+x+dx)//500*500),int((N0-z+dz)//500*500)))
need=sorted(need)
for i in range(0,len(need),24): print(' '.join(f'{a},{b}' for a,b in need[i:i+24]))
P
for p in dtm dsmf dbm; do n=0; while read -r l; do n=$((n+1)); [ -s lidar/$p$n.zip ] || python3 ../tools/stem.py idx_inqlid2014_${p}_asc.json lidar/$p$n.zip $l; done < lidar/batches.txt; done
