"""Lightweight deterministic route-following opponents. Independent state per car.
Uses shared longitudinal drivetrain, but constrained lateral paths (not full rigid-body AI).
"""
from dataclasses import dataclass
from bisect import bisect_right
import math
from physics import DriverInput, automatic_controls, longitudinal_step
from stunts import ramp_height, ramp_grade, ramp_contains, loop_pose, loop_lane, loop_step, ramp_sample, stunt_yaw, stunt_local
from vehicles import VEHICLES, VEHICLE_ORDER
from terrain import nearest_road, road_info

GRIP={'asphalt':(1.,.014),'rain':(.72,.022),'gravel':(.66,.036),'mud':(.44,.078),'snow':(.34,.026)}

def supports_race(stage,route):
    return not stage.get('trail') and not route.get('free') and len(stage['roads'])==1 and route is stage['routes'][0]

class Course:
    def __init__(self,stage,route):
        self.stage=stage; self.road=stage['roads'][0]; self.closed=self.road['loop']; self.segs=self.road['_segments']; self.dist=[0.]
        for seg in self.segs: self.dist.append(self.dist[-1]+math.sqrt(seg[6]))
        self.length=self.dist[-1]
        self.finish=self.dist[self.road['points'].index(route['goal'])] if route['goal'] in self.road['points'] else self.length
        self.loop_at=[]
        for lp in stage.get('loops',[]): self.loop_at.append((self.project(lp['x'],lp['z']),lp))
    def sample(self,s):
        q=s%self.length if self.closed else max(0.,min(s,self.length-1e-8))
        i=min(len(self.segs)-1,bisect_right(self.dist,q)-1)
        x,y,z,dx,dy,dz,l2,pitch=self.segs[i]; t=(q-self.dist[i])/max(.001,math.sqrt(l2)); yaw=math.atan2(dx,dz)
        return x+dx*t,y+dy*t,z+dz*t,yaw,pitch,self.road['seg_surfaces'][i]
    def project(self,x,z):
        near=nearest_road(self.stage,x,z)
        if near is None or near[0]!=0: return None
        _,i,*_=near; a,_,b,dx,_,dz,l2,_=self.segs[i]
        t=max(0.,min(1.,((x-a)*dx+(z-b)*dz)/max(.0001,l2)))
        return self.dist[i]+t*math.sqrt(l2)
    def target(self,s,lap_count): return self.finish+(lap_count-1)*self.length

