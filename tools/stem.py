# Ask the province's public STEM portal for LiDAR tiles, the same calls its download button makes.
import json, sys, time, os, subprocess
B='https://siat.provincia.tn.it/stem/'
def curl(u,*a): return subprocess.run(['curl','-sS','--fail-with-body','-m','600',B+u,*a],capture_output=True,check=True).stdout
def fetch(files,out):
    r=json.loads(curl('services/merge','-X','POST','-H','Content-Type: application/json','--data',json.dumps({'files':files}))); print('job',{k:v for k,v in r.items() if k!='token'},flush=True)
    q=f"id={r['id']}&token={r['token']}"
    for _ in range(120):
        s=json.loads(curl('services/file/info?'+q))
        if s.get('state')!=0: break
        time.sleep(3)
    print('state',s.get('state'),s.get('weight_mb'),flush=True)
    if s.get('state')!=1: print(s); return False
    curl('services/file?'+q,'-o',out); print(out,os.path.getsize(out),flush=True); return True
if __name__=='__main__':
    idx=json.load(open(sys.argv[1]))['features']; out=sys.argv[2]; want=[tuple(map(int,a.split(','))) for a in sys.argv[3:]]
    fl=[f['properties']['location'] for f in idx if (f['properties']['x_min'],f['properties']['y_min']) in want]
    print(len(fl),'files',flush=True); fetch(fl,out)
