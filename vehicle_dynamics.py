"""Reusable full player physics, extracted from v0.11.9; no Pygame or network I/O."""
from dataclasses import dataclass, field
import math
from physics import STEP, DriverInput, automatic_controls, longitudinal_step, calibrated_final_drive
from driving_assist import DrivingAssist, shift_chirp
from terrain import road_info, collide
from stunts import (ramp_contains, ramp_sample, ramp_launch, stunt_yaw, stunt_forward, stunt_velocity, stunt_local, stunt_world, loop_pose, loop_entry, loop_step, loop_wrong_entry, BRANCH_ANGLE)
from impact_fx import impact_event
from vehicles import VEHICLES
from surfaces import SURFACES
import trail as trail_model

@dataclass(frozen=True, slots=True)
class VehicleCommand:
    throttle: float = 0.
    brake: float = 0.
    handbrake: float = 0.
    steering: float = 0.
    analog_wheel: bool = False
    analog_pedals: bool = False
    boost: bool = False
    hold: bool = False

@dataclass(frozen=True, slots=True)
class VehicleConfig:
    car_key: str = 'duster'
    profile: str = 'ARCADE'
    rally_tuned: bool = False
    awd_lock: bool = True
    low_range: bool = False
    auto_gear: bool = True
    assist_enabled: bool = True
    surface_override: str | None = None

@dataclass(slots=True)
class VehicleState:
    car_x: float = 0.
    car_y: float = 0.
    car_z: float = 0.
    car_yaw: float = 0.
    car_vy: float = 0.
    vx: float = 0.
    vz: float = 0.
    in_loop: dict | None = None
    loop_angle: float = 0.
    loop_offset: float = 0.
    loop_velocity: float = 0.
    loop_entry_speed: float = 0.
    loop_exit_right: bool = False
    loop_cooldown: float = 0.
    off_road: bool = False
    is_drifting: bool = False
    gear: int = 1
    prev_gear: int = 1
    speed: float = 0.
    steer_filtered: float = 0.
    steer_angle: float = 0.
    wheel_spin: float = 0.
    rpm: float = 950.
    pitch_vis: float = 0.
    roll_vis: float = 0.
    stopped_hold_timer: float = 0.
    brake_lights_on: bool = False
    throttle: float = 0.
    surface_key: str = "asphalt"
    jump_done: bool = False
    loop_done: bool = False
    boost: float = 1.
    boost_used: bool = False
    stunt_score: int = 0
    jump_start: tuple | None = None
    jump_time: float = 0.
    drift_time: float = 0.
    boost_active: bool = False
    impact_cd: float = 0.
    split_banner_text: str = ""
    split_banner_col: tuple = (100,255,145)
    split_banner_timer: float = 0.
    assist: DrivingAssist = field(default_factory=DrivingAssist)

    def pose(self):
        return (self.car_x,self.car_y,self.car_z,self.car_yaw,self.pitch_vis,self.roll_vis,self.steer_angle,self.wheel_spin)

@dataclass(frozen=True, slots=True)
class StepResult:
    previous_position: tuple
    was_in_loop: bool
    fx: float
    fz: float
    impact: tuple | None
    events: tuple

class _Events:
    def __init__(self): self.items=[]
    def play_effect(self,name): self.items.append(('effect',name))
    def play_shift(self,**kwargs): self.items.append(('shift',kwargs))

