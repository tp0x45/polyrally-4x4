"""Presentation-only interpolation, conservative visibility and bounded caches."""
import math
from collections import OrderedDict, deque


def blend_pose(a,b,t):
    """XYZ, yaw/pitch/roll, steer and wheel angle. Snap discontinuities."""
    if a is None or math.dist(a[:3],b[:3])>8: return b
    t=max(0.,min(1.,t))
    return tuple(x+((math.remainder(y-x,math.tau)) if 3<=i<=5 else y-x)*t
                 for i,(x,y) in enumerate(zip(a,b)))


def blend_rivals(a,b,t):
    if len(a)!=len(b): return b
    return tuple((q[0],*blend_pose(p[1:9],q[1:9],t),*q[9:]) if p[0]==q[0] and p[-1]==q[-1] else q for p,q in zip(a,b))


def sphere_visible(p,r,fov,cx,cy,bottom):
    """Conservative camera-space sphere vs five frustum planes, incl. near."""
    x,y,z=p
    if z+r<.55: return False
    hx=cx/fov; top=cy/fov; down=bottom/fov
    return (abs(x)<=z*hx+r*math.hypot(1,hx) and
            y<=z*top+r*math.hypot(1,top) and
            -y<=z*down+r*math.hypot(1,down))


def prop_bounds(prop):
    typ=prop['type']
    if typ in ('structure','gate','bridge_pylon'): return None # complex structures retain original path
    x,y,z=prop.get('x',0),prop.get('y',0),prop.get('z',0)
    h=prop.get('h',1.5)
    w=max(prop.get('r',0),prop.get('w',0)/2,prop.get('d',0)/2,3 if typ=='palm' else 1.)
    return (x,y+h/2,z),math.sqrt(2*w*w+(h/2)**2)+.5


def lod_level(projected_width,high,previous=None):
    """Pixel-size LOD with hysteresis; 0 full, 1 simplified, 2 distant."""
    upper=125 if high else 165; lower=28 if high else 40
    if previous==0 and projected_width>=upper*.85: return 0
    if previous==2 and projected_width<=lower*1.15: return 2
    if previous==1 and lower*.85<=projected_width<=upper*1.15: return 1
    return 0 if projected_width>=upper else 1 if projected_width>=lower else 2


class TextCache:
    def __init__(self,pg,limit=192): self.pg=pg; self.limit=limit; self.items=OrderedDict()
    def render(self,font,text,color,width=None):
        key=(id(font),text,color,width)
        if key in self.items:
            self.items.move_to_end(key); return self.items[key]
        s=font.render(text,True,color)
        if width and s.get_width()>width: s=self.pg.transform.smoothscale(s,(width,s.get_height()))
        self.items[key]=s
        if len(self.items)>self.limit: self.items.popitem(last=False)
        return s


class FrameMonitor:
    def __init__(self): self.frames=deque(maxlen=180); self.parts={}; self.last=None; self.summary=(0,0,0); self.tail=(0,0,0,0); self.count=0
    def reset(self): self.frames.clear(); self.last=None; self.parts={}; self.summary=(0,0,0); self.tail=(0,0,0,0); self.count=0
    def begin(self,now):
        if self.last is not None: self.frames.append((now-self.last)*1000)
        self.last=now; self.count+=1
        if self.frames and (self.count%15==0 or not self.summary[0]):
            a=sorted(self.frames); n=len(a); worst=max(1,math.ceil(n*.01))
            self.summary=(sum(a)/n,a[math.ceil(n*.95)-1],1000/(sum(a[-worst:])/worst) if a[-1]>0 else 0.)
            self.tail=(a[math.ceil(n*.99)-1],a[-1],sum(v>25 for v in a),sum(v>33.333 for v in a))
    def finish(self,parts): self.parts=parts


def road_quad(a,b,e1,e2,bank1=0.,bank2=0.,water_level=None):
    """Immutable deck vertices; matches prior on-the-fly bank and ford math."""
    x1,y1,z1=a; x2,y2,z2=b; nx,nz=e1; nx2,nz2=e2
    if water_level is not None: y1=y2=water_level
    dy1=math.tan(bank1)*math.hypot(nx,nz); dy2=math.tan(bank2)*math.hypot(nx2,nz2)
    return ((x1-nx,y1+dy1+.04,z1-nz),(x1+nx,y1-dy1+.04,z1+nz),
            (x2+nx2,y2-dy2+.04,z2+nz2),(x2-nx2,y2+dy2+.04,z2-nz2))


class ProjectionCache:
    """One camera/frame only. Shared road vertices have identical projections."""
    def __init__(self,project): self.project=project; self.points={}; self.hits=0
    def __call__(self,p):
        try:
            q=self.points[p]
        except KeyError:
            q=self.points[p]=self.project(p)
        else:
            self.hits+=1
        return q


def mesh_bound(prop):
    """Enclosing sphere for every selectable static structural face."""
    points=[v for key in ('faces','faces_far','bridge_piers','bridge_shell')
            for face,_ in prop.get(key,()) for v in face]
    if not points:return None
    center=tuple((min(p[i] for p in points)+max(p[i] for p in points))*.5 for i in range(3))
    return center,max(math.dist(center,p) for p in points)+.5


def prepared_spruce(prop):
    """Same world-space pyramid as v0.11.8; cache vertices and face planes."""
    x,y,z,h,r=(prop[k] for k in ('x','y','z','h','r'))
    base=[(x+r*math.cos(k*math.tau/4),y+h*.22,z+r*math.sin(k*math.tau/4)) for k in range(4)]
    apex=(x,y+h,z); faces=[]
    for k in range(4):
        a,b,c=base[k],apex,base[(k+1)%4]
        ux,uy,uz=(b[i]-a[i] for i in range(3)); vx,vy,vz=(c[i]-a[i] for i in range(3))
        nx,ny,nz=uy*vz-uz*vy,uz*vx-ux*vz,ux*vy-uy*vx
        faces.append(((a,b,c),(nx,ny,nz,-(nx*a[0]+ny*a[1]+nz*a[2])),k in (0,3)))
    return tuple(faces)


def face_facing(plane,camera):
    a,b,c,d=plane; x,y,z=camera
    return a*x+b*y+c*z+d>0.
