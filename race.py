"""Ordered directional gate and route validation helpers, independent of Pygame."""
import math

def gate_at(road,i):
    pts=road['points']; p=pts[i]; a=pts[(i-1)%len(pts)] if i or road['loop'] else p
    b=pts[(i+1)%len(pts)] if i+1<len(pts) or road['loop'] else p
    dx,dz=b[0]-a[0],b[2]-a[2]; n=math.hypot(dx,dz) or 1
    return (p[0],p[2],dx/n,dz/n,road['width']/2+1.5)

def crossed_gate(gate,old,new):
    x,z,dx,dz,width=gate
    a=(old[0]-x)*dx+(old[1]-z)*dz; b=(new[0]-x)*dx+(new[1]-z)*dz
    if not a<0<=b or b-a<1e-9: return False
    t=-a/(b-a); px=old[0]+(new[0]-old[0])*t; pz=old[1]+(new[1]-old[1])*t
    return abs(-(px-x)*dz+(pz-z)*dx)<=width

def circuit_gates(road,spacing=105,allowed=None):
    pts=road['points']; indices=[]; dist=0.; last=pts[0]
    for i,p in enumerate(pts[1:],1):
        dist+=math.hypot(p[0]-last[0],p[2]-last[2]); last=p
        # Avoid gates within a loop's reversing horizontal projection or at the ramp lip.
        if dist>=spacing and (allowed(p) if allowed else not (abs(p[0])<8 and (130<p[2]<205 or 360<p[2]<420))) and i<len(pts)-8:
            indices.append(i); dist=0.
    return indices

class FinishProgress:
    """Track signed, locally plausible progress along a single-road course.

    Off-road jumps in the projection do not count. Reversing cancels progress;
    the finish plane must still be crossed in the forward direction.
    """
    def __init__(self, course):
        self.course=course
        self.reset()
    def reset(self, anchor=None):
        self.last=anchor
        self.travel=0.
    def update(self, old, new, near, suspended=False):
        c=self.course
        if suspended or near is None or near[0]!=0 or near[-1]>c.road['width']/2+5:
            self.last=None
            return
        i=near[1]; x,_,z,dx,_,dz,l2,_=c.segs[i]
        t=max(0.,min(1.,((new[0]-x)*dx+(new[1]-z)*dz)/max(1e-9,l2)))
        p=c.dist[i]+t*math.sqrt(l2)
        if self.last is not None:
            delta=p-self.last
            if c.closed: delta=math.remainder(delta,c.length)
            if abs(delta)<=2.5*math.hypot(new[0]-old[0],new[1]-old[1])+1.:
                self.travel+=delta
        self.last=p
    def ready(self, complete, lap):
        required=self.course.finish if lap==1 else self.course.length
        return complete or self.travel>=required*.65


def next_crossed_gate(gates, start, old, new):
    """A missed gate cannot permanently prevent recognition of later gates."""
    for i in range(start,len(gates)):
        if crossed_gate(gates[i],old,new): return i
    return None
