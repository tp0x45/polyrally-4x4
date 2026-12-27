import math, unittest
from collections import Counter
from world import get_all_stages
from terrain import road_info,height_at,nearest_road
from physics import STEP,DriverInput,automatic_controls,longitudinal_step,calibrated_final_drive
from stunts import ramp_height,ramp_grade,ramp_faces,loop_pose,loop_entry,loop_step,stunt_local
from vehicles import VEHICLES
from particles import spray_samples

class SpeedwayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.stages=get_all_stages()
    def test_gearbox_calibration_all_cars(self):
        for key,c in VEHICLES.items():
            for tuned in (False,True):
                v=0.; g=1; hold=0.; seen={1}; cap=c['max_kmh']*(1.25 if tuned else 1)/3.6
                last=1; shifts=0
                for _ in range(7200):
                    g,hold,t,b,_=automatic_controls(v,DriverInput(1,0,0,0),g,hold,STEP,c['gears'],cap,c['gear_ratios'],c['wheel_r'])
                    if g!=last: shifts+=1; last=g
                    seen.add(g)
                    v=longitudinal_step(v,c['gear_ratios'][g],t,b,0,c,cap,1,.014,False,tuned,'ARCADE',0,True)
                self.assertEqual(seen,set(range(1,c['gears']+1)),key)
                self.assertEqual(shifts,c['gears']-1,key)
                self.assertGreater(v,cap*.94)
                rpm=60*v/(math.tau*c['wheel_r'])*c['gear_ratios'][g]*calibrated_final_drive(cap,c['gear_ratios'],c['wheel_r'])+320
                self.assertLessEqual(rpm,5620)
    def test_ramp_seams_and_contact(self):
        for s in self.stages:
            for r in s.get('ramps',[]):
                a,b=r['z_start'],r['z_end']; h=r['height']; y=r['y_base']
                self.assertAlmostEqual(ramp_height(r,a),y); self.assertAlmostEqual(ramp_height(r,b),y+h)
                self.assertLess(ramp_grade(r,a),ramp_grade(r,b))
                for i,(face,_) in enumerate(ramp_faces(r)[:36:3]):
                    for x,yy,z in face: self.assertAlmostEqual(yy,ramp_height(r,stunt_local(r,x,z)[1]))
                    if i: self.assertEqual(set(prev)&set(face),{face[0],face[3]})
                    prev=face
    def test_loop_continuous_repeat(self):
        l=self.stages[0]['loops'][0]; z=l['z']
        for x in (-6.,-3.,-1.):
            off,ok=loop_entry(l,(x,z-1),(x,z+.5),0,0,25); self.assertTrue(ok)
            start=loop_pose(l,0,off); end=loop_pose(l,math.tau,off)
            self.assertLess(math.dist(start,end),1e-8)
            a=0.; v=25.; steps=0
            while a<math.tau:
                old=a;a,v=loop_step(l,a,v,25,1,0,STEP);steps+=1
                self.assertGreater(a,old);self.assertGreater(v,0);self.assertLess(steps,1200)
            self.assertLess(math.dist(loop_pose(l,a,off),start),1e-8)
        self.assertFalse(loop_entry(l,(-3,z-1),(-3,z+.5),0,0,5)[1]);self.assertIsNone(loop_entry(l,(-3,z+1),(-3,z-.5),0,0,25));self.assertIsNone(loop_entry(l,(3,z-1),(3,z+.5),0,0,25))
    def test_speedway_landmarks(self):
        s=self.stages[0]; road=s['roads'][0]; self.assertEqual(len(s['roads']),1)
        self.assertEqual(road['width'],13.); self.assertEqual(len(s['routes'][0]['gates']),22)
        self.assertGreaterEqual(s['loops'][0]['width'],road['width'])
        for z in (145,185,390,479,510,541): self.assertAlmostEqual(road_info(s,0,z)[0],0)
        self.assertGreater(road_info(s,200,-135)[0]-height_at(s,200,-135),6.)
        self.assertEqual(len([p for p in s['scenery'] if p['type']=='structure']),4)
        self.assertFalse(any(abs(x)<6.5 for x,z,r,y,h in s['extra_solids']))
    def test_spray(self):
        for name in ('snow','gravel','mud','asphalt'):
            fr=(0,0,0,0,0,0,0,0,20,3500,3,False,name,False)
            points=spray_samples(fr,40,.5)
            if name=='asphalt': self.assertEqual(points,());continue
            self.assertEqual(len(points),2);self.assertLess(points[0][0],points[1][0]);self.assertTrue(all(0<p[3]<1 for p in points))
            self.assertEqual(points,spray_samples(fr,40,.5))
            self.assertEqual(spray_samples(fr[:8]+(0,)+fr[9:],40,.5),())
            self.assertEqual(spray_samples(fr,40,1.1)[0][3],0)
