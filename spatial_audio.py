"""Bounded, cached opponent engine audio. No SDL dependency in the math."""
import math
import array
from vehicles import VEHICLES
from physics import calibrated_final_drive


def rival_rpm(key, speed, gear):
    car=VEHICLES[key]; ratios=car['gear_ratios']
    factor=calibrated_final_drive(car['max_kmh']/3.6,ratios,car['wheel_r'])
    return min(5600.,max(900.,abs(speed)*60/(math.tau*car['wheel_r'])*abs(ratios.get(gear,ratios[1]))*factor+180))


def spatial_mix(source, listener, listener_yaw, velocity=(0.,0.), listener_velocity=(0.,0.)):
    dx,dy,dz=(a-b for a,b in zip(source,listener)); d=max(.01,math.sqrt(dx*dx+dy*dy+dz*dz))
    pan=max(-1.,min(1.,(dx*math.cos(listener_yaw)-dz*math.sin(listener_yaw))/d))
    radial=((velocity[0]-listener_velocity[0])*dx+(velocity[1]-listener_velocity[1])*dz)/d
    doppler=max(.83,min(1.2,343./max(100.,343.+radial)))
    gain=.32/(1+(d/15.)**2)*max(0.,min(1.,(150.-d)/30.))
    return gain*math.sqrt((1-pan)/2),gain*math.sqrt((1+pan)/2),doppler


def rpm_band(rpm, previous=None):
    if previous is not None and abs(rpm-previous)<=475: return previous
    return max(1000,min(6500,round(rpm/500)*500))


def loop_pcm(key, band, table, sample_rate=22050):
    # Exact integer cycles in a 200 ms buffer, including subharmonic.
    kind=VEHICLES[key]['engine_type']; scale={'diesel':.92,'diesel_heavy':.82,'petrol_buzz':1.08,'petrol_rough':.96}.get(kind,1.)
    n=sample_rate//5; cycles=max(2,2*round(band*2*scale/60*.2/2)); out=array.array('h')
    for i in range(n):
        phase=i*cycles*512/n; v=.52*table[int(phase)%512]+.19*table[int(phase*.5)%512]
        out.append(int(v*22000))
    return out


class RivalAudio:
    def __init__(self,pg,tables,sample_rate):
        self.pg=pg; self.cache={}; self.active={}; self.sr=sample_rate
        # Prebuild at startup: bounded 7 x 12 short loops, not in the render loop.
        for key,car in VEHICLES.items():
            for band in range(1000,6501,500):
                pcm=loop_pcm(key,band,tables[car['engine_type']],sample_rate)
                stereo=array.array('h',[0])*(2*len(pcm)); stereo[::2]=pcm; stereo[1::2]=pcm
                self.cache[key,band]=pg.mixer.Sound(buffer=stereo.tobytes())
    def stop(self):
        for idx in range(3,6): self.pg.mixer.Channel(idx).stop()
        self.active.clear()
    def update(self,poses,telemetry,listener,yaw,listener_velocity,dt,paused=False):
        if paused:
            if self.active: self.stop()
            return
        bykey={key:(speed,gear) for key,speed,gear in telemetry}
        used=set()
        for idx,p in enumerate((p for p in poses if not p[-1] and p[0] in bykey),3):
            if idx>=6: break
            key,x,y,z,heading=p[:5]; speed,gear=bykey[key]
            l,r,dop=spatial_mix((x,y,z),listener,yaw,(speed*math.sin(heading),speed*math.cos(heading)),listener_velocity)
            if l+r<.002: continue
            used.add(idx); ch=self.pg.mixer.Channel(idx); old=self.active.get(idx)
            band=rpm_band(rival_rpm(key,speed,gear)*dop,old[1] if old and old[0]==key else None)
            if not old or old[:2]!=(key,band) or not ch.get_busy():
                ch.play(self.cache[key,band],loops=-1,fade_ms=25)
            a=min(1.,max(0.,dt)*12); ol,orr=old[2:] if old and old[0]==key else (0.,0.)
            l=ol+(l-ol)*a; r=orr+(r-orr)*a; ch.set_volume(l,r); self.active[idx]=(key,band,l,r)
        for idx in set(self.active)-used:
            self.pg.mixer.Channel(idx).fadeout(65); del self.active[idx]
