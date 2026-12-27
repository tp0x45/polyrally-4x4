"""Keyboard-only driving aids; output pedal demands, never overwrite velocity."""
from dataclasses import dataclass
import math

@dataclass
class DrivingAssist:
    target: float | None = None
    integral: float = 0.
    pedal: float = 1.
    hold_blocked: bool = False

    def step(self, throttle, speed, steering, grip, hold, enabled, override, dt, analog=False, grounded=True):
        if not hold: self.hold_blocked=False
        if override or analog or not grounded:
            self.target=None; self.integral=0.; self.pedal=throttle
            if hold: self.hold_blocked=True
            return throttle
        if throttle<=0 or speed<1.5 or not hold:
            self.target=None; self.integral=0.
        elif not self.hold_blocked:
            if self.target is None:
                self.target=speed; self.integral=.22
            error=self.target-speed
            self.integral=max(0.,min(1.,self.integral+error*.20*dt))
            return max(0.,min(throttle,self.integral+.32*error))
        if not enabled or throttle<=0:
            self.pedal=throttle; return throttle
        # Reduce power under high lateral demand; no steering or automatic braking.
        demand=min(1.,abs(steering)**1.2*(max(0.,speed-5.)/16.)**1.2/max(.4,grip))
        if demand<.02: self.pedal=1.; return throttle
        desired=1.-.62*demand
        self.pedal+=(desired-self.pedal)*(1.-math.exp(-7.*dt))
        return throttle*self.pedal


def shift_chirp(old,new,throttle,speed,grip,steering,tuned):
    if not (new==old+1 and old>=1 and throttle>.85 and speed>8): return False
    if tuned: return new<=3 or (new==4 and grip<.8 and abs(steering)>.18)
    return new==2 and (grip<.8 or abs(steering)>.18)
