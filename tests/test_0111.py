import math, unittest
from types import SimpleNamespace
from spatial_audio import spatial_mix, rpm_band, loop_pcm, rival_rpm, RivalAudio
from rivals import RaceField, player_contact
from replay import ReplayManager
from world import get_all_stages
from physics import STEP
from vehicles import VEHICLES

class RacingAudioTests(unittest.TestCase):
    def test_pan_distance_doppler(self):
        a=spatial_mix((10,0,0),(0,0,0),0); b=spatial_mix((-10,0,0),(0,0,0),0)
        self.assertGreater(a[1],a[0]); self.assertAlmostEqual(a[1],b[0]); self.assertEqual(spatial_mix((160,0,0),(0,0,0),0)[:2],(0.,0.))
        self.assertGreater(spatial_mix((0,0,10),(0,0,0),0,(0,-30))[2],1)
        self.assertLess(spatial_mix((0,0,10),(0,0,0),0,(0,30))[2],1)
    def test_loop_and_bands(self):
        t=[math.sin(i*math.tau/512) for i in range(512)]
        a=loop_pcm('yugo',3000,t); b=loop_pcm('niva',3000,t)
        self.assertEqual(len(a),4410); self.assertTrue(all(abs(v)<=32767 for v in a)); self.assertEqual(rpm_band(3300,3000),3000); self.assertEqual(rpm_band(3500,3000),3500)
        self.assertGreater(rival_rpm('yugo',20,2),rival_rpm('yugo',20,4))
    def test_stereo_cache_and_pause(self):
        class Channel:
            def __init__(self): self.busy=False; self.volume=None; self.plays=0
            def play(self,*a,**k): self.busy=True; self.plays+=1
            def get_busy(self): return self.busy
            def set_volume(self,*a): self.volume=a
            def stop(self): self.busy=False
            def fadeout(self,*a): self.stop()
        ch={i:Channel() for i in range(3,6)}
        pg=SimpleNamespace(mixer=SimpleNamespace(Channel=lambda i:ch[i],Sound=lambda buffer:buffer))
        tables={c['engine_type']:[math.sin(i*math.tau/512) for i in range(512)] for c in VEHICLES.values()}
        audio=RivalAudio(pg,tables,1000); self.assertEqual(len(audio.cache),len(VEHICLES)*12)
        pose=('yugo',5,0,10,0,0,0,0,0,False,False)
        for i in range(20): audio.update((pose,),(('yugo',10,2),),(0,0,0),0,(0,0),STEP)
        self.assertEqual(ch[3].plays,1); self.assertGreater(ch[3].volume[1],ch[3].volume[0]); audio.update((),(),(0,0,0),0,(0,0),STEP,True); self.assertFalse(ch[3].busy)
    def test_replay_audio_telemetry(self):
        r=ReplayManager(); t=(('yugo',12.,2),)
        for i in range(3): r.record(i,0,0,0,0,0,0,0,12,2000,2,False,'asphalt',rival_audio=t)
        r.start_playback(); self.assertEqual(r.step(STEP/2)[16],t)
    def test_difficulty_and_contact(self):
        s=get_all_stages()[0]; times=[]
        for difficulty in ('EASY','NORMAL','HARD'):
            f=RaceField(s,s['routes'][0],'duster',1,1,difficulty)
            for i in range(60*300):
                f.step(STEP,(i+1)*STEP,'ARCADE')
                if f.cars[0].finished is not None: break
            self.assertIsNotNone(f.cars[0].finished,difficulty); times.append(f.cars[0].finished)
        self.assertGreater(times[0],times[1]); self.assertGreater(times[1],times[2])
        f=RaceField(s,s['routes'][0],'duster',1,1); c=f.cars[0]; c.x=c.y=c.z=c.yaw=0.; c.speed=0.
        self.assertTrue(player_contact(f.cars,0,0,-2,0,20,1.6)[-1]); self.assertGreater(c.speed,0.)
