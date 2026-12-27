import math
import unittest
from physics import STEP, DriverInput, automatic_controls, longitudinal_step, step_budget, PROFILES
from vehicles import VEHICLES, build_wheel_polys, WHEEL_COLORS
from world import get_all_stages
from replay import ReplayManager

class CoreTests(unittest.TestCase):
    def test_forward_calibration(self):
        for name, car in VEHICLES.items():
            for profile in PROFILES:
                for tuned in (False,True):
                    with self.subTest(car=name,profile=profile,tuned=tuned):
                        v=0.; gear=1; hold=0.; cap=car['max_kmh']*(1.25 if tuned else 1)/3.6
                        for _ in range(7200):
                            gear,hold,t,b,_=automatic_controls(v,DriverInput(1,0,0,0),gear,hold,STEP,car['gears'],cap)
                            v=longitudinal_step(v,car['gear_ratios'][gear],t,b,0,car,cap,1.,.014,False,tuned,profile,0.,True)
                        self.assertGreater(v,cap*.94)
                        self.assertLessEqual(v,cap*1.02)
    def test_reverse_and_brake(self):
        car=VEHICLES['duster']; v=0.; gear=1; hold=0.; cap=car['max_kmh']/3.6
        for _ in range(120):
            gear,hold,t,b,_=automatic_controls(v,DriverInput(0,1,0,0),gear,hold,STEP,car['gears'],cap)
            v=longitudinal_step(v,car['gear_ratios'][gear],t,b,0,car,cap,1,.014,False,False,'BALANCED',0,True)
        self.assertEqual(gear,-1); self.assertLess(v,-2.)
        for _ in range(120):
            gear,hold,t,b,_=automatic_controls(v,DriverInput(1,0,0,0),gear,hold,STEP,car['gears'],cap)
            v=longitudinal_step(v,car['gear_ratios'][gear],t,b,0,car,cap,1,.014,False,False,'BALANCED',0,True)
        self.assertGreater(v,0.)
    def test_fixed_steps(self):
        for fps in (20,30,50,60,120):
            acc=0.; total=0
            for _ in range(fps*5):
                n,acc=step_budget(acc,1/fps); total+=n
            self.assertEqual(total,300)
        self.assertEqual(step_budget(0.,5.)[0],6)
    def test_replay(self):
        r=ReplayManager(4)
        for i in range(6): r.record(i,0,0,0,0,0,0,0,0,950,1,False,'asphalt')
        self.assertEqual(len(r.frames),4); self.assertEqual(r.frames[0][0],2)
        self.assertTrue(r.start_playback()); self.assertEqual(r.step(STEP)[0],3)
        r.rate=-2.; self.assertEqual(r.step(STEP)[0],2)
        r.stop_playback(); self.assertIsNone(r.step(STEP)); r.clear(); self.assertFalse(r.start_playback())
    def test_world(self):
        for stage in get_all_stages():
            for route in stage['routes']:
                if not route.get('free'): self.assertGreaterEqual(len(route['splits']),1)
            for road in stage['roads']:
                pts=road['points']; self.assertEqual(len(road['_edges']),len(pts)); self.assertEqual(len(road['_segments']),len(pts)-(not road['loop']))
                self.assertTrue(all(math.isfinite(x) for edge in road['_edges'] for x in edge))
        arena=get_all_stages()[0]; pts=arena['roads'][0]['points']
        for z in (145,175,390):
            p=min(pts,key=lambda p:abs(p[2]-z)+abs(p[0]))
            self.assertLess(abs(p[0]),1.)
    def test_meshes(self):
        for car in VEHICLES.values():
            self.assertGreater(len(car['detail_faces']),10)
            for pts,mat in car['faces']+car['detail_faces']:
                self.assertGreaterEqual(len(pts),3); self.assertIn(mat,car['palette'])
                self.assertTrue(all(math.isfinite(v) for pt in pts for v in pt))
            for sides in (8,12):
                for pts,mat in build_wheel_polys(car['track']/2,car['wheel_r'],0,car['wheel_r'],car['wheel_w'],.1,.3,sides):
                    self.assertIn(mat,WHEEL_COLORS); self.assertGreaterEqual(len(pts),3)
if __name__=='__main__': unittest.main()
