"""Cached, triangulated height field with road-aware shoulders (metres)."""
import math

CELL = 16.0
BUCKET = 64.0

def prepare_ground(stage):
    buckets = {}
    for ri, road in enumerate(stage['roads']):
        for i, seg in enumerate(road['_segments']):
            x,y,z,dx,dy,dz,l2,pitch = seg
            margin=road['width']/2+55
            for a in range(math.floor((min(x,x+dx)-margin)/BUCKET),math.floor((max(x,x+dx)+margin)/BUCKET)+1):
                for b in range(math.floor((min(z,z+dz)-margin)/BUCKET),math.floor((max(z,z+dz)+margin)/BUCKET)+1):
                    buckets.setdefault((a,b),[]).append((ri,i,seg))
    stage['_road_buckets']=buckets
    stage['_heights']={}
    for prop in stage['scenery']:
        if 'x' in prop and 'z' in prop:
            prop['y']=height_at(stage,prop['x'],prop['z'])

def nearest_road(stage,x,z):
    entries=stage['_road_buckets'].get((math.floor(x/BUCKET),math.floor(z/BUCKET)),())
    best=None; d2best=float('inf')
    for ri,i,(a,y,b,dx,dy,dz,l2,pitch) in entries:
        if l2<1e-8: continue
        t=max(0.,min(1.,((x-a)*dx+(z-b)*dz)/l2))
        d2=(x-a-dx*t)**2+(z-b-dz*t)**2
        if d2<d2best:
            d2best=d2; best=(ri,i,y+dy*t,pitch,math.atan2(dx,dz),math.sqrt(d2))
    return best

def river_distance(stage,x,z):
    center,amp,width=stage['river']
    return abs(x-center-amp*math.sin((z-2000)*.003))


def coast_water(stage,x,z):
    shore=stage.get('coast_shore')
    if not shore: return stage.get('sea_side')=='west' and x<-80
    for (a,xa),(b,xb) in zip(shore,shore[1:]):
        if a<=z<=b: return x < xa+(xb-xa)*(z-a)/(b-a)
    return x < (shore[0][1] if z<shore[0][0] else shore[-1][1])


def vertex(stage,i,j):
    cache=stage['_heights']; key=(i,j)
    if key in cache: return cache[key]
    if len(cache)>40000: cache.clear()
    x,z=i*CELL,j*CELL
    amp=stage.get('terrain_amp',8.)
    base=stage.get('terrain_x_grade',0.)*x+stage.get('terrain_z_grade',0.)*z
    if coast_water(stage,x,z): base=-1.5; amp=0
    h=base+amp*(.54*math.sin(x*.024)*math.cos(z*.019)+.28*math.cos(x*.047+z*.024)+.18*math.sin(z*.069))
    zone=stage.get('water_zone')
    if zone and ((x-zone[0])/zone[2])**2+((z-zone[1])/zone[3])**2<1: h=-.8
    if stage.get('river'):
        rd=river_distance(stage,x,z)
        h=1.+max(0.,min(1.,(rd-45)/110))**1.3*(70.+h)
    near=nearest_road(stage,x,z)
    if near:
        ri,_,road_y,_,_,d=near
        half=stage['roads'][ri]['width']/2
        t=max(0.,min(1.,(d-half-12)/40)); t=t*t*(3-2*t)
        h=road_y*(1-t)+h*t
    channel=stage.get('bridge_channel')
    if channel:
        cx,cz,rx,rz=channel
        if abs(x-cx)<rx and abs(z-cz)<rz:
            # A carved, shallow canal, independent of the raised road deck.
            h=min(h,-2.2)
    if stage.get('river') and river_distance(stage,x,z)<stage['river'][2]: h=-1.2
    if coast_water(stage,x,z): h=min(h,-1.2)
    cache[key]=h
    return h

