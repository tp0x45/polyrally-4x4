"""v0.11.7 authored rally stages. Coordinates are fictional metres, not GIS.
Reuse the existing road, drivetrain, stunt and scenery systems.
"""
import math, random


def _stage(id,title,ctrl,width,closed,surfaces,notes,style,amp):
    from world import _road, _generate_tv_cameras
    road=_road(title,ctrl,width,surfaces[0][1],closed,16)
    pts=road['points']; n=len(pts)
    for i in range(n):
        road['seg_surfaces'][i]=next(s for k,s in reversed(surfaces) if i>=16*k)
    rng=random.Random({'polygon':717,'skadar':917,'adriatic_gp':126}[id]); props=[]
    for i in range(6,n-3,6):
        x,y,z=pts[i]; xx,_,zz=pts[i+1]; dx,dz=xx-x,zz-z; L=math.hypot(dx,dz) or 1.
        for side in (-1,1):
            offset=width/2+rng.uniform(9,20); a,b=x+side*dz/L*offset,z-side*dx/L*offset
            if style=='coast' and i%18==0:
                props.append(dict(type='apartment' if i<64 else 'villa',x=a,y=y,z=b,w=12,d=9,h=8 if i<64 else 5))
            elif style=='lake' and i%24==0:
                props.append(dict(type='villa',x=a,y=y,z=b,w=8,d=9,h=5))
            elif style!='cross' and i%18==0:
                props.append(dict(type='rock',x=a,y=y,z=b,r=2.1,h=2.4))
            else:
                props.append(dict(type='palm' if style=='coast' and i>=144 else 'spruce',x=a,y=y,z=b,r=2.,h=rng.uniform(4,8)))
    finish=n-4 if closed else n-1
    route=dict(name=title,start=pts[0],goal=pts[finish],goal_label='FINISH',radius=15.,splits=[])
    return dict(id=id,title=title,route_revision='0117',default_surface=surfaces[0][1],sea_side=None,mountain_scale=1.3,terrain_amp=amp,mogul_zone=None,roads=[road],scenery=props,pacenotes=[(pts[min(n-1,k)],t,(255,210,100)) for k,t in notes],tv_cams=_generate_tv_cameras(pts,20),routes=[route],ramps=[],loops=[])


def _ramp(x,z,length,width,height,y=0.,yaw=0.,material='gravel'):
    return dict(x=x,z_start=z,z_end=z+length,width=width,height=height,y_base=y,yaw=yaw,material=material)


def rallycross():
    ctrl=[(0,0,0),(0,0,80),(0,0,180),(0,0,255),(55,0,310),(135,0,310),(178,2,260),(150,4,205),(215,3,155),(240,0,70),(215,0,-30),(140,0,-75),(55,0,-70),(0,0,-40)]
    s=_stage('polygon','RALLYCROSS PROVING GROUND',ctrl,12.,True,[(0,'asphalt'),(1,'gravel'),(5,'mud'),(7,'gravel'),(11,'asphalt')],[(18,'GRAVEL JUMP AHEAD'),(58,'RIGHT / GRAVEL'),(78,'MUD HAIRPIN / BRAKE'),(108,'LEFT-RIGHT / GRAVEL'),(158,'FAST RETURN'),(190,'ASPHALT / FINISH')],'cross',3.)
    s['ramps']=[_ramp(0,121,24,12.4,1.15)]
    s['scenery'].append(dict(type='barn',x=-28,y=0,z=45,w=16,d=12,h=6))
    s['routes'][0]['medals']=(50.,65.,85.)
    # Alternate sprint uses the same road and a directional finish.
    from race import gate_at
    p=s['roads'][0]['points']; s['routes'].append(dict(name='Rallycross Sprint',start=p[0],goal=p[104],goal_label='SPRINT FINISH',radius=15.,medals=(25.,35.,45.),splits=[p[48]],strict=True,gates=[gate_at(s['roads'][0],48)],finish_gate=gate_at(s['roads'][0],104)))
    return s


def lake_rally():
    ctrl=[(0,0,0),(0,0,110),(0,0,240),(0,0,330),(100,3,400),(230,3,400),(330,3,400),(420,3,400),(510,6,490),(460,9,610),(570,5,730),(740,5,760),(830,6,850),(900,8,950)]
    s=_stage('skadar','SKADAR GRAVEL RALLY II',ctrl,10.5,False,[(0,'gravel'),(7,'mud'),(8,'gravel'),(11,'asphalt'),(12,'gravel')],[(18,'GRAVEL CREST / KEEP STRAIGHT'),(48,'RIGHT INTO LAKESIDE VILLAGE'),(80,'SECOND GRAVEL CREST'),(110,'MUD / REDUCE SPEED'),(130,'LEFT-RIGHT / GRAVEL'),(174,'VILLAGE / ASPHALT'),(190,'FINAL GRAVEL SPRINT')],'lake',8.)
    s['ramps']=[_ramp(0,158,25,11.,1.1),_ramp(270,400,24,11.,.95,3.,math.pi/2)]
    # The lake stays south of the raised gravel connector; no over-water crossing.
    s['water_zone']=(480,210,260,170)
    s['routes'][0]['medals']=(66.,84.,108.)
    return s
