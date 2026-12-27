"""Mountain corridor geometry and shared painter queue (no SDL dependency).
The coarse terrain is cut at load time along the road and its shoulders.
No per-frame polygon boolean operations or per-pixel depth buffer.
"""
import math
from terrain import CELL, nearest_road, coarse_height_at, river_distance
from render_perf import road_quad

MOUNTAINS = {'mountain','lovcen','moraca'}
SHOULDER = 3.0


def ordinary_near(stage,x,z,near=None):
    near=nearest_road(stage,x,z) if near is None else near
    if not near: return None
    ri,i,*_=near
    if i in stage['roads'][ri].get('_bridge_segments',()): return None
    if stage.get('river') and river_distance(stage,x,z)<stage['river'][2]: return None
    return near


def corridor_height(stage,x,z,raw):
    """Continuous local road bed; never raise river or bridge terrain."""
    near=ordinary_near(stage,x,z)
    if near is None: return raw
    ri,i,y,_,_,d=near; road=stage['roads'][ri]; half=road['width']/2
    if stage.get('banked_road') and road.get('banks'):
        from banking import crossfall
        bank,lat=crossfall(road,i,x,z)
        y+=math.tan(bank)*max(-half,min(half,lat))
    # Ground underneath the visible deck, with a short blend into coarse terrain.
    t=max(0.,min(1.,(d-half)/SHOULDER))
    return (y-.12)*(1-t)+raw*t


def ribbons(stage,deck,edges):
    out=[]
    for a,b,sign in ((deck[0],deck[3],-1),(deck[1],deck[2],1)):
        outer=[]
        for p,e in zip((a,b),edges):
            x,y,z=p; nx,nz=e; length=max(1e-9,math.hypot(nx,nz))
            x+=sign*nx/length*SHOULDER; z+=sign*nz/length*SHOULDER
            outer.append((x,coarse_height_at(stage,x,z)-.12,z))
        out.append((a,b,outer[1],outer[0]))
    return tuple(out)


def area(poly):
    return .5*sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(poly,poly[1:]+poly[:1]))


def split_halfplane(poly,a,b):
    """Split an XZ polygon into left and right pieces (boundary shared)."""
    if not poly:return [],[]
    left=[];right=[]
    def side(p): return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
    prev=poly[-1]; dp=side(prev)
    for p in poly:
        d=side(p)
        if (d>=0)!=(dp>=0):
            t=dp/(dp-d); q=(prev[0]+t*(p[0]-prev[0]),prev[1]+t*(p[1]-prev[1]))
            left.append(q); right.append(q)
        (left if d>=0 else right).append(p)
        prev,dp=p,d
    return left,right


def subtract_convex(poly,cut):
    """Disjoint convex pieces of poly outside CCW convex cut."""
    if area(cut)<0: cut=list(reversed(cut))
    outside=[]; inside=poly
    for a,b in zip(cut,cut[1:]+cut[:1]):
        inside,piece=split_halfplane(inside,a,b)
        if len(piece)>=3 and abs(area(piece))>1e-6: outside.append(piece)
        if len(inside)<3 or abs(area(inside))<1e-6: break
    return outside


def convex_hull(points):
    pts=sorted(set((round(x,7),round(z,7)) for x,z in points))
    def turn(a,b,c): return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    if len(pts)<3: return pts
    def half(seq):
        h=[]
        for p in seq:
            while len(h)>=2 and turn(h[-2],h[-1],p)<=1e-8:h.pop()
            h.append(p)
        return h
    return half(pts)[:-1]+half(reversed(pts))[:-1]


def merge_coplanar(pieces):
    """Merge disjoint convex fragments only if the convex hull adds no area.
    Runs at stage load; preserves the road cut and original triangle plane.
    """
    pieces=[convex_hull(p) for p in pieces]
    pieces=[p for p in pieces if len(p)>=3 and abs(area(p))>1e-6]
    while True:
        found=False
        for i,a in enumerate(pieces):
            for j in range(i+1,len(pieces)):
                b=pieces[j]; h=convex_hull(a+b)
                if len(h)>=3 and abs(abs(area(h))-abs(area(a))-abs(area(b)))<1e-5:
                    pieces[i]=h; pieces.pop(j);found=True;break
            if found:break
        if not found:return pieces


