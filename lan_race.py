"""Host-only Quick Race rules and full-physics route-following CPU drivers."""
from dataclasses import dataclass
import math
from physics import STEP
from race import crossed_gate
from rivals import Course
from surfaces import SURFACES
from vehicle_dynamics import VehicleCommand
from vehicles import VEHICLES
from terrain import road_info

RACE_STAGES=('polygon','adriatic_gp')  # Only full-physics validated closed circuits.
COUNTDOWN=180
DIFFICULTIES=('EASY','NORMAL','HARD')

def clamp(x,lo=0.,hi=1.): return max(lo,min(hi,x))

@dataclass
class Progress:
    lap:int=1
    gate:int=0
    finished:int|None=None
    distance:float=0.
    penalty:int=0

class LanRace:
    def __init__(self,stage,laps,slots):
        self.route=stage['routes'][0]; self.course=Course(stage,self.route)
        self.laps=laps; self.progress={i:Progress() for i in slots}
        self.gates=self.route['gates'];self.finish=self.route['finish_gate']
        self.tick=0
    def observe(self,session,old,skip=()):
        self.tick=session.tick
        for i,p in self.progress.items():
            if p.finished is not None or i in skip: continue
            s=session.players[i].state; new=(s.car_x,s.car_z)
            if s.in_loop is not None: continue
            if p.gate<len(self.gates):
                if crossed_gate(self.gates[p.gate],old[i],new): p.gate+=1
            elif crossed_gate(self.finish,old[i],new):
                if p.lap==self.laps:p.finished=max(0,self.tick-COUNTDOWN)+p.penalty
                else:p.lap+=1;p.gate=0
            q=self.course.project(*new)
            if q is not None:
                # Gate-clamped ordering; a shortcut may not advance the rank past the next gate.
                lower=0. if p.gate==0 else self.course.project(*self.gates[p.gate-1][:2])
                upper=self.course.finish if p.gate==len(self.gates) else self.course.project(*self.gates[p.gate][:2])
                if q>self.course.length-30 and p.gate==0:q=0.
                p.distance=clamp(q,lower or 0.,upper if upper is not None else self.course.finish)
    def status(self):
        ordered=sorted(self.progress,key=lambda i:(self.progress[i].finished is None, self.progress[i].finished if self.progress[i].finished is not None else 0,-self.progress[i].lap,-self.progress[i].gate,-self.progress[i].distance,i))
        return [[i,self.progress[i].lap,self.progress[i].gate,self.progress[i].finished] for i in ordered]

def valid_results(rows,slots,laps,gate_count=None):
    return isinstance(rows,list) and len(rows)==len(slots) and all(isinstance(r,list) and len(r)==4 and type(r[0]) is int and r[0] in slots and type(r[1]) is int and 1<=r[1]<=laps and type(r[2]) is int and 0<=r[2]<=(gate_count if gate_count is not None else 1000) and (r[3] is None or type(r[3]) is int and 0<=r[3]<=2**53) for r in rows) and len({r[0] for r in rows})==len(slots)

