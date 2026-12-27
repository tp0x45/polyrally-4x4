#!/usr/bin/env python3
"""
audio.py - Real-time streaming engine and terrain sound synthesis.
Features:
- Continuous phase-accumulating engine synth (Stock Realistic vs Rally Tuned wild rasp)
- Subtle shift click, conditional tyre chirp and tuned exhaust pop
- Distinct, non-white-noise terrain textures (gravel pebble clicks + rumble,
  mud low-frequency squelch, snow soft crunch)
"""

import array
import math
import random
import pygame
from spatial_audio import RivalAudio


class RetroAudio:
    def __init__(self):
        self.enabled = False
        self.muted = False
        self.sample_rate = 22050
        self.chunk_samples = 1323  # 60ms @ 22050 Hz; current + queued block
        self.phase = 0.0
        self.sub_phase = 0.0
        self.cur_rpm = 950.0
        self.cur_throttle = 0.0
        self.shift_dip = 0.0

        self.engine_ch = None
        self.scrub_ch = None
        self.active_terrain = None
        self.shift_sound = None
        self.pop_sound = None
        self.terrain_sounds = {}
        self.effects = {}
        self.tables = {}
        self.noise_ring = []
        self.noise_idx = 0
        self.underruns = 0
        self.rival_audio = None
        self.stereo = False

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=self.sample_rate, size=-16, channels=2, buffer=512)
            if pygame.mixer.get_init() != (self.sample_rate, -16, 2):
                pygame.mixer.quit()
                pygame.mixer.init(frequency=self.sample_rate,size=-16,channels=2,buffer=512)
            pygame.mixer.set_num_channels(16)
            pygame.mixer.set_reserved(6)
            self.stereo = True
            self._build_tables()
            self.rival_audio = RivalAudio(pygame,self.tables,self.sample_rate)
            self.enabled = True
        except Exception:
            self.enabled = False

    def _make_sound(self, samples_f: list[float]) -> pygame.mixer.Sound:
        buf = array.array("h", (max(-32767, min(32767, int(s * 32767))) for s in samples_f))
        if self.stereo:
            stereo=array.array("h",[0])*(2*len(buf)); stereo[::2]=buf; stereo[1::2]=buf; buf=stereo
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _build_tables(self):
        size = 512
        for kind in ("diesel", "diesel_heavy", "petrol_buzz", "petrol_rough", "rally_tuned"):
            tbl = []
            is_d = kind.startswith("diesel")
            is_r = (kind == "rally_tuned")
            for i in range(size):
                p = (i / size) * math.tau
                if is_r:
                    # Aggressive rally exhaust: sharp sawtooth + strong 2nd/3rd/5th harmonics
                    saw = 1.0 - 2.0 * (i / size)
                    s = (
                        0.42 * math.sin(p)
                        + 0.36 * math.sin(2.0 * p + 0.3)
                        + 0.28 * math.sin(3.0 * p)
                        + 0.18 * math.sin(5.0 * p)
                        + 0.30 * saw
                    )
                    tbl.append(math.tanh(s * 1.75))
                elif is_d:
                    pulse = math.exp(-((i / size) * 5.5) ** 2) * 0.9
                    s = (
                        0.42 * math.sin(p)
                        + 0.28 * math.sin(2.0 * p + 0.4)
                        + 0.18 * math.sin(3.0 * p)
                        + 0.12 * math.sin(4.0 * p)
                        + 0.35 * pulse
                    )
                    tbl.append(math.tanh(s * 1.35))
                else:
                    saw = 1.0 - 2.0 * (i / size)
                    s = (
                        0.45 * math.sin(p)
                        + 0.30 * math.sin(2.0 * p + 0.25)
                        + 0.20 * math.sin(3.0 * p)
                        + 0.22 * saw
                    )
                    tbl.append(math.tanh(s * 1.4))
            self.tables[kind] = tbl

        rng = random.Random(77)
        last = 0.0
        for _ in range(2048):
            last = last * 0.78 + rng.uniform(-1.0, 1.0) * 0.22
            self.noise_ring.append(last)

        sr = self.sample_rate
        # Short high-frequency mechanical click (42ms), distinct from landing.
        clunk = []
        for i in range(int(sr * 0.042)):
            t = i / sr
            env = math.exp(-t * 92.0)
            s = 0.45 * math.sin(math.tau * 680.0 * t) + 0.24 * math.sin(math.tau * 1330.0 * t)
            clunk.append(math.tanh(s * 1.4) * env * 0.16)
        self.shift_sound = self._make_sound(clunk)

        # Rally exhaust backfire pop (110ms)
        pop = []
        for i in range(int(sr * 0.11)):
            t = i / sr
            env = math.exp(-t * 32.0)
            s = (0.65 * math.sin(math.tau * 95.0 * t) + 0.45 * rng.uniform(-1.0, 1.0)) * env
            pop.append(math.tanh(s * 1.8) * 0.23)
        self.pop_sound = self._make_sound(pop)
        # Cache a short tapered chirp; independent of the landing/crash channel.
        chirp=[]; chirp_rng=random.Random(99)
        for i in range(int(sr*.105)):
            t=i/sr; u=t/.105
            env=math.sin(math.pi*u)**1.5
            phase=math.tau*(1120*t-1800*t*t)
            chirp.append((.12*math.sin(phase)+.035*chirp_rng.uniform(-1,1))*env)
        self.chirp_sound=self._make_sound(chirp)

        # --- TEXTURED TERRAIN LOOPS (No harsh white noise!) ---
        n_loop = int(sr * 0.6)
        # 1. Gravel: deep tire rumble + occasional crisp pebble ticks
        gravel = []
        rumble = 0.0
        for i in range(n_loop):
            t = i / sr
            rumble = rumble * 0.92 + rng.uniform(-1.0, 1.0) * 0.08
            tick = 0.35 * math.sin(math.tau * 920.0 * t) if rng.random() < 0.004 else 0.0
            gravel.append(math.tanh((rumble * 1.6 + tick + 0.08 * math.sin(math.tau * 55.0 * t)) * 0.55) * 0.22)
        self.terrain_sounds["gravel"] = self._make_sound(gravel)

        # 2. Mud: low-frequency squelch wobble
        mud = []
        m_lp = 0.0
        for i in range(n_loop):
            t = i / sr
            m_lp = m_lp * 0.94 + rng.uniform(-1.0, 1.0) * 0.06
            wobble = 0.55 + 0.45 * math.sin(math.tau * 5.5 * t)
            mud.append(math.tanh(m_lp * 2.2 * wobble) * 0.24)
        self.terrain_sounds["mud"] = self._make_sound(mud)

        # Water splash texture, intentionally quiet at crawling speeds.
        water=[]; lp=0.; water_rng=random.Random(107)
        for i in range(n_loop):
            lp=.82*lp+.18*water_rng.uniform(-1.,1.)
            water.append(lp*(.6+.4*math.sin(math.tau*3*i/sr))*.21)
        self.terrain_sounds['water']=self._make_sound(water)

        # 3. Snow: very soft, heavily low-passed muffled crunch
        snow = []
        s_lp1, s_lp2 = 0.0, 0.0
        for i in range(n_loop):
            t = i / sr
            s_lp1 = s_lp1 * 0.90 + rng.uniform(-1.0, 1.0) * 0.10
            s_lp2 = s_lp2 * 0.90 + s_lp1 * 0.10
            crunch = 0.7 + 0.3 * math.sin(math.tau * 8.0 * t)
            snow.append(s_lp2 * 1.8 * crunch * 0.18)
        self.terrain_sounds["snow"] = self._make_sound(snow)
        for name, length, freq in (('jump',.15,105.),('land',.23,62.),('crash',.27,48.)):
            samples=[]
            for i in range(int(sr*length)):
                t=i/sr
                env=min(1.,t*400)*math.exp(-t*22)
                samples.append((.40*math.sin(math.tau*freq*t)+.22*rng.uniform(-1.,1.))*env)
            self.effects[name]=self._make_sound(samples)

    def play_effect(self, name):
        if self.enabled and not self.muted and name in self.effects:
            pygame.mixer.Channel(2).play(self.effects[name])

    def _render_engine_chunk(self, engine_type: str, target_rpm: float, target_throttle: float, tuned: bool) -> pygame.mixer.Sound:
        tbl_key = "rally_tuned" if tuned else engine_type
        tbl = self.tables.get(tbl_key, self.tables["diesel"])
        n = self.chunk_samples
        sr = self.sample_rate
        noise = self.noise_ring
        n_idx = self.noise_idx

        scale = 1.18 if tuned else (0.82 if engine_type == "diesel_heavy" else (0.92 if engine_type == "diesel" else 1.08))

        rpm_start = self.cur_rpm
        rpm_step = (target_rpm - rpm_start) / n
        thr_start = self.cur_throttle
        thr_step = (target_throttle - thr_start) / n

        phase = self.phase
        sub_phase = self.sub_phase
        dip = self.shift_dip
        out = array.array("h", [0] * n)
        frequency_scale = 2.0 * scale / 60.0
        phase_scale = 512.0 / sr
        grit_base, grit_slope = (.18,.24) if tuned else (.10,.16)
        gain = .48 if tuned else .40

        for i in range(n):
            rpm_i = rpm_start + rpm_step * i
            thr_i = thr_start + thr_step * i
            if dip > 0.0:
                dip = max(0.0, dip - 0.0008)

            freq = rpm_i * frequency_scale
            if freq < 22.0: freq = 22.0
            increment = freq * phase_scale
            phase = (phase + increment) % 512.0
            sub_phase = (sub_phase + increment * .5) % 512.0

            main_w = tbl[int(phase)]
            sub_w = tbl[int(sub_phase)]
            grit = noise[n_idx & 2047]
            n_idx += 1

            load = 0.24 + 0.76 * thr_i
            grit_amt = grit_base + grit_slope * thr_i
            val = (main_w * 0.64 + sub_w * 0.28 + grit * grit_amt) * load
            val *= (1.0 - 0.65 * dip) * gain
            if val > 0.98:
                val = 0.98
            elif val < -0.98:
                val = -0.98
            out[i] = int(val * 32767)

        self.phase = phase
        self.sub_phase = sub_phase
        self.cur_rpm = target_rpm
        self.cur_throttle = target_throttle
        self.shift_dip = dip
        self.noise_idx = n_idx & 2047
        if getattr(self,"stereo",False):
            stereo=array.array("h",[0])*(2*len(out)); stereo[::2]=out; stereo[1::2]=out; out=stereo
        return pygame.mixer.Sound(buffer=out.tobytes())

    def toggle_mute(self):
        self.muted = not self.muted
        if self.muted:
            self.stop_all()

    def stop_all(self):
        if not self.enabled:
            return
        pygame.mixer.stop()
        if self.rival_audio: self.rival_audio.stop()
        self.engine_ch = None
        self.scrub_ch = None
        self.active_terrain = None

    def play_shift(self, tuned: bool = False, hard: bool = False, chirp: bool = False):
        if self.enabled and not self.muted:
            self.shift_dip = 1.0
            if self.shift_sound:
                self.shift_sound.play()
            if tuned and hard and not chirp and self.pop_sound:
                self.pop_sound.play()
            if chirp:
                self.chirp_sound.play()

    def update(self, engine_type: str, rpm: float, throttle: float, speed_mps: float,
               surface_key: str, replay_paused: bool = False, tuned: bool = False):
        if not self.enabled or self.muted or replay_paused:
            if self.engine_ch or self.scrub_ch:
                self.stop_all()
            return

        if self.engine_ch is None:
            self.engine_ch = pygame.mixer.Channel(0)
            self.engine_ch.play(self._render_engine_chunk(engine_type, rpm, throttle, tuned))
            self.engine_ch.queue(self._render_engine_chunk(engine_type, rpm, throttle, tuned))
        elif not self.engine_ch.get_busy():
            self.underruns += 1
            self.engine_ch.play(self._render_engine_chunk(engine_type, rpm, throttle, tuned))
            self.engine_ch.queue(self._render_engine_chunk(engine_type, rpm, throttle, tuned))
        elif self.engine_ch.get_queue() is None:
            self.engine_ch.queue(self._render_engine_chunk(engine_type, rpm, throttle, tuned))

        # Switch textured terrain channel cleanly per surface
        if surface_key in self.terrain_sounds and abs(speed_mps) > (1. if surface_key=='water' else 2.5):
            if self.active_terrain != surface_key or self.scrub_ch is None:
                if self.scrub_ch is not None:
                    self.scrub_ch.stop()
                self.scrub_ch = pygame.mixer.Channel(1)
                self.scrub_ch.play(self.terrain_sounds[surface_key], loops=-1)
                self.active_terrain = surface_key
            vol = min(0.45, (abs(speed_mps) / (7. if surface_key=='water' else 30.0)) * 0.42)
            self.scrub_ch.set_volume(vol)
        else:
            if self.scrub_ch is not None:
                self.scrub_ch.set_volume(0.0)