def join_ribbon(stage,face):
    """Sample outer edge at every coarse triangle boundary. The boundary
    follows the clipped terrain exactly even on a non-planar shoulder.
    """
    a,b,outer_b,outer_a=face
    x,z=outer_b[0],outer_b[2]; xx,zz=outer_a[0],outer_a[2]
    ts={0.,1.}
    for start,end in ((x,xx),(z,zz),(x+z,xx+zz)):
        if abs(end-start)<1e-9:continue
        lo,hi=sorted((start,end))
        for k in range(math.floor(lo/CELL)+1,math.ceil(hi/CELL)):
            t=(k*CELL-start)/(end-start)
            if 1e-7<t<1.-1e-7:ts.add(round(t,8))
    edge=[]
    for t in sorted(ts):
        px=x+(xx-x)*t;pz=z+(zz-z)*t
        edge.append((px,coarse_height_at(stage,px,pz)-.12,pz))
    return (a,b,*edge)


def prepare_corridor(stage):
    """Index strip quads by cell, subtract each from original ground triangles.
    Only actual intersecting cells are stored. Heights of the remaining pieces
    are the original coarse triangle plane. The renderer uses the same ribbons.
    """
    cuts={}; shoulder_cache={}
    for ri,road in enumerate(stage['roads']):
        pts=road['points']; edges=road['_edges']
        for i in range(len(road['_segments'])):
            if i in road.get('_bridge_segments',()): continue
            j=(i+1)%len(pts)
            banks=road.get('banks'); deck=road_quad(pts[i],pts[j],edges[i],edges[j],banks[i] if banks else 0.,banks[j] if banks else 0.); sh=ribbons(stage,deck,(edges[i],edges[j]))
            shoulder_cache[ri,i]=tuple(join_ribbon(stage,f) for f in sh)
            # Expanded strip polygon has the same outer corners as the ribbons.
            outer=[sh[0][3],sh[1][3],sh[1][2],sh[0][2]]
            cut=[(p[0],p[2]) for p in outer]
            for a in range(math.floor(min(p[0] for p in cut)/CELL),math.floor(max(p[0] for p in cut)/CELL)+1):
                for b in range(math.floor(min(p[1] for p in cut)/CELL),math.floor(max(p[1] for p in cut)/CELL)+1):
                    cuts.setdefault((a,b),[]).append(cut)
    result={}
    for (i,j),polys in cuts.items():
        a=(i*CELL,j*CELL);b=((i+1)*CELL,j*CELL);c=(i*CELL,(j+1)*CELL);d=((i+1)*CELL,(j+1)*CELL)
        cell=[]; changed=False
        for tint,tri in enumerate(((a,b,c),(d,c,b))):
            pieces=[list(tri)]
            for cut in polys:
                # Bounding boxes avoid fragmentation by nonintersecting cuts.
                next_pieces=[]
                for piece in pieces:
                    remaining=subtract_convex(piece,cut)
                    remaining_area=sum(abs(area(v)) for v in remaining)
                    if remaining_area>=abs(area(piece))-1e-5: next_pieces.append(piece)
                    else: changed=True; next_pieces.extend(remaining)
                pieces=next_pieces
            for p in merge_coplanar(pieces):
                cell.append((tuple((x,coarse_height_at(stage,x,z)-.12,z) for x,z in p),tint))
        if changed: result[i,j]=tuple(cell)
    stage['_corridor_cells']=result; stage['_corridor_shoulders']=shoulder_cache


class ScenePainter:
    """Stable far-to-near queue. Each road segment keeps its markings together.
    Other stages bypass it; the renderer passes explicit camera-space depth.
    Not a Z-buffer: intersecting faces can still be ambiguous.
    """
    def __init__(self,draw,enabled):
        self.draw=draw; self.enabled=enabled; self.depth=0.; self.commands=[]
        if not enabled:
            self.polygon=draw.polygon; self.line=draw.line
    def polygon(self,*args):
        if self.enabled:self.commands.append((self.depth,self.draw.polygon,args))
        else:self.draw.polygon(*args)
    def line(self,*args):
        if self.enabled:self.commands.append((self.depth,self.draw.line,args))
        else:self.draw.line(*args)
    def flush(self):
        self.commands.sort(key=lambda p:p[0],reverse=True)
        for _,fn,args in self.commands:fn(*args)
        self.commands.clear()
