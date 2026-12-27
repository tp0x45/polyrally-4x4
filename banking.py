"""Opt-in road crossfall for the speedway; flat and legacy trail physics unchanged."""
import math

def bank_at(road,i,t):
    banks=road.get('banks')
    return banks[i]+(banks[(i+1)%len(banks)]-banks[i])*t if banks else 0.

def crossfall(road,i,x,z):
    a,_,b,dx,_,dz,l2,_=road['_segments'][i]
    t=max(0.,min(1.,((x-a)*dx+(z-b)*dz)/max(l2,1e-9)))
    lateral=((x-a)*dz-(z-b)*dx)/max(math.sqrt(l2),1e-9)
    return bank_at(road,i,t),lateral

def lateral_gravity(bank,heading_delta,profile):
    """Approximate horizontal downhill acceleration along vehicle-right axis."""
    return -9.81*math.sin(bank)*math.cos(bank)*math.cos(heading_delta)*(.45 if profile=='ARCADE' else .75)

def profile(count,sections):
    """Smooth cosine transitions, signed angles, no hard crossfall discontinuities."""
    out=[0.]*count
    for start,end,angle in sections:
        for i in range(start,end+1):
            t=(i-start)/(end-start); w=min(1.,t/.25,(1-t)/.25)
            out[i]=math.radians(angle)*(.5-.5*math.cos(math.pi*w))
    return out
