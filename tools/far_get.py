# Download list for the terrain outside the LiDAR area: Mapterhorn elevation + Sentinel-2 cloudless 2016 (CC BY 4.0). prints a curl config
import sys,math; sys.path.insert(0,'tools')
from utm import *
import numpy as np
def tile(lat,lon,z): n=2**z; return int((lon+180)/360*n),int((1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n)
LAT,LON=46.0585,11.1290; K=111180.0; KX=111320*math.cos(math.radians(LAT))
def box(r,z,fmt,d,ext):
    x0,y0=tile(LAT+r/K,LON-r/KX,z); x1,y1=tile(LAT-r/K,LON+r/KX,z)
    for x in range(x0,x1+1):
        for y in range(y0,y1+1): print(f'url = "{fmt.format(x=x,y=y,z=z)}"\noutput = "raw/far/{d}/{z}_{x}_{y}.{ext}"')
M="https://tiles.mapterhorn.com/{z}/{x}/{y}.webp"; S="https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg"
box(3900,14,M,'dem','webp'); box(9500,12,M,'dem','webp'); box(34000,10,M,'dem','webp'); box(9500,13,S,'s2','jpg'); box(34000,11,S,'s2','jpg')