def coarse_height_at(stage,x,z):
    i,j=math.floor(x/CELL),math.floor(z/CELL)
    u,v=x/CELL-i,z/CELL-j
    a,b,c,d=vertex(stage,i,j),vertex(stage,i+1,j),vertex(stage,i,j+1),vertex(stage,i+1,j+1)
    return a+(b-a)*u+(c-a)*v if u+v<=1 else d+(c-d)*(1-u)+(b-d)*(1-v)

def height_at(stage,x,z):
    raw=coarse_height_at(stage,x,z)
    if stage.get('mountain_corridor'):
        from mountain_world import corridor_height
        return corridor_height(stage,x,z,raw)
    return raw


def road_info(stage,x,z):
    near=nearest_road(stage,x,z)
    if near:
        ri,i,y,pitch,yaw,d=near; road=stage['roads'][ri]
        if d <= road['width']/2+.6:
            surfaces=road.get('seg_surfaces',[])
            surf=surfaces[i] if i<len(surfaces) else stage['default_surface']
            roll=0.; mz=stage.get('mogul_zone')
            if road.get('banks'):
                a,_,b,dx,_,dz,l2,_=road['_segments'][i]
                t=max(0.,min(1.,((x-a)*dx+(z-b)*dz)/max(l2,1e-9)))
                bank=road['banks']; roll=bank[i]+(bank[(i+1)%len(bank)]-bank[i])*t
                lateral=((x-a)*dz-(z-b)*dx)/max(math.sqrt(l2),1e-9)
                if stage.get('banked_road'): lateral=max(-road['width']/2,min(road['width']/2,lateral))
                y+=math.tan(roll)*lateral
            if ri==0 and mz and mz[0]<=i<=mz[1]:
                roll=.14*math.sin(i*1.4); y+=.35*abs(math.sin(i*1.4))
            return y,i,surf,pitch,roll,False,yaw
    h=height_at(stage,x,z)
    dx=(height_at(stage,x+1,z)-height_at(stage,x-1,z))/2
    dz=(height_at(stage,x,z+1)-height_at(stage,x,z-1))/2
    yaw=math.atan2(dx,dz); pitch=math.atan(math.hypot(dx,dz))
    surf=stage.get('offroad_surface','snow' if stage['default_surface']=='snow' else 'gravel')
    for poly in stage.get('_mud_polygons',[]):
        if inside_polygon(poly,x,z): surf='mud'
    return h,near[1] if near else 0,surf,pitch,0.,True,yaw

def collide(stage,x,z,old_x,old_z,y,vx,vz,radius=.85):
    """Simple solid obstacle contact, no rigid-body simulation."""
    hit=False
    for prop in stage.get('solids',[]):
        px,pz,r,py,h=prop
        if not py-.3<=y<=py+h: continue
        dx,dz=x-px,z-pz; d=math.hypot(dx,dz); limit=r+radius
        if d<limit:
            if d<1e-6: dx,dz=old_x-px,old_z-pz; d=math.hypot(dx,dz)
            nx,nz=(dx/d,dz/d) if d>1e-6 else (1.,0.)
            x,z=px+nx*limit,pz+nz*limit
            inward=min(0.,vx*nx+vz*nz)
            vx,vz=(vx-1.18*inward*nx)*.72,(vz-1.18*inward*nz)*.72
            hit=True
    for px,pz,w,d,py,h in stage.get('box_solids',()):
        if not py-.3<=y<=py+h: continue
        dx,dz=x-px,z-pz
        qx=max(-w,min(w,dx)); qz=max(-d,min(d,dz))
        nx,nz=dx-qx,dz-qz; dist=math.hypot(nx,nz)
        if dist>=radius: continue
        if dist>1e-8:
            nx,nz=nx/dist,nz/dist; push=radius-dist
        elif w-abs(dx)<d-abs(dz):
            nx,nz=math.copysign(1.,dx),0.; push=w-abs(dx)+radius
        else:
            nx,nz=0.,math.copysign(1.,dz); push=d-abs(dz)+radius
        x+=nx*push; z+=nz*push
        inward=min(0.,vx*nx+vz*nz)
        vx,vz=(vx-1.18*inward*nx)*.72,(vz-1.18*inward*nz)*.72
        hit=True
    return x,z,vx,vz,hit


