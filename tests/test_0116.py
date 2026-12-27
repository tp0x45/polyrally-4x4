"""Expanded stunt layout and trail pacing; no dependency on SDL."""
import math, unittest
from world import get_all_stages
from terrain import road_info
from rivals import RaceField,Course
from physics import longitudinal_step,STEP
from vehicles import VEHICLES
from stunts import stunt_world,stunt_yaw,approaching_loop,ramp_sample,loop_lane,loop_entry,mesh_bound
from trail import sector_pacing,gear_limit,auto_trail_gear,engine_retard,traction,water_depth,drive_multiplier

class Expansion116Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.stages=get_all_stages()
    def test_stunt_counts_and_revision(self):
        s=self.stages[0]; self.assertEqual(s['route_revision'],'0125')
        self.assertEqual(len(s['ramps']),4); self.assertEqual(len(s['loops']),2)
        self.assertEqual(sum(r['height']>=3 for r in s['ramps']),2)
        self.assertAlmostEqual(stunt_yaw(s['loops'][1]),math.pi)
        c=Course(s,s['routes'][0]); self.assertTrue(2200<c.length<2450)
        self.assertEqual(sorted(c.project(g[0],g[1]) for g in s['routes'][0]['gates']),[c.project(g[0],g[1]) for g in s['routes'][0]['gates']])
    def test_actual_ramp_decks_and_bounds(self):
        for s in self.stages[:2]:
            for r in s['ramps']:
                for f in (0,.25,.5,.75,1):
                    z=r['z_start']+f*(r['z_end']-r['z_start']); x,z=stunt_world(r,r['x'],z)
                    y,_,surf,_,_,outside,_=road_info(s,x,z)
                    self.assertFalse(outside); self.assertEqual(surf,'asphalt'); self.assertAlmostEqual(y,r['y_base'],delta=.08)
                    self.assertIsNotNone(ramp_sample(r,x,z))
            for st in s['ramps']+s['loops']:
                center,rad=st['bound']; self.assertTrue(all(math.dist(center,p)<=rad for face,_ in st['faces'] for p in face))
    def test_both_loop_approaches(self):
        for l in self.stages[0]['loops']:
            lane,_=loop_lane(l); yaw=stunt_yaw(l); x,z=l['x'],l['z']
            a=stunt_world(l,x-lane,z-40); self.assertTrue(approaching_loop(l,*a,yaw)); self.assertFalse(approaching_loop(l,*a,yaw+math.pi))
            a,b=[stunt_world(l,x-lane,z+d) for d in (-1,1)]
            self.assertTrue(loop_entry(l,a,b,l['y_base'],yaw,25)[1])
    def test_ai_all_stunts(self):
        s=self.stages[0]
        for profile in ('ARCADE','BALANCED'):
            field=RaceField(s,s['routes'][0],'duster',3,1); loops=[set() for _ in field.cars]; jumps=[0]*3; airborne=[False]*3
            for tick in range(60*180):
                field.step(STEP,(tick+1)*STEP,profile)
                for i,c in enumerate(field.cars):
                    if c.loop is not None: loops[i].add(s['loops'].index(c.loop))
                    air=c.air_y is not None
                    if air and not airborne[i]: jumps[i]+=1
                    airborne[i]=air
                if all(c.finished is not None for c in field.cars): break
            self.assertTrue(all(c.finished is not None for c in field.cars)); self.assertEqual(loops,[{0,1}]*3); self.assertEqual(jumps,[4]*3)
    def test_park_zones(self):
        s=self.stages[1]; self.assertEqual(s['route_revision'],'0125'); self.assertEqual(len(s['roads']),1)
        self.assertTrue(s['roads'][0]['loop']); self.assertEqual(s['roads'][0]['width'],15)
        self.assertTrue(s['routes'][0]['free']); self.assertTrue(s['routes'][1]['strict'])
        self.assertEqual(set(s['roads'][0]['seg_surfaces']),{'asphalt','gravel'})
        for x,z,r in s['mud_zones']:
            self.assertEqual(road_info(s,x,z)[2],'mud'); self.assertTrue(road_info(s,x,z)[5])
    def test_trail_pacing(self):
        self.assertEqual(sector_pacing(5,'gravel'),(3,40/3.6)); self.assertEqual(sector_pacing(40,'water'),(2,12/3.6))
        self.assertEqual(sector_pacing(108,'mud'),(2,24/3.6)); self.assertEqual(sector_pacing(190,'gravel'),(2,22/3.6))
        self.assertEqual(auto_trail_gear(6.2,2,1,3),3); self.assertEqual(auto_trail_gear(6.2,3,1,2),2)
        self.assertGreater(gear_limit(3),gear_limit(2)); self.assertGreater(engine_retard(11,4,2,True,STEP),10)
    def test_trail_drivetrain_completion(self):
        s=self.stages[-1]; c=Course(s,s['routes'][0]); self.assertEqual(s['route_revision'],'0116')
        for key in ('niva','panda','defender','samurai'):
            car=VEHICLES[key]; speed=distance=0.; gear=1; third=False
            for tick in range(60*400):
                x,y,z,yaw,pitch,surf=c.sample(distance); _,i,_,_,_,offroad,_=road_info(s,x,z)
                g,d={'mud':(.44,.078),'water':(.58,.045),'gravel':(.66,.036)}[surf]
                g,d=traction(g,d,water_depth(s,x,z,y),car,True,True)
                max_gear,target=sector_pacing(i,surf,offroad); gear=auto_trail_gear(speed,gear,1.,max_gear); third|=gear==3
                cap=min(gear_limit(gear),target)
                speed=longitudinal_step(speed,car['gear_ratios'][gear]*1.75,1,0,0,car,cap,g,d,False,False,'BALANCED',pitch,True,STEP,drive_multiplier(car,True))
                speed=engine_retard(speed,cap,gear,True,STEP); distance+=speed*STEP
                if distance>=c.finish: break
            self.assertGreaterEqual(distance,c.finish,key); self.assertTrue(third,key)
