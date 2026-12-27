import math
import tempfile
import unittest
from pathlib import Path
from driving_assist import DrivingAssist,shift_chirp
from physics import STEP,longitudinal_step
from vehicles import VEHICLES
from world import get_all_stages
from rivals import RaceField,supports_race
from terrain import road_clearance,prop_radius
from race import crossed_gate
from replay import ReplayManager
from ghost import save_ghost,load_ghost,ghost_pose

class RacingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.stages=get_all_stages()
    def test_speed_hold_regulator(self):
        car=VEHICLES['duster']; v=25.; a=DrivingAssist(); samples=[]
        for _ in range(600):
            t=a.step(1,v,0,1,True,True,False,STEP)
            v=longitudinal_step(v,1,t,0,0,car,car['max_kmh']/3.6,1,.014,False,False,'ARCADE',0,True)
            samples.append(v)
        self.assertAlmostEqual(a.target,25.); self.assertLess(max(abs(x-25.) for x in samples)*3.6,1.)
        self.assertEqual(a.step(1,v,0,1,True,True,True,STEP),1)
        self.assertIsNone(a.target); a.step(1,v,0,1,True,True,False,STEP); self.assertIsNone(a.target)
        a.step(1,v,0,1,False,True,False,STEP); a.step(1,v,0,1,True,True,False,STEP); self.assertIsNotNone(a.target)
    def test_smart_throttle(self):
        a=DrivingAssist()
        self.assertEqual(a.step(1,30,0,1,False,True,False,STEP),1.)
        for _ in range(60): t=a.step(1,30,1,.34,False,True,False,STEP)
        self.assertTrue(.35<t<.5)
        self.assertEqual(a.step(.7,30,1,.34,False,True,False,STEP,True),.7)
        self.assertEqual(a.step(1,30,1,.34,False,False,False,STEP),1.)
        self.assertEqual(a.step(0,30,1,.34,False,True,False,STEP),0.)
    def test_shift_chirp(self):
        self.assertTrue(shift_chirp(1,2,1,14,.66,.4,False))
        for gear in (3,4,5,6): self.assertFalse(shift_chirp(gear-1,gear,1,30,.34,1,False))
        self.assertTrue(shift_chirp(2,3,1,23,1,0,True))
        self.assertFalse(shift_chirp(4,5,1,30,.34,1,True)); self.assertFalse(shift_chirp(3,2,1,15,.34,1,True))
    def test_scenery_clearance(self):
        for st in self.stages:
            for p in st['scenery']:
                r=prop_radius(p)
                if r is not None: self.assertGreaterEqual(road_clearance(st,p['x'],p['z'],r),0)
        mountain=next(s for s in self.stages if s['id']=='mountain')
        self.assertGreaterEqual(sum(p['type']=='chalet' for p in mountain['_clearance_removed']),1)
    def test_competitive_route_gates(self):
        for st in self.stages:
            rt=st['routes'][0]
            if not supports_race(st,rt): continue
            self.assertTrue(rt['strict']); self.assertEqual(len(rt['gates']),len(rt['splits']))
            pts=st['roads'][0]['points']
            for point,gate in zip(rt['splits']+[rt['goal']],rt['gates']+[rt['finish_gate']]):
                i=pts.index(point); a,b=pts[i-1],pts[min(i+1,len(pts)-1)]
                self.assertTrue(crossed_gate(gate,(a[0],a[2]),(b[0],b[2])))
    def test_rivals_finish_all_courses(self):
        for st in self.stages:
            rt=st['routes'][0]
            if not supports_race(st,rt): continue
            field=RaceField(st,rt,'duster',3,3)
            self.assertEqual(field.laps,3 if field.course.closed else 1)
            self.assertEqual(len({c.key for c in field.cars}),3)
            self.assertEqual(field.position(*[rt['start'][j] for j in (0,2)],1,0,rt),4)
            loop_seen=[False]*3
            for i in range(60*400):
                field.step(STEP,(i+1)*STEP,'ARCADE')
                for j,c in enumerate(field.cars): loop_seen[j]|=c.loop is not None
                if all(c.finished is not None for c in field.cars): break
            self.assertTrue(all(c.finished is not None for c in field.cars),st['id'])
            if st['id']=='stunt_circuit': self.assertTrue(all(loop_seen))
            self.assertTrue(all(math.isfinite(v) for c in field.cars for v in (c.x,c.y,c.z,c.distance)))
            self.assertEqual(field.position(0,0,field.laps,0,rt,500.),4)
    def test_five_lap_race_and_wrap(self):
        st=self.stages[0]; rt=st['routes'][0]; f=RaceField(st,rt,'yugo',1,5)
        course=f.course; self.assertAlmostEqual(course.target(0,5),course.finish+4*course.length)
        self.assertFalse(supports_race(self.stages[1],self.stages[1]['routes'][0]))
        for i in range(60*600):
            f.step(STEP,(i+1)*STEP,'ARCADE')
            if f.cars[0].finished is not None: break
        self.assertIsNotNone(f.cars[0].finished)
        self.assertGreaterEqual(f.cars[0].distance,course.target(0,5))
    def test_multicar_replay_and_ghost(self):
        r=ReplayManager(200)
        for i in range(120):
            rival=('panda',i,0,5,0,0,0,0,0,False,False)
            r.record(i,0,0,0,0,0,0,0,10,950,1,False,'asphalt',False,(rival,))
        self.assertTrue(r.start_playback()); self.assertEqual(r.step(STEP)[14][0][1],1)
        r.rate=-2; self.assertEqual(r.step(STEP)[14][0][1],0)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(save_ghost('test',r.frames,1.,Path(tmp)))
            f=load_ghost('test',Path(tmp)); self.assertEqual(len(f),60); self.assertEqual(f[0][0],60)
            self.assertEqual(ghost_pose(f,1/60,'duster')[0][1],60); self.assertTrue(ghost_pose(f,.5,'duster')[0][-1]); self.assertEqual(ghost_pose(f,2.,'duster'),())
            self.assertEqual(load_ghost('different',Path(tmp)),())
            self.assertFalse(save_ghost('too_long',r.frames,10.,Path(tmp)))
