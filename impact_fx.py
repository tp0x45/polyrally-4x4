"""Bounded cosmetic contact feedback, driven by recorded 60 Hz events."""
import math
from functools import lru_cache

def impact_event(x,y,z,yaw,delta,kind='contact'):
    if delta<2.: return None
    return (x,y,z,yaw,min(1.,delta/15.),kind)

def recent_impacts(frames,cursor,max_ticks=48):
    # Events are cooldown-limited. At most two active effects even in a replay.
    result=[]
    for i in range(cursor,max(-1,cursor-max_ticks),-1):
        f=frames[i]
        if len(f)>15 and f[15]:
            result.append((f[15],(cursor-i)/60.))
            if len(result)==2: break
    return result

def camera_shake(events):
    if not events: return 0.,0.
    e,t=events[0]; a=max(0.,1-t/.24)*e[4]*.015
    return math.sin(t*92)*a,math.cos(t*77)*a

def samples(event,age):
    x,y,z,yaw,severity,kind=event
    if not 0<=age<.8: return ()
    out=[]
    for j in range(5):
        a=yaw+j*2.399; v=(1.1+j*.2)*severity
        out.append(('smoke',x+math.sin(a)*v*age,y+.35+age*(.6+j*.12),z+math.cos(a)*v*age, max(0.,(1-age/.8)*severity),.16+age*.4))
    if kind=='contact' and severity>.35 and age<.26:
        for j in range(6):
            a=yaw+j*2.399; v=(3+j*.4)*severity
            out.append(('spark',x+math.sin(a)*v*age,y+max(.12,.35+(1+j*.2)*age-4*age*age),z+math.cos(a)*v*age,1-age/.26,.06))
    return out

def haze_color(color,sky,depth,strength):
    # Mild palette blend only beyond 95 m; no alpha surface per polygon.
    t=min(1.,max(0.,(depth-95.)/260.))*strength
    if t<=0: return color
    return tuple(round(a+(b-a)*t) for a,b in zip(color,sky))


@lru_cache(maxsize=4096)
def _fog_band(color,sky,band,strength):
    return haze_color(color,sky,95.+band*2.,strength)

def cached_haze(color,sky,depth,strength):
    """2 m palette bands (<=1 m depth error), bounded across stages/modes."""
    if depth<=95. or not strength: return color
    band=min(130,int((depth-95.)*.5+.5))
    return _fog_band(color,sky,band,strength)
