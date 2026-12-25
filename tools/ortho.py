# Fetch orthophoto (PAT 2015, 20 cm) in the local grid: tiles of `size` m at `px` pixels, EPSG:25832.
import subprocess, os, sys
from geo import E0,N0
def url(x0,z0,size,px,layer='ecw-rgb-2015'):
    e0=E0+x0; n1=N0-z0
    return f"https://siat.provincia.tn.it/geoserver/stem/wms?service=WMS&version=1.1.1&request=GetMap&layers={layer}&styles=&srs=EPSG:25832&format=image/jpeg&width={px}&height={px}&bbox={e0},{n1-size},{e0+size},{n1}"
def fetch(jobs):
    """jobs: list of (url, file); parallel with a polite limit"""
    jobs=[j for j in jobs if not (os.path.exists(j[1]) and os.path.getsize(j[1])>1500)]
    if not jobs: return
    cfg='\n'.join(f'url = "{u}"\noutput = "{f}"' for u,f in jobs)
    p=subprocess.run(['curl','-sS','--create-dirs','--parallel','--parallel-max','6','--retry','4','-m','900','-K','-'],input=cfg.encode()); print('fetched',len(jobs),'rc',p.returncode)