@dataclass
class Rival:
    key:str
    distance:float
    lane:float
    pace:float
    speed:float=0.
    gear:int=1
    spin:float=0.
    finished:float|None=None
    loop:dict|None=None
    angle:float=0.
    entry_speed:float=0.
    loop_distance:float=0.
    air_y:float|None=None
    vy:float=0.
    last_z:float|None=None
    last_x:float|None=None
    x:float=0.; y:float=0.; z:float=0.; yaw:float=0.; pitch:float=0.; roll:float=0.; steer:float=0.
    braking:bool=False
    runoff:float=0.
    parking:float=55.
    lane_target:float|None=None
    pass_cooldown:float=0.
    style:float=1.
    reaction:float=1.
    def pose(self): return (self.key,self.x,self.y,self.z,self.yaw,self.pitch,self.roll,self.steer,self.spin,self.braking,False)
    def place(self,course):
        x,y,z,yaw,pitch,_=course.sample(self.distance)
        self.x=x+self.lane*math.cos(yaw); self.z=z-self.lane*math.sin(yaw); self.y=y; self.yaw=yaw; self.pitch=-pitch
        if course.stage.get('banked_road'):
            self.y,_,_,_,self.roll,_,_=road_info(course.stage,self.x,self.z)
    def step(self,course,dt,elapsed,laps,profile,surface_override=None,traffic=()):
        if self.finished is not None:
            # Coast clear of the finish, then park off the centre of the lane.
            if self.speed<=0.: return
            self.speed=max(0.,self.speed-dt*(2.8 if course.closed else 4.5))
            ds=min(self.speed*dt,max(0.,self.parking-self.runoff)); self.runoff+=ds; self.distance+=ds
            self.lane+=(math.copysign(course.road['width']*.38,self.lane or 1)-self.lane)*min(1.,dt*.8)
            self.place(course)
            if not course.closed and self.distance>course.length:
                extra=self.distance-course.length; self.x+=math.sin(self.yaw)*extra; self.z+=math.cos(self.yaw)*extra
                from terrain import height_at
                self.y=height_at(course.stage,self.x,self.z)
            self.spin+=ds/VEHICLES[self.key]['wheel_r']; self.braking=True
            if self.runoff>=self.parking-1e-6: self.speed=0.
            return
        car=VEHICLES[self.key]; cap=car['max_kmh']/3.6
        if self.loop is not None:
            self.angle,self.speed=loop_step(self.loop,self.angle,self.speed,self.entry_speed,1.,0.,dt)
            self.x,self.y,self.z=loop_pose(self.loop,self.angle,exit_right=True)
            self.yaw=stunt_yaw(self.loop); self.pitch=-self.angle; self.spin+=self.speed/car['wheel_r']*dt
            if self.angle>=math.tau:
                self.lane=loop_lane(self.loop)[0]; self.loop=None; self.pitch=0.; self.distance=self.loop_distance+.05
            return
        x,y,z,yaw,pitch,surf=course.sample(self.distance)
        grip,drag=GRIP[surface_override or surf]
        if car['drive']=='4WD' and surf!='asphalt': grip=min(.95,grip*1.42); drag*=.68
        if profile=='ARCADE': grip=min(1.15,grip*1.18)
        # Look ahead at headings, using a speed-dependent horizon.
        look=max(14.,self.speed*1.5*self.reaction); heading=course.sample(self.distance+look)[3]
        bend=abs(math.remainder(heading-yaw,math.tau)); curvature=bend/look
        target=min(cap*self.pace,math.sqrt(max(2.,grip*8.)/max(.0001,curvature)))
        target=min(target,cap*(.62+.38*grip))*self.style
        # Align to the left entrance, then leave by the right. Avoid stopping in loop.
        approach_loop=False
        for at,lp in course.loop_at:
            d=(at-self.distance)%course.length if course.closed else at-self.distance
            if 0<=d<100:
                approach_loop=True
                lane,_=loop_lane(lp); self.lane+=(-lane-self.lane)*min(1.,dt*2.5)
                target=max(target,lp['min_kmh']/3.6+3.)
        if not approach_loop and self.air_y is None:
            # Keep a chosen passing lane for a short interval rather than oscillating.
            self.pass_cooldown=max(0.,self.pass_cooldown-dt)
            ahead=[(d-self.distance,l,v) for d,l,v in traffic if 0<d-self.distance<max(15.,self.speed*1.1) and abs(l-self.lane)<1.9]
            if ahead:
                gap,_,v=min(ahead)
                other=-math.copysign(min(2.4,course.road['width']*.22),self.lane or 1.)
                clear=not any(-8.<d-self.distance<max(12.,self.speed*.8) and abs(l-other)<2.0 for d,l,_ in traffic)
                if clear and gap>5 and self.speed>v+.7 and self.pass_cooldown<=0:
                    self.lane_target=other; self.pass_cooldown=2.2
                else: target=min(target,max(3.,v+(gap-6.)*.5))
            if self.lane_target is not None:
                self.lane+=(self.lane_target-self.lane)*min(1.,dt*1.7)
                if abs(self.lane_target-self.lane)<.12: self.lane_target=None
        else:
            self.lane_target=None
        throttle=max(0.,min(1.,(target-self.speed)*.6+.18)); brake=max(0.,min(1.,(self.speed-target)*.25))
        self.gear,_,throttle,brake,_=automatic_controls(self.speed,DriverInput(throttle,brake,0.,0.),self.gear,0.,dt,car['gears'],cap,car['gear_ratios'],car['wheel_r'])
        self.braking=brake>.1
        self.speed=max(0.,longitudinal_step(self.speed,car['gear_ratios'][self.gear],throttle,brake,0.,car,cap,grip,drag,False,False,profile,pitch,True,dt))
        old=self.distance; self.distance+=self.speed*dt
        for at,lp in course.loop_at:
            absolute=at+(math.floor(old/course.length)*course.length if course.closed else 0.)
            if old<absolute<=self.distance:
                self.distance=absolute; self.loop_distance=absolute; self.loop=lp; self.angle=0.; self.entry_speed=self.speed=max(self.speed,lp['min_kmh']/3.6)
                self.x,self.y,self.z=loop_pose(lp,0.); self.yaw=stunt_yaw(lp); self.pitch=0.; return
        self.place(course); self.steer=max(-.35,min(.35,math.remainder(heading-yaw,math.tau)*.6)); self.roll=(self.roll if course.stage.get('banked_road') else 0.)-self.steer*.18
        # Approximate ballistic jump using the same ramp deck and launch rule.
        for rp in course.stage.get('ramps',[]):
            sample=ramp_sample(rp,self.x,self.z)
            if sample: self.y=sample[0]; self.pitch=-math.atan(sample[1])
            if self.last_z is not None and self.last_x is not None:
                old,new=stunt_local(rp,self.last_x,self.last_z),stunt_local(rp,self.x,self.z)
                if old[1]<=rp['z_end']<new[1] and abs(new[0]-rp['x'])<rp['width']/2 and abs(self.y-rp['y_base'])<5:
                    self.air_y=ramp_height(rp,rp['z_end']); self.vy=self.speed*ramp_grade(rp,rp['z_end'])*(1.65 if profile=='ARCADE' else 1.2)
        if self.air_y is not None:
            self.vy-=(11. if profile=='ARCADE' else 14.)*dt; self.air_y+=self.vy*dt
            if self.air_y<=self.y: self.air_y=None
            else: self.y=self.air_y; self.pitch=-math.atan2(self.vy,max(8.,self.speed))
        self.last_x,self.last_z=self.x,self.z; self.spin+=self.speed/car['wheel_r']*dt
        if self.distance>=course.target(self.distance,laps): self.finished=elapsed; self.braking=True

