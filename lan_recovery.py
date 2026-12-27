"""Host-only safe recovery. Restore a known pose and its checkpoint state.
No gate sweep across teleport; no replenishment of stunt score or boost.
"""
from collections import deque
import math
from terrain import nearest_road
from world_integrity import safe_pose
from vehicle_dynamics import VehicleState

PENALTY_TICKS=300
COOLDOWN_TICKS=120

class SlotRecovery:
    def __init__(self,spawn):
        self.anchors=deque([(tuple(spawn),(1,0,0.))],maxlen=33)
        self.spawn=tuple(spawn)
        self.last=-COOLDOWN_TICKS
        self.count=0
        self.lost=0
        self.far=False
        self.stuck=0
    def observe(self,stage,s,tick,progress=None,cpu=False,free=False):
        pose=s.pose()[:4]
        if not all(map(math.isfinite,(*pose,s.car_vy,s.vx,s.vz,s.speed))) or pose[1]<-500 or max(abs(pose[0]),abs(pose[2]))>20000:return True
        air=s.in_loop is not None or abs(s.car_vy)>.5 or s.jump_start is not None
        if tick%15==0:
            near=nearest_road(stage,pose[0],pose[2]);self.far=near is None or near[-1]>(85 if free else 45)
            anchor=safe_pose(stage,*pose,s.car_vy,air)
            if anchor is not None:
                mark=(progress.lap,progress.gate,progress.distance) if progress is not None else (1,0,0.)
                if math.hypot(anchor[0]-self.anchors[-1][0][0],anchor[2]-self.anchors[-1][0][2])>3 or mark[:2]!=self.anchors[-1][1][:2]:
                    self.anchors.append((anchor,mark))
        self.lost=self.lost+1 if self.far and not air else 0
        self.stuck=self.stuck+1 if cpu and abs(s.speed)<.7 and not air else 0
        return self.lost>=120 or self.stuck>=300
    def restore(self,participant,others,tick,progress=None):
        if tick-self.last<COOLDOWN_TICKS or (progress is not None and progress.finished is not None):return False
        candidates=list(self.anchors)
        if candidates[0][0]!=self.spawn:candidates.insert(0,(self.spawn,(1,0,0.)))
        for index in range(len(candidates)-1,-1,-1):
            pose,mark=candidates[index]
            if progress is not None and mark[:2]>(progress.lap,progress.gate):continue
            if any(math.hypot(pose[0]-o.car_x,pose[2]-o.car_z)<=5.5 and abs(pose[1]-o.car_y)<2.5 for o in others):continue
            old=participant.state
            new=VehicleState(*pose,surface_key=old.surface_key)
            for attr in ('boost','boost_used','stunt_score','jump_done','loop_done'):
                setattr(new,attr,getattr(old,attr))
            participant.state=new
            if progress is not None:
                progress.lap,progress.gate,progress.distance=mark
                progress.penalty+=PENALTY_TICKS
            self.anchors=deque(candidates[:index+1],maxlen=33)
            self.last=tick;self.count+=1;self.lost=self.stuck=0;self.far=False
            return True
        return False