def mud_polygon(x,z,r):
    return [(x+r*math.cos(i*math.tau/24),z+r*math.sin(i*math.tau/24)) for i in range(24)]


def inside_polygon(poly,x,z):
    return all((b[0]-a[0])*(z-a[1])-(b[1]-a[1])*(x-a[0])>=-1e-8 for a,b in zip(poly,poly[1:]+poly[:1]))


def _clip_convex(subject, polygon):
    for a,b in zip(polygon,polygon[1:]+polygon[:1]):
        if not subject: break
        output=[]
        def side(p): return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
        prev=subject[-1]; dp=side(prev)
        for p in subject:
            d=side(p)
            if (dp>=0)!=(d>=0):
                t=dp/(dp-d); output.append((prev[0]+(p[0]-prev[0])*t,prev[1]+(p[1]-prev[1])*t))
            if d>=0: output.append(p)
            prev,dp=p,d
        subject=output
    return subject


def prepare_surface_patches(stage):
    stage['_mud_polygons']=[mud_polygon(*zone) for zone in stage.get('mud_zones',[])]
    patches=[]
    for poly,(x,z,r) in zip(stage['_mud_polygons'],stage.get('mud_zones',[])):
        for i in range(math.floor((x-r)/CELL),math.floor((x+r)/CELL)+1):
            for j in range(math.floor((z-r)/CELL),math.floor((z+r)/CELL)+1):
                a=(i*CELL,j*CELL); b=((i+1)*CELL,j*CELL); c=(i*CELL,(j+1)*CELL); d=((i+1)*CELL,(j+1)*CELL)
                for tri in ((a,b,c),(d,c,b)):
                    clipped=_clip_convex(list(tri),poly)
                    if len(clipped)>=3: patches.append([(px,height_at(stage,px,pz)-.075,pz) for px,pz in clipped])
    stage['_mud_patches']=patches

# Conservative enclosing circle around non-driveable scenery. Intentional gates,
# markers, cones, bridges, rails and tunnels are not ordinary roadside obstacles.
def prop_radius(prop):
    if prop.get('trail_obstacle'): return None
    typ=prop['type']
    if typ in ('barn','chalet','villa','apartment','campus_building','lighthouse'):
        return math.hypot(prop.get('w',4.5),prop.get('d',4.5))/2
    if typ in ('rock','spruce','pine','palm'): return prop.get('r',2.)
    if typ=='structure' and prop.get('clearance_radius') is not None: return prop['clearance_radius']
    return None

def road_clearance(stage,x,z,radius,margin=1.5):
    """Minimum gap to every road corridor; exact segment distance, load-time only."""
    gap=float('inf')
    for road in stage['roads']:
        for a,_,b,dx,_,dz,l2,_ in road['_segments']:
            t=max(0.,min(1.,((x-a)*dx+(z-b)*dz)/max(1e-9,l2)))
            gap=min(gap,math.hypot(x-a-dx*t,z-b-dz*t)-road['width']/2-radius-margin)
    return gap

def validate_scenery(stage):
    # Preserve authored obstacle courses (cones, gates, structures) and remove
    # only accidental intrusion by passive scenery. No runtime scan needed.
    kept=[]; removed=[]
    for prop in stage['scenery']:
        r=prop_radius(prop)
        if r is not None and road_clearance(stage,prop['x'],prop['z'],r,3.2 if stage.get('mountain_corridor') else 1.5)<0:
            removed.append(prop)
        else: kept.append(prop)
    stage['scenery']=kept; stage['_clearance_removed']=removed
