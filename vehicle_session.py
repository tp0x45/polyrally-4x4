"""Headless four-slot simulation foundation; no sockets, renderer or race rules."""
from dataclasses import dataclass
from itertools import combinations
import math
from physics import STEP, PROFILES
from surfaces import SURFACES
from vehicles import VEHICLES
from vehicle_dynamics import VehicleState, VehicleConfig, VehicleCommand, step_vehicle
from vehicle_contacts import resolve_pair, sync_speed
from terrain import collide

@dataclass(slots=True)
class Participant:
    config: VehicleConfig
    state: VehicleState

@dataclass(frozen=True, slots=True)
class VehicleSnapshot:
    slot: int
    car_key: str
    pose: tuple
    velocity: tuple
    speed: float
    rpm: float
    gear: int
    brake: bool
    surface: str
    score: int
    in_loop: bool

@dataclass(frozen=True, slots=True)
class SessionFrame:
    tick: int
    vehicles: tuple
    results: tuple
    contacts: tuple

class VehicleSession:
    MAX_PLAYERS=4
    def __init__(self,stage):
        self.stage=stage
        self.players={}
        self.tick=0

    def add(self,slot,config,pose):
        if type(slot) is not int or not 0<=slot<self.MAX_PLAYERS or slot in self.players:
            raise ValueError('invalid or occupied slot')
        if config.car_key not in VEHICLES or config.profile not in PROFILES or (config.surface_override is not None and config.surface_override not in SURFACES):
            raise ValueError('invalid vehicle configuration')
        if len(pose)!=4 or not all(map(math.isfinite,pose)):
            raise ValueError('invalid spawn pose')
        state=VehicleState(*pose,surface_key=self.stage['default_surface'])
        self.players[slot]=Participant(config,state)
        return state

    def remove(self,slot):
        del self.players[slot]

    def set_gear(self,slot,gear):
        p=self.players[slot]
        if p.config.auto_gear: raise ValueError('manual transmission required')
        max_gear=3 if self.stage.get('trail') else VEHICLES[p.config.car_key]['gears']
        if type(gear) is not int or not -1<=gear<=max_gear: raise ValueError('invalid gear')
        p.state.gear=gear

    def snapshot(self):
        return tuple(VehicleSnapshot(i,p.config.car_key,p.state.pose(),(p.state.vx,p.state.car_vy,p.state.vz),p.state.speed,p.state.rpm,p.state.gear,p.state.brake_lights_on,p.state.surface_key,p.state.stunt_score,p.state.in_loop is not None) for i,p in sorted(self.players.items()))

    def step(self,commands):
        """One authoritative 60 Hz step; missing input means neutral controls.

        Stable slot ordering, one full dynamics step per vehicle, then pair contacts.
        No race/checkpoint, recovery, network or AI population policy yet.
        """
        if set(commands)-self.players.keys(): raise ValueError('unknown slot')
        for command in commands.values():
            if not isinstance(command,VehicleCommand) or not all(math.isfinite(v) and 0<=v<=1 for v in (command.throttle,command.brake,command.handbrake)) or not math.isfinite(command.steering) or not -1<=command.steering<=1:
                raise ValueError('invalid command')
        results=[]; contacts=[]; ids=sorted(self.players)
        for i in ids:
            p=self.players[i]
            result=step_vehicle(p.state,p.config,self.stage,commands.get(i,VehicleCommand()),STEP)
            p.state.split_banner_timer=max(0.,p.state.split_banner_timer-STEP)
            results.append((i,result))
        # Two additional positional iterations can reduce stacked contacts; the
        # impulse only acts on closing velocity, not on separating vehicles.
        pairs=list(combinations(ids,2))
        for iteration in range(3):
            for i,j in pairs:
                a,b=self.players[i],self.players[j]
                old_a=(a.state.car_x,a.state.car_z); old_b=(b.state.car_x,b.state.car_z)
                hit=resolve_pair(a.state,a.config,b.state,b.config,(i,j))
                if hit is None: continue
                if iteration==0 or hit.impulse>0: contacts.append(hit)
                # Recheck static obstacles after the pair pushes either vehicle.
                for p,old in ((a,old_a),(b,old_b)):
                    s=p.state
                    s.car_x,s.car_z,s.vx,s.vz,world_hit=collide(self.stage,s.car_x,s.car_z,*old,s.car_y,s.vx,s.vz)
                    if world_hit: sync_speed(s)
        self.tick+=1
        return SessionFrame(self.tick,self.snapshot(),tuple(results),tuple(contacts))
