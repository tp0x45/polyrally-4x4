#!/usr/bin/env python3
"""
replay.py - Stunts-style 60Hz Replay Buffer & VCR Playback Controller.
Records compact vehicle telemetry frames during driving so players can immediately
rewatch runs from Cockpit, Chase, TV Broadcast, or Helicopter cameras with
Play/Pause, Rewind, Slow-Mo (0.5x), and Fast-Forward (2x).
"""


import math
from collections import deque
from render_perf import blend_pose, blend_rivals


class ReplayManager:
    def __init__(self, max_frames: int = 18000):  # 5 minutes @ 60 Hz
        self.max_frames = max_frames
        self.frames = deque(maxlen=max_frames)
        self.active = False
        self.cursor = 0.0
        self.rate = 1.0  # 1.0=Play, 0.0=Pause, 0.5=Slow, 2.0=FF, -2.0=Rewind

    def clear(self):
        self.frames.clear()
        self.active = False
        self.cursor = 0.0
        self.rate = 1.0

    def record(self, x: float, y: float, z: float, yaw: float, pitch: float, roll: float,
               steer: float, wheel_spin: float, speed: float, rpm: float, gear: int,
               brake_lights: bool, surface_key: str, tuned: bool = False, rivals=(), impact=None, rival_audio=()):
        self.frames.append((
            x, y, z, yaw, pitch, roll, steer, wheel_spin,
            speed, rpm, gear, brake_lights, surface_key, tuned, tuple(rivals), impact, tuple(rival_audio)
        ))

    def start_playback(self, start_from_beginning: bool = True):
        if not self.frames:
            return False
        self.active = True
        self.cursor = 0.0 if start_from_beginning else float(len(self.frames) - 1)
        self.rate = 1.0
        return True

    def start_recent(self, seconds=15.):
        if not self.start_playback(): return False
        self.cursor=max(0.,len(self.frames)-1-seconds*60)
        return True

    def stop_playback(self):
        self.active = False
        self.rate = 1.0

    def step(self, dt: float) -> tuple | None:
        if not self.active or not self.frames:
            return None
        self.cursor += self.rate * 60.0 * dt
        if self.cursor >= len(self.frames) - 1:
            self.cursor = float(len(self.frames) - 1)
            self.rate = 0.0
        elif self.cursor < 0.0:
            self.cursor = 0.0
            self.rate = 0.0
        i=int(self.cursor); a=self.frames[i]; t=self.cursor-i
        if t<=1e-9 or i+1>=len(self.frames): return a
        b=self.frames[i+1]
        if math.dist(a[:3],b[:3])>8: return a
        return (*blend_pose(a[:8],b[:8],t),a[8]+(b[8]-a[8])*t,a[9]+(b[9]-a[9])*t,
                *a[10:14],blend_rivals(a[14],b[14],t),a[15],a[16] if len(a)>16 else ())

    def progress_ratio(self) -> float:
        if len(self.frames) <= 1:
            return 0.0
        return self.cursor / (len(self.frames) - 1)