def step_vehicle(state, config, stage, command, dt=STEP):
    """Advance one independent full vehicle. Return presentation events, never play audio."""
    car=VEHICLES[config.car_key]
    is_trail=bool(stage.get('trail'))
    profile=config.profile
    rally_tuned=config.rally_tuned
    awd_lock=config.awd_lock and car['drive']=='4WD'
    low_range=config.low_range
    auto_gear=config.auto_gear
    surface_override_manual=config.surface_override is not None and not is_trail
    surface_override=config.surface_override
    max_gears=3 if is_trail else car['gears']
    gear_ratios=car['gear_ratios']
    top_speed_mps=car['max_kmh']*(1.25 if rally_tuned else 1.)*(.55 if low_range else 1.)/3.6
    audio=_Events()
    (
        car_x, car_y, car_z, car_yaw, car_vy,
        vx, vz, in_loop, loop_angle, loop_offset,
        loop_velocity, loop_entry_speed, loop_exit_right, loop_cooldown, off_road,
        is_drifting, gear, prev_gear, speed, steer_filtered,
        steer_angle, wheel_spin, rpm, pitch_vis, roll_vis,
        stopped_hold_timer, brake_lights_on, throttle, surface_key, jump_done,
        loop_done, boost, boost_used, stunt_score, jump_start,
        jump_time, drift_time, boost_active, impact_cd, split_banner_text,
        split_banner_col, split_banner_timer, assist,
    ) = (
        state.car_x, state.car_y, state.car_z, state.car_yaw, state.car_vy,
        state.vx, state.vz, state.in_loop, state.loop_angle, state.loop_offset,
        state.loop_velocity, state.loop_entry_speed, state.loop_exit_right, state.loop_cooldown, state.off_road,
        state.is_drifting, state.gear, state.prev_gear, state.speed, state.steer_filtered,
        state.steer_angle, state.wheel_spin, state.rpm, state.pitch_vis, state.roll_vis,
        state.stopped_hold_timer, state.brake_lights_on, state.throttle, state.surface_key, state.jump_done,
        state.loop_done, state.boost, state.boost_used, state.stunt_score, state.jump_start,
        state.jump_time, state.drift_time, state.boost_active, state.impact_cd, state.split_banner_text,
        state.split_banner_col, state.split_banner_timer, state.assist,
    )
    impact=None
    previous_position=(car_x,car_z)
    ground_y, seg_idx, road_surf, slope_pitch, mogul_roll, off_road, road_yaw = road_info(stage, car_x, car_z)
    surface_key = surface_override if surface_override_manual else road_surf
    surf = SURFACES[surface_key]

    throttle_in, brake_in, handbrake = command.throttle, command.brake, command.handbrake
    steer_target_norm = command.steering
    analog_wheel, analog_pedals = command.analog_wheel, command.analog_pedals

    if analog_wheel:
        steer_filtered = steer_target_norm
    else:
        if abs(steer_target_norm) > 0.01:
            ramp = 1.85 if (steer_target_norm * steer_filtered >= 0) else 4.2
            steer_filtered = max(-1.0, min(1.0, steer_filtered + math.copysign(ramp * dt, steer_target_norm)))
        else:
            dec = 5.5 * dt
            steer_filtered = 0.0 if abs(steer_filtered) <= dec else steer_filtered - math.copysign(dec, steer_filtered)

    curved_steer = math.copysign(abs(steer_filtered) ** 1.45, steer_filtered)
    max_steer = math.radians(24.0) / (1.0 + abs(speed) * 0.075)
    steer_angle += (curved_steer * max_steer - steer_angle) * min(1.0, dt * 12.0)

    eff_grip = surf["grip"]
    eff_drag = surf["drag"]
    if is_trail:
        depth=trail_model.water_depth(stage,car_x,car_z,ground_y)
        eff_grip,eff_drag=trail_model.traction(eff_grip,eff_drag,depth,car,awd_lock,low_range)
    elif awd_lock and surface_key in ("gravel", "mud", "snow", "rain"):
        eff_grip = min(0.95, eff_grip * 1.42)
        eff_drag *= 0.68
    if low_range and not is_trail:
        eff_grip = min(0.98, eff_grip * 1.15)

    boost_request=command.boost
    boost_request=boost_request and profile=='ARCADE' and boost>.02 and not is_trail
    hold_request=command.hold
    assist_grounded=car_y<=ground_y+.2 or any(ramp_contains(rp,car_x,car_z) for rp in stage.get('ramps',[]))
    throttle_in=assist.step(throttle_in,speed,steer_filtered,eff_grip,hold_request,config.assist_enabled,
        brake_in>.1 or handbrake>.1 or boost_request or in_loop is not None or gear<0,dt,
        analog_wheel or analog_pedals,assist_grounded)
    controls = DriverInput(throttle_in, brake_in, handbrake, steer_target_norm)
    if auto_gear:
        gear, stopped_hold_timer, throttle, foot_brake, brake_lights_on = automatic_controls(
            speed, controls, gear, stopped_hold_timer, dt, max_gears, top_speed_mps,
            None if is_trail else gear_ratios, car["wheel_r"], low_range)
        if is_trail and speed>.4:
            zone_gear,_=trail_model.sector_pacing(seg_idx,surface_key,off_road)
            gear=trail_model.auto_trail_gear(speed,prev_gear,throttle,zone_gear)
    else:
        gear = min(max_gears, max(-1, gear))
        throttle, foot_brake = throttle_in, brake_in
        brake_lights_on = max(foot_brake, handbrake) > .1
    if gear != prev_gear:
        audio.play_shift(tuned=rally_tuned, hard=(gear>prev_gear>0 and throttle>.85 and abs(speed)>8),
                         chirp=shift_chirp(prev_gear,gear,throttle,abs(speed),surf["grip"],steer_filtered,rally_tuned))
        prev_gear = gear
    ratio = gear_ratios.get(gear, 0.0) * (1.75 if low_range else 1.0)
    if profile == 'ARCADE': eff_grip = min(1.15, eff_grip * 1.18)
    driving_slope = slope_pitch * math.cos(car_yaw - road_yaw)
    banked=bool(stage.get('banked_road') and not off_road and abs(mogul_roll)>1e-9)
    initial_bank=mogul_roll if banked else 0.
    if is_trail or banked:
        driving_slope=math.atan(math.tan(slope_pitch)*math.cos(car_yaw-road_yaw)+math.tan(mogul_roll)*math.sin(car_yaw-road_yaw))
    if in_loop is not None: driving_slope = 0.0
    ramp_contact=False
    for rp in stage.get("ramps", []):
        sample=ramp_sample(rp,car_x,car_z)
        if sample:
            driving_slope=math.atan(sample[1])*math.cos(car_yaw-stunt_yaw(rp))
            ramp_contact |= car_y<=sample[0]+.15
    grounded=car_y<=ground_y+.15 or ramp_contact or in_loop is not None

    prev_speed = speed
    total_spd = math.hypot(vx, vz)

    # 1. Rotate car_yaw FIRST (with strong handbrake whip for real 180° spins!)
    turn_rate = 0.0
    if total_spd > 0.15 and in_loop is None:
        if handbrake > 0.5 and abs(steer_filtered) > 0.05:
            # Handbrake locks rear wheels -> fast yaw whip proportional to steering
            turn_rate = math.copysign(3.6 * abs(steer_filtered), steer_filtered) * min(1.0, total_spd / 7.0)
        else:
            turn_rate = (speed / car["wheelbase"]) * math.tan(steer_angle) * (0.55 + 0.45 * eff_grip)
        if not grounded: turn_rate *= .3 if profile == "ARCADE" else .12
        car_yaw += turn_rate * dt

    # 2. Project EXISTING world velocity (vx, vz) onto the NEW car orientation!
    #    This naturally creates real sideways slip (v_lat) whenever the nose whips around.
    fx, fz = math.sin(car_yaw), math.cos(car_yaw)
    rx_v, rz_v = math.cos(car_yaw), -math.sin(car_yaw)
    v_fwd = vx * fx + vz * fz
    v_lat = vx * rx_v + vz * rz_v

    # 3. Apply longitudinal drive/brake & lateral tire grip
    drive_cap=trail_model.gear_limit(gear) if is_trail else top_speed_mps
    if is_trail:
        zone_gear,zone_cap=trail_model.sector_pacing(seg_idx,surface_key,off_road)
        drive_cap=min(drive_cap,zone_cap)
    v_fwd = longitudinal_step(v_fwd, ratio, throttle, foot_brake, handbrake,
                              car, drive_cap, eff_grip, eff_drag, off_road,
                              rally_tuned, profile, driving_slope, grounded, dt,
                              drive_multiplier=trail_model.drive_multiplier(car,low_range) if is_trail else 1.)

    if is_trail: v_fwd=trail_model.engine_retard(v_fwd,drive_cap,gear,grounded,dt)
    boost_active=profile=='ARCADE' and boost_request and boost>.02 and throttle>.1 and grounded and gear>0 and in_loop is None
    if boost_active:
        boost=max(0.,boost-dt*.23); boost_used=True
        if v_fwd<top_speed_mps*1.15: v_fwd=min(top_speed_mps*1.15,v_fwd+4.8*dt)
    else: boost=min(1.,boost+dt*.09)
    impact_cd=max(0.,impact_cd-dt)
    # Lateral grip pulls sideways slide back; Space handbrake drops lateral grip to 10%!
    lat_grip = (11.0 * eff_grip) * (0.10 if handbrake > 0.5 else 1.0) * (1.0 if grounded else .08)
    if banked and grounded and in_loop is None and not ramp_contact:
        from banking import lateral_gravity
        v_lat+=lateral_gravity(initial_bank,car_yaw-road_yaw,profile)*dt
    if abs(v_lat) <= lat_grip * dt:
        v_lat = 0.0
    else:
        v_lat -= math.copysign(lat_grip * dt, v_lat)

    speed = v_fwd
    long_accel = (speed - prev_speed) / max(dt, 1e-3)
    vx = v_fwd * fx + v_lat * rx_v
    vz = v_fwd * fz + v_lat * rz_v
    is_drifting = abs(v_lat) > 2.2
    if is_drifting and grounded and abs(speed)>4:
        drift_time+=dt
        if drift_time>=.25: stunt_score+=25; drift_time-=.25
    else: drift_time=0.

    if loop_cooldown > 0.0:
        loop_cooldown = max(0.0, loop_cooldown - dt)

    was_in_loop = in_loop is not None
    if was_in_loop:
        previous_angle=loop_angle
        loop_angle,loop_velocity=loop_step(in_loop,loop_angle,loop_velocity,loop_entry_speed,throttle,foot_brake,dt)
        if previous_angle<BRANCH_ANGLE<=loop_angle:
            loop_exit_right=steer_target_norm>=-.15
            split_banner_text="RIGHT EXIT" if loop_exit_right else "ANOTHER LOOP!"
            split_banner_col=(255,210,80); split_banner_timer=2.
        car_x,car_y,car_z=loop_pose(in_loop,loop_angle,loop_offset,loop_exit_right)
        speed=loop_velocity; vx,vz=stunt_forward(in_loop,speed); car_yaw=stunt_yaw(in_loop)
        pitch_vis=-loop_angle; roll_vis=0.; car_vy=0.
        wheel_spin+=speed/car['wheel_r']*dt
        if loop_angle>=math.tau:
            stunt_score+=1000; loop_done=True
            split_banner_text='LOOP COMPLETE! +1000 PTS'; split_banner_col=(255,210,80); split_banner_timer=2.
            if not loop_exit_right:
                loop_angle=0.; pitch_vis=0.; loop_exit_right=False
                split_banner_text='ANOTHER LOOP! RELEASE LEFT BEFORE LOWER TURN'
            else:
                in_loop=None; loop_angle=0.; pitch_vis=0.; loop_cooldown=2.
    else:
        old_x, old_z = car_x, car_z
        car_x += vx * dt
        car_z += vz * dt
        before_impact=(vx,vz)
        car_x,car_z,vx,vz,hit=collide(stage,car_x,car_z,old_x,old_z,car_y,vx,vz)
        if hit:
            speed=vx*fx+vz*fz
            if impact_cd<=0:
                audio.play_effect('crash'); impact_cd=.35
                impact=impact_event(car_x,car_y,car_z,car_yaw,math.hypot(vx-before_impact[0],vz-before_impact[1]))
        ground_y, _, _, slope_pitch, mogul_roll, new_outside, road_yaw = road_info(stage, car_x, car_z)

        # Check Jump Ramps (launch into air!)
        ramp_y = None
        ramp_slope = ramp_yaw = 0.0
        for rp in stage.get("ramps", []):
            sample=ramp_sample(rp,car_x,car_z)
            if sample:
                ramp_y=sample[0]; ramp_slope=math.atan(sample[1]); ramp_yaw=stunt_yaw(rp)
            launch=ramp_launch(rp,(old_x,old_z),(car_x,car_z),car_y)
            forward=stunt_velocity(rp,vx,vz)[1]
            if launch is not None and forward>0:
                car_vy = forward * launch * (1.65 if profile == "ARCADE" else 1.20)
                audio.play_effect("jump")
                jump_start=(car_x,car_z); jump_time=0.
                split_banner_text = "AIRBORNE!"
                split_banner_col = (255,210,80)
                split_banner_timer = 1.8

        # Swept crossing of the marked left entry lane.
        if loop_cooldown <= 0.0:
            for lp in stage.get('loops', []):
                entry=loop_entry(lp,(old_x,old_z),(car_x,car_z),car_y,car_yaw,speed)
                if entry is None:
                    if not loop_wrong_entry(lp,(old_x,old_z),(car_x,car_z),car_y,car_yaw,speed): continue
                    before_impact=(vx,vz)
                    lx,_=stunt_local(lp,old_x,old_z); car_x,car_z=stunt_world(lp,lx,lp['z']-.12)
                    lat,fwd=stunt_velocity(lp,vx,vz); back=-max(1.4,abs(fwd)*.22)
                    a=stunt_yaw(lp); vx=lat*.15*math.cos(a)+back*math.sin(a); vz=-lat*.15*math.sin(a)+back*math.cos(a); speed=vx*fx+vz*fz
                    if impact_cd<=0:
                        audio.play_effect('crash'); impact_cd=.35
                        impact=impact_event(car_x,car_y,car_z,car_yaw,math.hypot(vx-before_impact[0],vz-before_impact[1]))
                    split_banner_text='WRONG LANE! ENTER LOOP ON LEFT'; split_banner_col=(255,95,75); split_banner_timer=2.5
                    break
                offset,valid=entry
                if valid:
                    in_loop=lp; loop_angle=0.; loop_offset=offset; loop_exit_right=False
                    split_banner_text="HOLD LEFT TO REPEAT / RELEASE TO EXIT"; split_banner_col=(255,210,80); split_banner_timer=4.
                    loop_velocity=loop_entry_speed=speed; car_yaw=stunt_yaw(lp); vx,vz=stunt_forward(lp,speed)
                    car_x,car_y,car_z=loop_pose(lp,0.,offset); car_vy=0.
                    pitch_vis=roll_vis=0.
                else:
                    lx,_=stunt_local(lp,car_x,car_z); car_x,car_z=stunt_world(lp,lx,lp['z']-.3); speed=-2.; vx,vz=stunt_forward(lp,speed)
                    split_banner_text=f"TOO SLOW FOR LOOP! NEED {int(lp['min_kmh'])}+ KM/H"
                    split_banner_col=(255,95,75); split_banner_timer=2.2
                break

        surface_floor = ramp_y if ramp_y is not None else ground_y
        if jump_start is not None: jump_time+=dt
        if stage.get('banked_road') and not new_outside and (banked or abs(mogul_roll)>1e-9) and grounded and jump_start is None and ramp_y is None and in_loop is None and abs(car_y-surface_floor)<.45 and car_vy<=0.:
            car_y=surface_floor; car_vy=0.
        if car_y > surface_floor + 0.05 or car_vy > 0.0:
            car_vy -= (11.0 if profile == "ARCADE" else 14.0) * dt
            car_y += car_vy * dt
            if car_y <= surface_floor:
                if car_vy < -3.5:
                    audio.play_effect("land")
                    if impact is None: impact=impact_event(car_x,surface_floor,car_z,car_yaw,abs(car_vy),'land')
                if jump_start is not None:
                    distance=math.hypot(car_x-jump_start[0],car_z-jump_start[1]); points=int(jump_time*100+distance*10)
                    jump_done=True; stunt_score+=points; split_banner_text=f'JUMP {distance:.0f}m / {jump_time:.1f}s +{points} PTS'; split_banner_col=(255,210,80); split_banner_timer=2.5; jump_start=None
                car_y = surface_floor
                car_vy = 0.0
        else:
            car_y = surface_floor
            car_vy = 0.0

        wheel_spin += (speed / car["wheel_r"]) * dt
        eff_slope = ramp_slope if ramp_y is not None else slope_pitch
        air_pitch = -math.atan2(car_vy, max(8.0, abs(speed))) if (car_y > surface_floor + 0.1) else 0.0
        target_pitch = air_pitch if (car_y > surface_floor + 0.1) else (-eff_slope * math.cos(car_yaw - (ramp_yaw if ramp_y is not None else road_yaw)) - max(-0.08, min(0.08, long_accel * 0.008)))
        target_roll = (mogul_roll*math.cos(car_yaw-road_yaw) if is_trail or stage.get('banked_road') else mogul_roll) + max(-0.14, min(0.14, turn_rate * speed * 0.012))
        pitch_vis += (target_pitch - pitch_vis) * min(1.0, dt * 8.0)
        roll_vis += (target_roll - roll_vis) * min(1.0, dt * 8.0)

    # True gear-coupled RPM: climbs up to ~5200 RPM in each gear, then drops sharply on upshift
    wheel_rpm = (abs(speed) / (math.tau * car["wheel_r"])) * 60.0
    final_drive = calibrated_final_drive(top_speed_mps,gear_ratios,car["wheel_r"],low_range)
    eng_rpm = wheel_rpm * abs(ratio) * final_drive
    target_rpm = trail_model.trail_rpm(speed,gear,throttle) if is_trail else max(900.0, eng_rpm + throttle * 320.0)
    rpm += (min(5600.0, target_rpm) - rpm) * min(1.0, dt * 11.0)

    (
        state.car_x, state.car_y, state.car_z, state.car_yaw, state.car_vy,
        state.vx, state.vz, state.in_loop, state.loop_angle, state.loop_offset,
        state.loop_velocity, state.loop_entry_speed, state.loop_exit_right, state.loop_cooldown, state.off_road,
        state.is_drifting, state.gear, state.prev_gear, state.speed, state.steer_filtered,
        state.steer_angle, state.wheel_spin, state.rpm, state.pitch_vis, state.roll_vis,
        state.stopped_hold_timer, state.brake_lights_on, state.throttle, state.surface_key, state.jump_done,
        state.loop_done, state.boost, state.boost_used, state.stunt_score, state.jump_start,
        state.jump_time, state.drift_time, state.boost_active, state.impact_cd, state.split_banner_text,
        state.split_banner_col, state.split_banner_timer, state.assist,
    ) = (
        car_x, car_y, car_z, car_yaw, car_vy,
        vx, vz, in_loop, loop_angle, loop_offset,
        loop_velocity, loop_entry_speed, loop_exit_right, loop_cooldown, off_road,
        is_drifting, gear, prev_gear, speed, steer_filtered,
        steer_angle, wheel_spin, rpm, pitch_vis, roll_vis,
        stopped_hold_timer, brake_lights_on, throttle, surface_key, jump_done,
        loop_done, boost, boost_used, stunt_score, jump_start,
        jump_time, drift_time, boost_active, impact_cd, split_banner_text,
        split_banner_col, split_banner_timer, assist,
    )
    return StepResult(previous_position,was_in_loop,fx,fz,impact,tuple(audio.items))
