"""Persistent best-run telemetry, keyed by full race configuration."""
import gzip, hashlib, json, math
from pathlib import Path
ROOT=Path.home()/'.local/share/polyrally-4x4/ghosts'

def path_for(key,root=ROOT): return Path(root)/(hashlib.sha256(key.encode()).hexdigest()+'.json.gz')
def save_ghost(key,frames,seconds,root=ROOT):
    n=round(seconds*60)
    if n<1 or n>len(frames): return False
    p=path_for(key,root); tmp=p.with_suffix('.tmp')
    try:
        p.parent.mkdir(parents=True,exist_ok=True)
        with gzip.open(tmp,'wt',encoding='utf8') as f: json.dump({'key':key,'frames':[list(v[:14]) for v in list(frames)[-n:]]},f,separators=(',',':'))
        tmp.replace(p); return True
    except OSError: return False

def load_ghost(key,root=ROOT):
    try:
        with gzip.open(path_for(key,root),'rt',encoding='utf8') as f:
            raw=f.read(16_000_001)
        if len(raw)>16_000_000: return ()
        data=json.loads(raw)
        if data['key']!=key or not 0<len(data['frames'])<=18000: return ()
        frames=data['frames']
        if not isinstance(frames,list) or not all(isinstance(v,list) and len(v)==14 and all(type(x) in (float,int) and abs(x)<=1e8 and math.isfinite(x) for x in v[:10]) and type(v[10]) is int and -1<=v[10]<=6 and type(v[11]) is bool and isinstance(v[12],str) and type(v[13]) is bool for v in frames): return ()
        return tuple(tuple(v) for v in frames)
    except (OSError,EOFError,ValueError,KeyError,TypeError,OverflowError,RecursionError): return ()

def ghost_pose(frames,elapsed,key):
    if not frames or elapsed<=0 or elapsed*60>len(frames)+1: return ()
    f=frames[min(len(frames)-1,max(0,round(elapsed*60)-1))]
    return ((key,*f[:8],f[11],True),)
