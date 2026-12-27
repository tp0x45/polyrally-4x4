"""Presentation-only menu layout, route overview and roadside signs."""
import math

THEMES = {
    'stunt_circuit': ('STUNT SPEEDWAY III', 'Banked turns / ramps / loops', 'arena'),
    'stunts_arena': ('STUNT PARK III', 'One circuit / jumps / loops', 'arena'),
    'polygon': ('RALLYCROSS', 'Mixed grip / jump / hairpin', 'arena'),
    'mountain': ('WINTER RALLY', 'Snow / hairpins / steep grades', 'snow'),
    'adriatic_gp': ('ADRIATIC COASTAL GP', 'Sea / canal bridge / tunnel / village', 'coast'),
    'lovcen': ('HILL CLIMB', 'Climbing / technical bends', 'mountain'),
    'skadar': ('SKADAR GRAVEL II', 'Gravel crests / mud / village', 'coast'),
    'moraca': ('CANYON RALLY', 'Tunnels / bridge / steep grades', 'canyon'),
    'extreme_trail': ('4X4 TRIAL II', 'Fast links / ford / rock slalom', 'trail'),
}

def menu_layout(w,h,count=16):
    margin=max(24,int(w*.032)); top=91; spec=105; gap=12
    left=min(640,int(w*.49)); panel_h=h-top-spec-gap-margin
    step=(panel_h-20)//count
    rx=margin+left+gap; rw=w-rx-margin; rh=h-top-margin
    map_h=max(112,min(174,int(rh*.30)))
    return dict(margin=margin,top=top,left=left,panel_h=panel_h,step=step,spec=spec,gap=gap,
                garage=(rx,top,rw,rh-map_h-gap),route=(rx,h-margin-map_h,rw,map_h))

def overview(stage,w,h):
    """Project actual authored routes into a fixed-size, north-up menu thumbnail."""
    roads=stage['roads']; allpts=[p for road in roads for p in road['points']]
    loX=min(p[0] for p in allpts); hiX=max(p[0] for p in allpts)
    loZ=min(p[2] for p in allpts); hiZ=max(p[2] for p in allpts)
    scale=min((w-12)/max(1,hiX-loX),(h-12)/max(1,hiZ-loZ))
    def project(p): return (round(w/2+(p[0]-(loX+hiX)/2)*scale),round(h/2-(p[2]-(loZ+hiZ)/2)*scale))
    paths=[([project(p) for p in road['points']],road.get('loop',False)) for road in roads]
    route=stage['routes'][0]; main=roads[0]; length=sum(math.hypot(seg[3],seg[5]) for seg in main['_segments'])
    return paths,project(route['start']),project(route['goal']),length

def turn_signs(stage,limit=6):
    """Sparse advisory chevrons outside the full road corridor, no collision changes."""
    from terrain import road_clearance,height_at
    if stage['id'] not in ('mountain','lovcen','moraca','adriatic_gp','skadar','polygon'): return []
    road=stage['roads'][0]; pts=road['points']; width=road['width']; candidates=[]
    for i in range(8,len(pts)-5):
        a,b,c=pts[i-4],pts[i],pts[i+4]
        u=(b[0]-a[0],b[2]-a[2]); v=(c[0]-b[0],c[2]-b[2]); angle=math.atan2(u[1]*v[0]-u[0]*v[1],u[0]*v[0]+u[1]*v[1])
        if abs(angle)>.40: candidates.append((abs(angle),i,angle))
    result=[]; chosen=[]
    for _,i,angle in sorted(candidates,reverse=True):
        if any(abs(i-j)<18 for j in chosen): continue
        a,b=pts[i-5],pts[i-3]; dx,dz=b[0]-a[0],b[2]-a[2]; length=math.hypot(dx,dz)
        if length<.1: continue
        dx/=length; dz/=length; side=-1 if angle>0 else 1
        x,y,z=a; offset=width/2+3.1; x+=side*dz*offset; z-=side*dx*offset
        if road_clearance(stage,x,z,1.1,.4)<0: continue
        if any((x-p.get('x',p.get('x1',1e6)))**2+(z-p.get('z',p.get('z1',1e6)))**2 < max(3.,p.get('radius',0),p.get('r',0)+1.5)**2 for p in stage['scenery']): continue
        # Place on roadside ground, reject huge discontinuities next to bridges/cliffs.
        ground=height_at(stage,x,z)
        if abs(ground-y)>3: continue
        result.append(dict(type='turn_sign',x=x,y=ground,z=z,h=2.1,w=1.7,dx=dx,dz=dz,direction=1 if angle>0 else -1))
        chosen.append(i)
        if len(result)>=limit: break
    return result

def sign_faces(prop):
    """Three opaque polygons: board, directional arrow and supporting post."""
    x,y,z=prop['x'],prop['y'],prop['z']; dx,dz=prop['dx'],prop['dz']; direction=prop['direction']
    def p(u,v,offset=0): return (x+dz*u-dx*offset,y+v,z-dx*u-dz*offset)
    # u points to the driver's right when facing the approaching sign.
    return [([p(-.05,0),p(.05,0),p(.05,1.5),p(-.05,1.5)],(158,166,169)),
            ([p(-.83,1.15),p(.83,1.15),p(.83,2.05),p(-.83,2.05)],(48,55,59)),
            ([p(direction*u,v,.025) for u,v in [(-.52,1.44),(.02,1.44),(.02,1.30),(.57,1.60),(.02,1.90),(.02,1.76),(-.52,1.76)]],(245,211,112))]
