"""Render-only visibility and bounded opt-in diagnostics."""
import csv
import math
from datetime import datetime
from pathlib import Path

HUD_MODES=('FULL','MINIMAL','CLEAN')

def clip_code(p, fov, cx, cy, bottom, near=.55):
    x,y,z=p
    return ((1 if z<near else 0) | (2 if x*fov < -cx*z else 0) |
            (4 if x*fov > cx*z else 0) | (8 if y*fov > cy*z else 0) |
            (16 if -y*fov > bottom*z else 0))

def upward_plane(a,b,c):
    u=tuple(y-x for x,y in zip(a,b)); v=tuple(y-x for x,y in zip(a,c))
    n=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
    length=math.sqrt(sum(x*x for x in n))
    if length<1e-9: return (0.,1.,0.,-a[1])
    sign=(1 if n[1]>=0 else -1)/length
    n=tuple(x*sign for x in n)
    return (*n,-sum(x*y for x,y in zip(n,a)))

def deck_planes(q):
    return upward_plane(q[0],q[1],q[2]),upward_plane(q[0],q[2],q[3])

def deck_visible(planes,camera):
    x,y,z=camera
    return any(a*x+b*y+c*z+d>=-.05 for a,b,c,d in planes)

class PerformanceCapture:
    LIMIT=36000
    FIELDS=('frame','stage','detail','sound','camera','hud','opponents','frame_ms','work_ms','wait_ms','sim_ms','audio_ms','camera_ms','ground_ms','road_ms','scenery_ms','cars_ms','hud_ms','flip_ms','terrain','road','props','car_faces','audio_restarts','screenshot','version','session','route','car','race_mode','profile','width','height','render_mode','fps_cap','replay','x_m','z_m','speed_kmh','net_role','net_rtt_ms','net_snapshot_age_ms','net_peer_age_ms','net_sequence_gaps','net_recoveries')
    def __init__(self): self.active=False; self.rows=[]
    def start(self): self.rows=[]; self.active=True
    def append(self,row):
        if self.active and len(self.rows)<self.LIMIT: self.rows.append(row)
    def stop(self,directory=None):
        self.active=False
        if not self.rows: return None
        folder=Path(directory) if directory is not None else Path.home()/'.local/share/polyrally-4x4/performance'
        try:
            folder.mkdir(parents=True,exist_ok=True)
            path=folder/('performance_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.csv')
            with path.open('w',newline='',encoding='utf-8') as f:
                w=csv.DictWriter(f,fieldnames=self.FIELDS); w.writeheader(); w.writerows(self.rows)
            self.rows=[]
            print(f'Performance saved: {path}')
            return path
        except OSError as exc:
            print(f'Performance save failed: {exc}'); return None
