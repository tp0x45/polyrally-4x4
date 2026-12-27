"""Frame-rate independent, arcade longitudinal drivetrain helpers (SI units)."""
from dataclasses import dataclass
import math

STEP = 1 / 60
PROFILES = ('BALANCED', 'ARCADE')

@dataclass(frozen=True)
class DriverInput:
    throttle: float
    brake: float
    handbrake: float
    steering: float


def calibrated_final_drive(top_speed, ratios, wheel_r, low_range=False):
    """Keep the top gear below the audio/HUD redline at its target speed."""
    wheel_rpm=60*max(.1,top_speed)/(math.tau*wheel_r)
    top_ratio=abs(ratios[max(ratios)])*(1.75 if low_range else 1.)
    return 5200./max(1.,wheel_rpm*top_ratio)


def automatic_controls(speed, controls, gear, hold, dt, max_gears, top_speed, ratios=None, wheel_r=None, low_range=False):
    """Return gear, reverse hold timer, throttle, service brake, brake light flag."""
    up, down, hand = controls.throttle, controls.brake, controls.handbrake
    if speed > .4:
        # Fractional shift points scale with low range and tuning.
        thresholds = (.18, .35, .52, .70, .85) if max_gears == 6 else (.20, .40, .62, .82)
        if ratios and wheel_r:
            # Shift according to the SAME engine RPM used by the HUD/audio.
            # A minimum spacing avoids rapid down/up hunting at the boundary.
            gear=max(1,min(max_gears,gear))
            factor=60*calibrated_final_drive(top_speed,ratios,wheel_r,low_range)*(1.75 if low_range else 1.)/(math.tau*wheel_r)
            if gear<max_gears and speed*factor*abs(ratios[gear]) + up*320 >= 5150:
                gear+=1
            elif gear>1 and speed*factor*abs(ratios[gear-1]) + up*320 < 4250:
                gear-=1
        else:
            gear = 1 + sum(speed > top_speed * t for t in thresholds)
        return gear, 0., up, down, max(down, hand) > .1
    if speed < -.4 or (gear == -1 and down > .1 and up <= .1):
        return -1, 0., down if up <= .1 else 0., up, max(up, hand) > .1
    if up > .1:
        return 1, 0., up, down, max(down, hand) > .1
    if down > .1:
        hold += dt
        if hold >= .45 - 1e-9:
            return -1, hold, down, 0., hand > .1
        return 1, hold, 0., 1., True
    return 1, 0., 0., 0., hand > .1


def longitudinal_step(v, ratio, throttle, brake, handbrake, car, top_speed,
                      grip, drag, offroad, tuned, profile, slope, grounded, dt=STEP, drive_multiplier=1.):
    """Torque-like low-speed pull + speed-dependent taper and resistance.

    Speed target is a gameplay calibration, not a measured vehicle specification.
    Slope is the road grade projected onto the car's forward direction.
    """
    arcade = profile == 'ARCADE'
    cap = min(11., top_speed) if ratio < 0 else top_speed
    rolling = (drag + (.035 if offroad else 0.)) * 9.0
    aero = .00048 * v * v
    drive = 0.
    if ratio and throttle and grounded:
        # Ratio retains gear character but cannot starve the top gear of power.
        base = (1.35 + 19.0 * car['power'] / car['mass']) * (1.32 if tuned else 1.) * (1.50 if arcade else 1.)
        gear_factor = .80 + .20 * min(2.6, abs(ratio))
        taper = max(0., 1. - (abs(v) / max(cap, .1)) ** 5)
        # Reserve power near top speed to overcome aerodynamic drag.
        raw = (base * gear_factor * drive_multiplier * taper + (rolling + aero) * .94 * min(1., abs(v)/max(cap*.65,.1))) * throttle
        drive = math.copysign(min(raw, 9.81 * grip * (1.08 if arcade else .92)), ratio)
    force = drive - (9.81 * math.sin(slope) * (.45 if arcade else .75) if grounded else 0.)
    v += force * dt
    resistance = (rolling + aero + ((10.5 * grip + 2.) if arcade else (7.0 * grip + 1.5)) * brake + 4.2 * handbrake) if grounded else .05
    v = math.copysign(max(0., abs(v) - resistance * dt), v)
    # Do not teleport speed downward when the tune / low-range target changes.
    return max(-11., v)


def step_budget(accumulator, elapsed):
    """Bound catch-up after stalls; return tick count and fractional remainder."""
    accumulator += min(max(0., elapsed), .10)
    count = min(6, int((accumulator + 1e-10) / STEP))
    return count, max(0., accumulator - count * STEP)
