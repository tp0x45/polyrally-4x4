"""Symmetric, planar arcade contacts for independent full-player vehicles.

The legacy single-player AI contact path is deliberately unchanged.
"""
from dataclasses import dataclass
import math
from vehicles import VEHICLES

@dataclass(frozen=True, slots=True)
class Contact:
    a: int
    b: int
    normal: tuple[float,float]
    penetration: float
    impulse: float


def footprint(state, config):
    car=VEHICLES[config.car_key]
    c,s=math.cos(state.car_yaw),math.sin(state.car_yaw)
    return ((c,-s),(s,c)), ((car['track']+car['wheel_w'])/2,car['wheelbase']/2+.55)


def overlap(a, ca, b, cb):
    """Minimum translation axis of two approximate oriented rectangles."""
    if a.in_loop is not None or b.in_loop is not None or abs(a.car_y-b.car_y)>1.4:
        return None
    dx,dz=b.car_x-a.car_x,b.car_z-a.car_z
    axes_a,half_a=footprint(a,ca); axes_b,half_b=footprint(b,cb)
    best=None
    for nx,nz in (*axes_a,*axes_b):
        projection=dx*nx+dz*nz
        ra=sum(h*abs(nx*x+nz*z) for (x,z),h in zip(axes_a,half_a))
        rb=sum(h*abs(nx*x+nz*z) for (x,z),h in zip(axes_b,half_b))
        depth=ra+rb-abs(projection)
        if depth<=0: return None
        if best is None or depth<best[0]:
            sign=1. if projection>=0 else -1.
            best=(depth,nx*sign,nz*sign)
    return best


def sync_speed(state):
    state.speed=state.vx*math.sin(state.car_yaw)+state.vz*math.cos(state.car_yaw)


def resolve_pair(a,ca,b,cb,ids=(0,1)):
    hit=overlap(a,ca,b,cb)
    if hit is None: return None
    depth,nx,nz=hit
    ia=1./VEHICLES[ca.car_key]['mass']; ib=1./VEHICLES[cb.car_key]['mass']; total=ia+ib
    # Bounded mass-weighted positional correction; leave a tiny contact slop.
    correction=min(.65,max(0.,depth-.005)*.85)/total
    a.car_x-=nx*correction*ia; a.car_z-=nz*correction*ia
    b.car_x+=nx*correction*ib; b.car_z+=nz*correction*ib
    closing=(b.vx-a.vx)*nx+(b.vz-a.vz)*nz
    impulse=max(0.,-1.12*closing/total)
    a.vx-=nx*impulse*ia; a.vz-=nz*impulse*ia
    b.vx+=nx*impulse*ib; b.vz+=nz*impulse*ib
    sync_speed(a); sync_speed(b)
    return Contact(*ids,(nx,nz),depth,impulse)