def race_spawn(course,slot):
    x,y,z,yaw,*_=course.sample(9.-(slot//2)*7.)
    lane=(-2.5 if slot%2==0 else 2.5)
    x+=lane*math.cos(yaw);z-=lane*math.sin(yaw)
    return x,road_info(course.stage,x,z)[0],z,yaw

class CpuDriver:
    """Pure pursuit with anticipatory speed limiting; sends normal analog commands.
    No teleportation or independent contact/physics path. Conservative centreline driving.
    """
    def __init__(self,course,slot,difficulty):
        self.course=course;self.slot=slot;self.lane=-1.25 if slot%2==0 else 1.25;self.pass_hold=0;self.factor={'EASY':.82,'NORMAL':1.,'HARD':1.12}[difficulty]
    def command(self,participant,others):
        s=participant.state;c=self.course;car=VEHICLES[participant.config.car_key]
        if s.in_loop is not None:return VehicleCommand(1.,analog_wheel=True)
        q=c.project(s.car_x,s.car_z)
        if q is None:return VehicleCommand(brake=1.)
        v=max(0.,s.speed);look=clamp(5.+v*.43,5.,15.)
        x,_,z,yaw,_,surf=c.sample(q+look)
        # Only attempt a lane change on a long, straight, dry section. Avoid
        # bridge/tunnel, ramp approaches, bends and occupied target lanes.
        base=-1.25 if self.slot%2==0 else 1.25
        ahead=c.sample(q+35.)
        straight=abs(math.remainder(ahead[3]-c.sample(q)[3],math.tau))<.10 and surf=='asphalt' and ahead[5]=='asphalt'
        straight=straight and all(abs(math.remainder(c.sample(q+d)[3]-ahead[3],math.tau))<.12 for d in (0,10,20,30))
        straight=straight and bool(others) and not any(math.hypot(s.car_x-r['x'],s.car_z-(r['z_start']+r['z_end'])*.5)<65 for r in c.stage.get('ramps',()))
        straight=straight and not any(p.get('type')=='structure' and math.hypot(s.car_x-p.get('x',1e9),s.car_z-p.get('z',1e9))<75 for p in c.stage['scenery'])
        if self.pass_hold:self.pass_hold-=1
        elif straight and v>5. and c.road['width']>=10.:
            # Route-relative lateral position of nearby cars, rather than a blind
            # alternating lane assignment. Small offsets retain road margins.
            px,_,pz,heading,*_=c.sample(q)
            side=(s.car_x-px)*math.cos(heading)-(s.car_z-pz)*math.sin(heading)
            traffic=[]
            for o in others:
                dx,dz=o.car_x-s.car_x,o.car_z-s.car_z
                forward=dx*math.sin(heading)+dz*math.cos(heading)
                lateral=side+dx*math.cos(heading)-dz*math.sin(heading)
                if abs(o.car_y-s.car_y)<1.4:traffic.append((forward,lateral,o.speed))
            if any(5.<f<20. and abs(l-side)<1.8 and v>speed+1.5 for f,l,speed in traffic):
                candidate=-2.6 if side>=0 else 2.6
                if all(not(-9.<f<24. and abs(l-candidate)<2.6) for f,l,_ in traffic):
                    self.lane=candidate;self.pass_hold=120
        # Smooth return to the preferred lane; avoid a sudden lateral target.
        if not self.pass_hold:self.lane+=clamp(base-self.lane,-.035,.035)
        lane=self.lane
        x+=lane*math.cos(yaw);z-=lane*math.sin(yaw)
        alpha=math.remainder(math.atan2(x-s.car_x,z-s.car_z)-s.car_yaw,math.tau)
        dist=max(2.,math.hypot(x-s.car_x,z-s.car_z))
        desired=math.atan2(2.*car['wheelbase']*math.sin(alpha),dist)
        max_steer=math.radians(24.)/(1.+v*.075)
        steer=math.copysign(clamp(abs(desired)/max_steer)**(1/1.45),desired)
        if abs(alpha)>1.4:steer=math.copysign(1.,alpha)
        target=min(car['max_kmh']/3.6,19.*self.factor)
        # Speed envelope over upcoming 45 m; decelerate before rather than within bends.
        for d in range(0,46,5):
            a=c.sample(q+d); b=c.sample(q+d+8.)
            k=abs(math.remainder(b[3]-a[3],math.tau))/8.
            grip=SURFACES[a[5]]['grip']
            corner=max(4.,math.sqrt(2.8*grip/max(.001,k)))*self.factor
            target=min(target,math.sqrt(corner**2+2*3.0*d))
        if abs(alpha)>.6:target=min(target,5.)
        # Slow behind another vehicle in the same immediate travel corridor.
        for o in others:
            dx,dz=o.car_x-s.car_x,o.car_z-s.car_z
            forward=dx*math.sin(s.car_yaw)+dz*math.cos(s.car_yaw)
            lateral=dx*math.cos(s.car_yaw)-dz*math.sin(s.car_yaw)
            if 0<forward<max(8.,v*.8) and abs(lateral)<2.0 and abs(o.car_y-s.car_y)<1.4:
                target=min(target,max(2.5,o.speed+(forward-4.)*.7))
        return VehicleCommand(clamp((target-v)*.5+.17),clamp((v-target)*.35),steering=steer,analog_wheel=True)
