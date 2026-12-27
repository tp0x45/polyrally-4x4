"""Single-view TV director and explicit screenshot capture (presentation only)."""
from dataclasses import dataclass
from pathlib import Path
from datetime import datetime
import math


def clamp(v,lo,hi): return max(lo,min(hi,v))

@dataclass(frozen=True)
class Shot:
    name:str
    position:tuple
    yaw:float
    pitch:float
    focal:float

class BroadcastDirector:
    def __init__(self): self.reset()
    def reset(self):
        self.kind=None; self.tripod=None; self.since=None; self.last_time=None; self.last=None; self.rival_key=None
    def update(self,stage,player,rivals,t,dt,replay,ground):
        x,y,z,yaw,pitch=player[:5]; p=(x,y,z)
        candidates=[r for r in rivals if not r[-1] and math.dist(p,r[1:4])<28.]
        closest=min(candidates,key=lambda r:math.dist(p,r[1:4]),default=None)
        stunt=abs(math.remainder(pitch,math.tau))>.70
        jump=self.last is not None and y>ground(stage,x,z)+1.25
        discontinuity=self.last_time is None or abs(t-self.last_time)>.5
        if discontinuity: self.reset()
        elapsed=abs(t-self.since) if self.since is not None else 100.
        # In live driving use only fixed tripods. Replays can choose alternate compositions.
        change=self.kind is None or elapsed>=3.0 or (replay and (stunt or jump) and self.kind!='STUNT' and elapsed>=.65)
        if change:
            if replay and (stunt or jump): kind='STUNT'
            elif replay and closest and int(t/3)%3!=2: kind='BATTLE'
            elif replay and int(t/3)%3==2: kind='AERIAL'
            else: kind='TRACKSIDE'
            self.kind=kind; self.since=t; self.rival_key=closest[0] if kind=='BATTLE' and closest else None
            if kind=='TRACKSIDE':
                cams=stage.get('tv_cams',())
                # Prefer a visible mid-distance view, not a tripod immediately underneath the car.
                def score(c):
                    d=math.dist(c,p); return abs(d-27.) + (30. if d<8. else 0.)
                best=min(cams,key=score,default=(x+14,y+5,z+16))
                if self.tripod is not None and 10.<math.dist(self.tripod,p)<65. and score(self.tripod)<score(best)+12.: best=self.tripod
                self.tripod=(best[0],max(best[1],ground(stage,best[0],best[2])+2.0),best[2])
        kind=self.kind; target=(x,y+.9,z); sy,cy=math.sin(yaw),math.cos(yaw)
        if kind=='TRACKSIDE':
            pos=self.tripod
            if math.dist(pos,p)>95.: # rapid travel / long camera gap: fallback local shot
                self.tripod=pos=(x+14*cy-14*sy,max(y+5,ground(stage,x+14*cy-14*sy,z-14*sy-14*cy)+2.),z-14*sy-14*cy); change=True
            d=math.dist(pos,target); focal=clamp(620+d*6.5,650,1350)
        elif kind=='BATTLE':
            other=next((r for r in rivals if r[0]==self.rival_key and not r[-1] and math.dist(p,r[1:4])<45.),None)
            if other: target=((x+other[1])/2,(y+other[2])/2+1.,(z+other[3])/2)
            pos=(target[0]+cy*16-sy*11,target[1]+6,target[2]-sy*16-cy*11); focal=720.
        elif kind=='AERIAL':
            pos=(x-sy*18+cy*6,y+22,z-cy*18-sy*6); focal=780.
        else:
            pos=(x+cy*18-sy*5,y+5,z-sy*18-cy*5); focal=850.
        if kind!='TRACKSIDE':
            if self.last is not None and not change:
                a=1-math.exp(-7*max(0.,dt)); pos=tuple(u+(v-u)*a for u,v in zip(self.last.position,pos))
            pos=(pos[0],max(pos[1],ground(stage,pos[0],pos[2])+1.5),pos[2])
        dx,dy,dz=(a-b for a,b in zip(target,pos)); aim=math.atan2(dx,dz); tilt=math.atan2(dy,max(1.,math.hypot(dx,dz)))
        if self.last and not change:
            a=1-math.exp(-10*max(0.,dt)); aim=self.last.yaw+math.remainder(aim-self.last.yaw,math.tau)*a; tilt=self.last.pitch+(tilt-self.last.pitch)*a; focal=self.last.focal+(focal-self.last.focal)*a
        self.last_time=t; self.last=Shot(kind,pos,aim,tilt,focal); return self.last


def save_screenshot(pg,screen,folder=None,now=None):
    folder=Path(folder) if folder is not None else Path.home()/'.local/share/polyrally-4x4/screenshots'
    try:
        folder.mkdir(parents=True,exist_ok=True)
        stamp=(now or datetime.now()).strftime('%Y%m%d_%H%M%S_%f')
        path=folder/f'polyrally_{stamp}.png'; pg.image.save(screen,str(path)); print(f'Screenshot saved: {path}'); return path
    except (OSError,ValueError,RuntimeError) as exc:
        print(f'Screenshot failed: {exc}'); return None
    except Exception as exc: # pygame.error may not subclass RuntimeError on every build
        print(f'Screenshot failed: {exc}'); return None
