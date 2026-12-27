"""v0.12.6 fictional coastal circuit and load-time roadside landmark groups.
No runtime dependencies, extra roads or new vehicle physics.
"""
import math
from race import gate_at
from terrain import road_clearance, prop_radius, coast_water
from scenery import tunnel, bridge


def adriatic_gp():
    from rally_redesign import _stage
    # Four equal-elevation points protect each structure's straight approach.
    ctrl=[(0,3,0),(0,3,160),(0,3,330),(0,3,480),(0,5,610),
          (95,8,760),(160,8,760),(250,8,760),(340,8,760),(415,8,760),
          (520,12,620),(520,12,490),(520,12,420),(520,12,280),(520,12,140),
          (520,8,35),(440,5,-115),(310,3,-205),(170,3,-205),(65,3,-190),(0,3,-110)]
    notes=[(8,'PROMENADE / FAST STRAIGHT'),(58,'COASTAL BEND / BRAKE'),(98,'CANAL BRIDGE / STAY ON ROAD'),(150,'RIDGE / RIGHT AHEAD'),(191,'TUNNEL / KEEP STRAIGHT'),(233,'DESCENT / BRAKE EARLY'),(272,'VILLAGE / TECHNICAL BENDS'),(314,'FINAL CORNER / FINISH')]
    s=_stage('adriatic_gp','ADRIATIC COASTAL GP',ctrl,12.,True,[(0,'asphalt'),(16,'gravel'),(18,'asphalt')],notes,'coast',7.)
    s.update(route_revision='0126',sea_side='west',mountain_corridor=True,offroad_surface='gravel',bridge_channel=(250.,760.,32.,65.),coast_shore=[(-300,-70),(-100,-50),(160,-38),(350,-45),(550,-65),(790,-80),(900,-75)])
    # Use curated, separated landmark groups, not random rows of apartments.
    s['scenery']=[]
    s['scenery'] += [bridge(250,760,8,84,12.,10.),tunnel(520,350,12,13.6,80)]
    # Tunnel wall contact circles outside the paved opening, same strategy as Speedway.
    s['extra_solids']=[(520+side*7.35,z,.65,12.,6.6) for side in (-1,1) for z in range(310,391,2)]
    s['routes'][0].update(name='Adriatic Coastal GP',medals=(88.,110.,145.))
    return s


# Each entry: point index, side of road, offset, landmark type, dimensions.
# These are thematic groups, not new intersections or mandatory obstacles.
GROUPS={
 'adriatic_gp':[(7,1,27,'villa'),(13,1,33,'villa'),(20,-1,24,'palm'),(27,-1,24,'palm'),(34,-1,24,'palm'),(41,-1,24,'palm'),(48,-1,24,'palm'),(55,-1,26,'lighthouse'),(65,1,27,'rock'),(75,1,24,'rock'),(96,1,35,'villa'),(145,-1,31,'rock'),(157,1,30,'rock'),(177,1,29,'rock'),(224,1,24,'rock'),(242,1,26,'villa'),(255,-1,30,'villa'),(265,-1,34,'villa'),(276,1,30,'villa'),(285,1,30,'villa'),(295,-1,30,'villa'),(310,1,25,'palm'),(321,1,25,'palm')],
 'polygon':[(4,1,29,'barn'),(12,1,31,'barn'),(29,-1,22,'rock'),(70,1,25,'rock'),(85,1,25,'rock'),(125,-1,31,'barn'),(167,1,26,'spruce'),(181,1,26,'spruce')],
 'mountain':[(15,1,31,'chalet'),(24,1,35,'chalet'),(35,1,33,'chalet'),(60,-1,31,'rock'),(78,-1,30,'rock'),(115,1,32,'chalet'),(128,1,32,'chalet'),(188,-1,31,'rock'),(205,1,30,'chalet')],
 'lovcen':[(8,1,31,'villa'),(18,1,32,'villa'),(45,-1,27,'rock'),(63,1,28,'rock'),(79,-1,30,'villa'),(116,1,29,'rock'),(148,-1,31,'villa'),(166,1,30,'villa')],
 'skadar':[(18,1,27,'barn'),(43,1,25,'villa'),(52,1,33,'villa'),(62,1,32,'villa'),(75,-1,25,'palm'),(91,-1,29,'palm'),(126,1,30,'rock'),(164,-1,30,'villa'),(178,-1,32,'villa'),(195,1,29,'barn')],
 'moraca':[(12,1,29,'rock'),(45,-1,30,'rock'),(79,-1,32,'rock'),(95,1,31,'villa'),(152,-1,30,'rock'),(226,1,29,'villa'),(255,1,31,'rock')],
 'extreme_trail':[(12,1,29,'barn'),(71,-1,26,'rock'),(101,1,30,'rock'),(144,1,30,'chalet'),(202,1,32,'chalet')],
}
NOTES={
 'polygon':[(6,'SERVICE PADDOCK / GRAVEL AHEAD'),(158,'OPEN RETURN / BUILD SPEED')],
 'mountain':[(22,'ALPINE VILLAGE / SNOW AHEAD'),(190,'SEDLO SUMMIT / FINAL CLIMB')],
 'lovcen':[(14,'STONE VILLAGE / BRAKE EARLY'),(145,'SUMMIT APPROACH / OPEN ROAD')],
 'skadar':[(52,'LAKESIDE VILLAGE'),(175,'VILLAGE / ASPHALT')],
 'moraca':[(40,'CANYON WALLS / KEEP TO ROAD'),(232,'EAST BANK / MOUNTAIN SECTOR')],
 'extreme_trail':[(12,'TRAIL BASE / FORD AHEAD'),(202,'FINAL RIDGE / ROCK SLALOM')],
}


