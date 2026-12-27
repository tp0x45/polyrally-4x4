"""Slow trail helpers. All dimensions SI; no Pygame dependency."""
import math

WATER_LEVEL=0.0

def water_depth(stage,x,z,floor):
    zone=stage.get('trail_water')
    if not zone: return 0.
    x0,z0,z1,half,level=zone
    if abs(x-x0)>half or not z0<=z<=z1: return 0.
    return max(0.,level-floor)

def gear_limit(gear):
    return (8. if gear<0 else 12. if gear==1 else 40. if gear==3 else 24.)/3.6

def auto_trail_gear(speed,gear,throttle,max_gear=2):
    if speed<.4: return gear
    if gear<1: return 1
    gear=min(max_gear,gear)
    if gear==1 and speed*3.6>10.5 and throttle>.15: return 2
    if gear==2 and max_gear>=3 and speed*3.6>21.5 and throttle>.15: return 3
    if gear==3 and speed*3.6<16.: return 2
    if gear>1 and speed*3.6<6.5: return 1
    return min(max_gear,gear)

def traction(grip,drag,depth,car,locked,low):
    """Extra water resistance and drivetrain advantage; no engine damage."""
    if depth>0:
        grip=min(grip,.60-.20*min(depth,1.))
        drag+=.09*depth + (.035*depth if car['drive']!='4WD' else 0.)
    if locked and car['drive']=='4WD':
        grip=min(.95,grip*1.42); drag*=.68
    if low and car['low_range']:
        grip=min(.98,grip*1.15)
    return grip,drag

def drive_multiplier(car,low):
    return 1.50 if low and car['low_range'] else 1.

def trail_rpm(speed,gear,throttle):
    if gear==0: return 900+throttle*2100
    return min(5600.,max(900.,abs(speed)/gear_limit(gear)*4800+throttle*320))

def clip_above(points,level):
    """Clip polygon in world coordinates to a horizontal water plane."""
    out=[]; prev=points[-1]; a=prev[1]-level
    for p in points:
        b=p[1]-level
        if (a>=0)!=(b>=0):
            t=a/(a-b); out.append((prev[0]+(p[0]-prev[0])*t,level,prev[2]+(p[2]-prev[2])*t))
        if b>=0: out.append(p)
        prev,a=p,b
    return out


def engine_retard(speed,cap,gear,grounded,dt):
    """Soft overspeed engine braking, never hard-clamp velocity."""
    if not grounded or gear==0: return speed
    excess=max(0.,abs(speed)-cap)
    return math.copysign(max(0.,abs(speed)-min(excess, min(3.,excess*1.8)*dt)),speed)


def sector_pacing(segment,surface,offroad=False):
    """(Maximum automatic gear, soft target m/s) for Extreme Trail II.
    Conservative approach bands begin before the technical hazards. A target
    is not a speed clamp; the driver must brake on downhill sections.
    """
    if offroad: return 2,20./3.6
    if surface=='water': return 2,12./3.6
    if 20<=segment<24: return 2,18./3.6 # ford approach
    if 94<=segment<120: return 2,24./3.6 # steep climb
    if 120<=segment<144: return 2,24./3.6 # crossfall
    if 178<=segment<204: return 2,22./3.6 # rock slalom and approach
    if surface=='mud': return 2,24./3.6
    return 3,40./3.6
