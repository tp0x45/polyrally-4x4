"""World diagnostics and recovery; deliberately independent of Pygame."""
import math
from collections import deque
from terrain import nearest_road, road_info, height_at, CELL
from stunts import ramp_contains, stunt_local

MOUNTAIN_STAGES = {'mountain', 'lovcen', 'moraca', 'adriatic_gp'}


def shoulder_faces(stage, deck, edges):
    """Narrow ribbons join the road edge to the *existing* physical heightfield.
    Ordinary roads only. Do not change the physical terrain or road centerline.
    """
    out=[]
    for a,b,sign in ((deck[0],deck[3],-1),(deck[1],deck[2],1)):
        outer=[]
        for p,e in zip((a,b),edges):
            x,y,z=p; nx,nz=e; length=max(1e-9,math.hypot(nx,nz))
            width=max(1.8,min(4.,length*.35))
            x+=sign*nx/length*width; z+=sign*nz/length*width
            outer.append((x,height_at(stage,x,z)-.08,z))
        # One ribbon per side; don't cover the deck itself.
        out.append((a,b,outer[1],outer[0]))
    return tuple(out)


def ordinary_road_visible(distance2, radius, terrain_radius):
    """Keep complete ordinary road segments inside the drawn ground envelope.
    Structural decks are exempt at the call site. Radius is conservative.
    """
    return distance2 <= max(0.,terrain_radius-radius-CELL)**2


def collider_outlines(stage):
    for x,z,r,y,h in stage.get('solids',()):
        yield tuple((x+r*math.cos(i*math.tau/12),y+.15,z+r*math.sin(i*math.tau/12)) for i in range(12))
    for x,z,w,d,y,h in stage.get('box_solids',()):
        yield ((x-w,y+.15,z-d),(x+w,y+.15,z-d),(x+w,y+.15,z+d),(x-w,y+.15,z+d))


def safe_pose(stage, x,y,z, yaw, vy=0., airborne=False):
    """Save only a grounded, interior road pose away from stunt/water hazards."""
    if airborne or abs(vy)>.5 or not all(map(math.isfinite,(x,y,z,yaw))): return None
    near=nearest_road(stage,x,z)
    if near is None: return None
    ri,i,_,_,heading,d=near
    if d>stage['roads'][ri]['width']/2-1.5: return None
    floor,_,surf,_,_,outside,_=road_info(stage,x,z)
    if outside or surf=='water' or abs(y-floor)>.2: return None
    for rp in stage.get('ramps',()):
        lx,lz=stunt_local(rp,x,z)
        if abs(lx-rp['x'])<rp['width']/2+3 and rp['z_start']-10<lz<rp['z_end']+15: return None
    for lp in stage.get('loops',()):
        if math.hypot(x-lp['x'],z-lp['z'])<lp['radius']+25: return None
    for px,pz,r,py,h in stage.get('solids',()):
        if py-1<=floor<=py+h and math.hypot(x-px,z-pz)<r+2.5: return None
    for px,pz,w,d,py,h in stage.get('box_solids',()):
        if py-1<=floor<=py+h and abs(x-px)<w+2.5 and abs(z-pz)<d+2.5: return None
    return (x,floor,z,heading)


class Recovery:
    """Recent safe poses, sampled at 4 Hz. No checkpoint/lap state is stored."""
    def __init__(self, spawn):
        self.spawn=tuple(spawn); self.anchors=deque(maxlen=32)
        self.sample_time=.25; self.lost_time=0.; self.count=0; self.lost=False

    def observe(self,stage,pose,vy,airborne,dt,free=False):
        if not all(map(math.isfinite,(*pose,vy))): return True
        x,y,z,yaw=pose
        if y < -500. or abs(x)>20000 or abs(z)>20000: return True
        self.sample_time+=dt
        # Both proximity and safe anchor are sampled at 4 Hz, not every tick.
        if self.sample_time>=.25:
            self.sample_time=0.
            near=nearest_road(stage,x,z)
            self.lost=(near is None or near[-1]>(85 if free else 45))
            anchor=safe_pose(stage,*pose,vy,airborne)
            if anchor is not None and (not self.anchors or math.hypot(x-self.anchors[-1][0],z-self.anchors[-1][2])>3):
                self.anchors.append(anchor)
        self.lost_time=self.lost_time+dt if self.lost else 0.
        return not airborne and self.lost_time>=2.

    def recover(self, rivals=()):
        # Avoid placing a car directly on another car. If all poses are blocked,
        # keep the request pending rather than teleport into traffic.
        for anchor in (*reversed(self.anchors),self.spawn):
            if all(math.hypot(anchor[0]-p[0],anchor[2]-p[2])>5 or abs(anchor[1]-p[1])>2 for p in rivals):
                self.count+=1; self.lost_time=0.; self.sample_time=0.; self.lost=False
                while self.anchors and self.anchors[-1]!=anchor: self.anchors.pop()
                return anchor
        return None


def terrain_occludes(stage, camera, bound, ground_radius):
    """Conservative whole-sphere rejection behind a coarse terrain ridge.

    For a fixed ray fraction t, all rays to points inside the bounding sphere
    pass through a sphere of radius t*r. If *all* terrain grid vertices of
    intersecting cells are higher than its upper bound, the piecewise linear
    ground obscures it. Read only the already cached heightfield; uncertainty
    retains the prop. No per-pixel depth or new terrain sampling.
    """
    if bound is None: return False
    (x,y,z),r=bound; cx,cy,cz=camera
    dist=math.hypot(x-cx,z-cz)
    if r>12 or dist<25 or dist+r>ground_radius-2*CELL: return False
    cache=stage['_heights']
    for t in (.55,.8):
        xx,zz=cx+(x-cx)*t,cz+(z-cz)*t; rr=r*t
        top=cy+(y-cy)*t+rr+.75
        i0,i1=math.floor((xx-rr)/CELL),math.floor((xx+rr)/CELL)+1
        j0,j1=math.floor((zz-rr)/CELL),math.floor((zz+rr)/CELL)+1
        if any((i,j) in stage.get('_corridor_cells',{}) for i in range(i0,i1) for j in range(j0,j1)):
            continue
        if all(cache.get((i,j),-math.inf)>top for i in range(i0,i1+1) for j in range(j0,j1+1)):
            return True
    return False
