"""Presentation-only distant scenery checks; never modifies world or collisions."""
import math

# Ordinary small grounded scenery, not navigation gates, bridges or stunts.
GROUNDED_TYPES=frozenset(('spruce','pine','palm','rock','cone','barn','chalet','apartment','villa'))


def supported_prop(prop, bound, camera, ground_radius):
    """Keep props overlapping the ground draw envelope; reject wholly beyond it.

    A small margin covers the last drawn cell's corners. Large structural
    landmarks and navigational objects deliberately keep their original range.
    This is a visual LOD policy, not a collision or frustum calculation.
    """
    if prop['type'] not in GROUNDED_TYPES or bound is None: return True
    (x,_,z),r=bound
    return (x-camera[0])**2+(z-camera[2])**2 <= (ground_radius+12.+r)**2


class RoadOccluders:
    """Conservative complete-sphere rejection behind an opaque road quad.

    Both the entire camera-space bounding cube and every road vertex must be
    in front of the near plane. A farther sphere is hidden only if the cube's
    projected rectangle lies strictly inside one convex quad whose farthest
    vertex is nearer than the sphere. Partial intersections are retained.
    Used only for distant small grounded props in solid mode.
    """
    def __init__(self,fov,cx,cy):
        self.fov=fov; self.cx=cx; self.cy=cy; self._quads=[]; self._pending=[]
    def add(self,vertices):
        if len(vertices)!=4 or min(v[2] for v in vertices)<=.55: return
        self._pending.append(tuple(vertices))
    @property
    def quads(self):
        # Defer projection/edge equations until a sufficiently distant, small
        # prop actually asks about visibility. A frame with no candidates
        # performs no screen-space quad preparation.
        for vertices in self._pending: self._prepare(vertices)
        self._pending.clear()
        return self._quads
    def _prepare(self,vertices):
        p=[(self.cx+x*self.fov/z,self.cy-y*self.fov/z) for x,y,z in vertices]
        edges=[]; signs=[]
        for i,(x,y) in enumerate(p):
            a,b=p[(i+1)%4]; c,d=p[(i+2)%4]; dx,dy=a-x,b-y
            signs.append(dx*(d-b)-dy*(c-a)); edges.append((x,y,dx,dy))
        if not (all(q>1e-6 for q in signs) or all(q< -1e-6 for q in signs)): return
        sign=1 if signs[0]>0 else -1
        self._quads.append((max(v[2] for v in vertices),min(x for x,y in p),max(x for x,y in p),min(y for x,y in p),max(y for x,y in p),tuple((sign*-dy,sign*dx,sign*(dy*x-dx*y)) for x,y,dx,dy in edges)))
    def hides(self,center,r):
        x,y,z=center
        if z-r<55 or r<=0 or r>12: return False
        z0,z1=z-r,z+r; f=self.fov
        xs=[self.cx+a*f/b for a in (x-r,x+r) for b in (z0,z1)]
        ys=[self.cy-a*f/b for a in (y-r,y+r) for b in (z0,z1)]
        l,u,t,b=min(xs),max(xs),min(ys),max(ys)
        for far,ql,qu,qt,qb,edges in self.quads:
            if far+.05>=z0 or l<ql or u>qu or t<qt or b>qb: continue
            if all(a*(l if a>=0 else u)+c*(t if c>=0 else b)+d>1e-5 for a,c,d in edges): return True
        return False