class RaceField:
    def __init__(self,stage,route,player_key,count,laps,difficulty="NORMAL"):
        self.difficulty=difficulty
        self.course=Course(stage,route); self.laps=laps if self.course.closed else 1
        keys=[k for k in ('yugo','golf','niva','panda','duster','samurai','defender') if k!=player_key]; self.cars=[]
        for i in range(count):
            r=Rival(keys[i%len(keys)],7.+i*6.,(-1 if i%2==0 else 1)*min(2.4,self.course.road['width']*.22),(.83,.91,.97)[i%3]); r.parking=(55.+i*22.) if self.course.closed else (18.+i*11.); r.style={"EASY":.87,"NORMAL":1.,"HARD":1.08}.get(difficulty,1.); r.reaction=(1.15,1.,.9)[i%3]; r.pace*=({"EASY":.87,"NORMAL":1.,"HARD":1.08}.get(difficulty,1.)); r.place(self.course); self.cars.append(r)
    def step(self,dt,elapsed,profile,surface_override=None,player=None):
        snapshots=[(c.distance,c.lane,c.speed) for c in self.cars]
        extra=[]
        if player is not None:
            x,z,lap,speed=player; p=self.course.project(x,z)
            if p is not None:
                cx,_,cz,yaw,*_=self.course.sample(p); lane=(x-cx)*math.cos(yaw)-(z-cz)*math.sin(yaw)
                if abs(lane)<self.course.road['width']/2+1.:
                    if self.course.closed and lap>1 and p>self.course.finish: lap-=1
                    extra=[(p+(lap-1)*self.course.length,lane,speed)]
        for i,car in enumerate(self.cars): car.step(self.course,dt,elapsed,self.laps,profile,surface_override,snapshots[:i]+snapshots[i+1:]+extra)
    def results(self,player_name,player_time):
        rows=[(player_name+' (YOU)',player_time)]+[(VEHICLES[c.key]['short'],c.finished) for c in self.cars]
        return sorted(rows,key=lambda r:float('inf') if r[1] is None else r[1])
    def audio_telemetry(self): return tuple((c.key,c.speed,c.gear) for c in self.cars)
    def poses(self): return tuple(c.pose() for c in self.cars)
    def position(self,x,z,lap,checkpoint,route,finished=None):
        if finished is not None: return 1+sum(c.finished is not None and c.finished<finished for c in self.cars)
        p=self.course.project(x,z)
        if p is None: p=0.
        if self.course.closed and checkpoint==0 and p>self.course.length*.75: p=0.
        # Clamp to next unpassed checkpoint, so shortcuts cannot inflate rank.
        if checkpoint<len(route['splits']):
            q=self.course.project(route['splits'][checkpoint][0],route['splits'][checkpoint][2]); p=min(p,q if q is not None else p)
        else: p=min(p,self.course.finish)
        p+=(lap-1)*self.course.length
        return 1+sum(c.finished is not None or c.distance>p for c in self.cars)


def player_contact(cars,x,y,z,vx,vz,track):
    """Arcade contact: speed response on both cars, path-constrained AI.
    Ellipse in rival local coordinates; no collision across vertical levels.
    """
    hit=False
    for c in cars:
        if c.loop is not None or abs(c.y-y)>1.4: continue
        co,si=math.cos(c.yaw),math.sin(c.yaw); dx,dz=x-c.x,z-c.z
        lateral=dx*co-dz*si; along=dx*si+dz*co
        a=(track+VEHICLES[c.key]['track'])*.52+.28; b=3.25
        q=math.hypot(lateral/a,along/b)
        if q>=1.: continue
        if q<1e-7: lateral=a; along=0.; q=1.
        nl,na=lateral/a**2,along/b**2; norm=math.hypot(nl,na) or 1.
        nx,nz=(nl*co+na*si)/norm,(-nl*si+na*co)/norm
        x=c.x+(lateral*co+along*si)/q; z=c.z+(-lateral*si+along*co)/q
        rvx,rvz=c.speed*si,c.speed*co; inward=min(0.,(vx-rvx)*nx+(vz-rvz)*nz)
        if inward<0 and c.finished is None:
            c.speed=max(0.,c.speed+inward*.32*(nx*si+nz*co))
        vx-=1.15*inward*nx; vz-=1.15*inward*nz; vx*=.94; vz*=.94; hit=True
    return x,z,vx,vz,hit