def add_landmarks(stage):
    """Bounded, deterministic groups with full-road and existing-prop clearance.
    Leave road/route/stunts and prior props untouched. Called after prepare_road.
    """
    key=stage['id']; entries=GROUPS.get(key,()); road=stage['roads'][0]; pts=road['points']; accepted=[]
    for idx,side,offset,typ in entries:
        if idx>=len(pts)-1: continue
        x,y,z=pts[idx]; _,_,dx,dz,_=gate_at(road,idx)
        p=dict(type=typ,x=x+side*dz*offset,z=z-side*dx*offset,y=y,landmark=True)
        if typ in ('villa','barn','chalet','lighthouse'):
            w,d,h={'villa':(10.,9.,5.5),'barn':(15.,12.,6.),'chalet':(11.,10.,7.),'lighthouse':(5.,5.,17.)}[typ];p.update(w=w,d=d,h=h)
        else:p.update(r=2.4 if typ=='rock' else 1.9,h=5.0 if typ=='rock' else 8.0)
        r=prop_radius(p); a,b=p['x'],p['z']
        if road_clearance(stage,a,b,r,margin=7.)<0: continue
        # Check footprint against shoreline/lake, not just the centre.
        zone=stage.get('water_zone'); channel=stage.get('bridge_channel')
        samples=[(a,b)]+[(a+r*math.cos(k*math.tau/8),b+r*math.sin(k*math.tau/8)) for k in range(8)]
        if any(coast_water(stage,u,v) or (zone and ((u-zone[0])/zone[2])**2+((v-zone[1])/zone[3])**2<1) or (channel and abs(u-channel[0])<channel[2] and abs(v-channel[1])<channel[3]) for u,v in samples):continue
        if any(math.hypot(a-q['x'],b-q['z'])<r+(prop_radius(q) or 2.)+2. for q in stage['scenery']+accepted if 'x' in q and 'z' in q and q.get('type')!='structure'):continue
        # Keep landmarks away from large authored structure envelopes.
        if any(math.hypot(a-q['x'],b-q['z'])<r+q.get('radius',0)+3. for q in stage['scenery'] if q.get('type')=='structure' and not q.get('roadside_rail')):continue
        accepted.append(p)
    stage['scenery'].extend(accepted)
    if key=='adriatic_gp':
        # Short rows of palms and inland pines, leaving open sea views.
        # Use the same full-footprint clearance test for all new trees.
        for i in range(4,len(pts)-5,4):
            x,y,z=pts[i]; _,_,dx,dz,_=gate_at(road,i)
            if i<58: side,offset,typ=-1,19.,'palm'
            elif 145<=i<180 or 220<=i<245: side,offset,typ=1,20.,'pine'
            elif 250<=i<325: side,offset,typ=1,19.,'palm'
            else:continue
            a,b=x+side*dz*offset,z-side*dx*offset
            if road_clearance(stage,a,b,1.8,7.)<0 or any(coast_water(stage,a+u,b+v) for u,v in ((0,0),(2,0),(-2,0),(0,2),(0,-2))):continue
            if any(math.hypot(a-q['x'],b-q['z'])<1.8+(prop_radius(q) or (q.get('radius',2.) if q['type']=='structure' else 2.))+2. for q in stage['scenery'] if 'x' in q and 'z' in q):continue
            stage['scenery'].append(dict(type=typ,x=a,y=y,z=b,r=1.8,h=6.5+(i%3),landmark=True))
        # Clearly mark start/finish and isolated roadside guideposts, never a crossing road.
        for i in (0,):
            x,y,z=pts[i]; _,_,dx,dz,_=gate_at(road,i)
            stage['scenery'].append(dict(type='gate',x1=x-dz*7.5,z1=z+dx*7.5,x2=x+dz*7.5,z2=z-dx*7.5,y=y))
        for i in range(8,len(pts)-8,8):
            x,y,z=pts[i]; _,_,dx,dz,_=gate_at(road,i)
            if 100<=i<=120 or 188<=i<=212:continue
            for side in (-1,1):
                a,b=x+side*dz*8.0,z-side*dx*8.0
                if road_clearance(stage,a,b,.2,1.)>=0:stage['scenery'].append(dict(type='marker',x=a,y=y,z=b,h=.85))
    if entries:stage['experience_revision']='0126'
    for i,text in NOTES.get(key,()):
        if i<len(pts):stage['pacenotes'].append((pts[i],text,(220,230,170)))
