"""Technical trail: geometry, traction, gears, render clipping and solo timing."""
import math,unittest
from world import get_all_stages
from terrain import road_info,collide
from trail import water_depth,traction,drive_multiplier,gear_limit,auto_trail_gear,engine_retard,clip_above
from vehicles import VEHICLES
from physics import longitudinal_step,STEP
from rivals import supports_race,Course
from race import crossed_gate,FinishProgress
from particles import spray_samples

class TrailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s=next(s for s in get_all_stages() if s.get('trail')); cls.r=cls.s['roads'][0]; cls.course=Course(cls.s,cls.s['routes'][0])
    def test_geometry_and_solo(self):
        self.assertFalse(supports_race(self.s,self.s['routes'][0])); self.assertTrue(600<self.course.finish<1200)
        self.assertGreater(max(math.tan(s[-1]) for s in self.r['_segments']),.25)
        self.assertEqual(len(self.s['routes'][0]['gates']),9)
        self.assertEqual(set(self.r['seg_surfaces']),{'water','mud','gravel'})
    def test_ford_depth_and_edges(self):
        for z,d in [(90,0),(105,.65),(120,.65),(135,.65),(150,0),(160,0)]:
            y=road_info(self.s,0,z)[0]; self.assertAlmostEqual(water_depth(self.s,0,z,y),d)
        self.assertEqual(water_depth(self.s,5,120,-.65),0)
        self.assertEqual(road_info(self.s,0,120)[2],'water')
    def test_crossfall(self):
        i=132; x,y,z=self.r['points'][i]; _,_,_,_,_,_,yaw=road_info(self.s,x,z)
        a=road_info(self.s,x+math.cos(yaw),z-math.sin(yaw)); b=road_info(self.s,x-math.cos(yaw),z+math.sin(yaw))
        self.assertGreater(a[0]-b[0],.3); self.assertGreater(a[4],.15)
    def test_traction_and_gears(self):
        a=VEHICLES['niva']; b=VEHICLES['yugo']; dry=traction(.58,.045,0,a,True,True); wet=traction(.58,.045,.65,a,True,True)
        self.assertGreater(wet[1],dry[1]); self.assertGreater(wet[0],traction(.58,.045,.65,b,False,False)[0]); self.assertGreater(drive_multiplier(a,True),1)
        self.assertEqual(auto_trail_gear(3.2,1,1),2); self.assertEqual(auto_trail_gear(1.5,2,1),1)
        self.assertEqual(auto_trail_gear(8,5,1),2); self.assertEqual(auto_trail_gear(-1,-1,1),-1)
        self.assertLess(engine_retard(9,gear_limit(2),2,True,STEP),9)
        self.assertEqual(engine_retard(9,gear_limit(2),0,True,STEP),9)
    def test_water_clip_and_spray(self):
        p=clip_above([(0,-1,0),(2,-1,0),(2,1,0),(0,1,0)],0.)
        self.assertEqual(len(p),4); self.assertTrue(all(v[1]>=0 for v in p)); self.assertEqual(len(clip_above([(0,-1,0),(1,-1,0),(0,-2,1)],0)),0)
        self.assertTrue(spray_samples((0,-.65,120,0,0,0,0,0,2.,950,1,False,'water'),0,.2))
    def test_obstacles(self):
        rocks=[p for p in self.s['scenery'] if p.get('trail_obstacle')]; self.assertEqual(len(rocks),4)
        for p in rocks:
            self.assertTrue(collide(self.s,p['x'],p['z'],p['x']-2,p['z'],p['y'],2,0)[-1])
    def test_forward_centerline_drivetrain(self):
        # Ideal centerline longitudinal integration, not a steering/playability test.
        for key in ('niva','panda','defender','samurai'):
            car=VEHICLES[key]; speed=distance=0.; gear=1
            for tick in range(60*400):
                x,y,z,yaw,pitch,surf=self.course.sample(distance)
                g,d={'mud':(.44,.078),'water':(.58,.045),'gravel':(.66,.036)}[surf]
                g,d=traction(g,d,water_depth(self.s,x,z,y),car,True,True)
                gear=auto_trail_gear(speed,gear,1.)
                cap=min(gear_limit(gear),3.3) if surf=='water' else gear_limit(gear)
                speed=longitudinal_step(speed,car['gear_ratios'][gear]*1.75,1,0,0,car,cap,g,d,False,False,'BALANCED',pitch,True,STEP,drive_multiplier(car,True))
                speed=engine_retard(speed,cap,gear,True,STEP)
                distance+=speed*STEP
                if distance>=self.course.finish: break
            self.assertGreaterEqual(distance,self.course.finish,key)
    def test_gates_and_finish(self):
        rt=self.s['routes'][0]; p=self.r['points']
        for point,gate in zip(rt['splits']+[rt['goal']],rt['gates']+[rt['finish_gate']]):
            i=p.index(point); a,b=p[i-1],p[i+1]; self.assertTrue(crossed_gate(gate,(a[0],a[2]),(b[0],b[2])))
        self.assertFalse(FinishProgress(self.course).ready(False,1))
