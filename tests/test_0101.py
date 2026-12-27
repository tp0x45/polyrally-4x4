import math
import unittest
from race import FinishProgress, next_crossed_gate, crossed_gate
from rivals import Course, RaceField, player_contact, supports_race
from stunts import loop_wrong_entry, loop_entry, loop_lane, stunt_world, stunt_yaw
from world import get_all_stages
from terrain import nearest_road
from physics import STEP

class StabilizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.stages=get_all_stages()
    def test_wrong_loop_entry(self):
        for stage in self.stages:
            for lp in stage.get('loops',[]):
                lane,_=loop_lane(lp); z=lp['z']; y=lp['y_base']; x=lp['x']
                right=[stunt_world(lp,x+lane,z+d) for d in (-.3,.3)]
                left=[stunt_world(lp,x-lane,z+d) for d in (-.3,.3)]
                outside=[stunt_world(lp,x+lp['width'],z+d) for d in (-.3,.3)]
                yaw=stunt_yaw(lp)
                self.assertTrue(loop_wrong_entry(lp,*right,y,yaw,25))
                self.assertFalse(loop_wrong_entry(lp,*left,y,yaw,25))
                self.assertFalse(loop_wrong_entry(lp,*right[::-1],y,yaw+math.pi,25))
                self.assertFalse(loop_wrong_entry(lp,*right,y+6,yaw,25))
                self.assertFalse(loop_wrong_entry(lp,*outside,y,yaw,25))
                self.assertFalse(loop_entry(lp,*left,y,yaw,2)[1])
    def test_later_gate_can_be_recognized(self):
        st=self.stages[0]; rt=st['routes'][0]; gates=rt['gates']; g=gates[5]; x,z,dx,dz,_=g
        self.assertEqual(next_crossed_gate(gates,2,(x-dx,z-dz),(x+dx,z+dz)),5)
        self.assertIsNone(next_crossed_gate(gates,2,(x+dx,z+dz),(x-dx,z-dz)))
    def test_progress_finish_all_main_routes(self):
        for st in self.stages:
            rt=st['routes'][0]
            if not supports_race(st,rt): continue
            c=Course(st,rt); p=FinishProgress(c)
            self.assertFalse(p.ready(False,1))
            def drive(start,end):
                x,_,z,*_=c.sample(start); old=(x,z)
                for j in range(1,math.ceil((end-start)/2)+1):
                    x,_,z,*_=c.sample(min(end,start+j*2)); new=(x,z)
                    p.update(old,new,nearest_road(st,*new)); old=new
            drive(0,c.finish)
            self.assertTrue(p.ready(False,1),st['id'])
            self.assertGreater(p.travel,c.finish*.90,st['id'])
            if c.closed:
                p.reset(c.finish); drive(c.finish,c.finish+c.length)
                self.assertTrue(p.ready(False,2),st['id'])
    def test_shortcut_does_not_arm_finish(self):
        st=self.stages[0]; c=Course(st,st['routes'][0]); p=FinishProgress(c)
        x,_,z,*_=c.sample(0); p.update((x,z),(x,z),nearest_road(st,x,z))
        a,_,b,*_=c.sample(c.finish-2); p.update((x,z),(a,b),nearest_road(st,a,b))
        self.assertFalse(p.ready(False,1))
    def test_bridge_top_matches_road(self):
        n=0
        for st in self.stages:
            for prop in st['scenery']:
                if 'bridge_spec' not in prop: continue
                n+=1; road=st['roads'][0]; self.assertTrue(prop['deck_tops']); self.assertTrue(prop['bridge_shell']); self.assertTrue(prop['bridge_solids'])
                for i,(face,col) in zip(sorted(road['_bridge_segments']),prop['deck_tops']):
                    for k,side,pt in ((i,-1,face[0]),(i,1,face[1]),((i+1)%len(road['points']),1,face[2]),((i+1)%len(road['points']),-1,face[3])):
                        x,y,z=road['points'][k]; nx,nz=road['_edges'][k]
                        self.assertEqual(pt,(x+side*nx,y+.04,z+side*nz))
        self.assertEqual(n,3)
    def test_rival_coasts_after_finish_and_time_frozen(self):
        for st in (self.stages[0],self.stages[-1]):
            rt=st['routes'][0]; f=RaceField(st,rt,'duster',1,1); c=f.cars[0]
            c.distance=f.course.finish-.2; c.speed=20; c.place(f.course)
            f.step(STEP,10.,'ARCADE'); self.assertEqual(c.finished,10.); self.assertGreater(c.speed,0.)
            finish=c.distance
            for i in range(600): f.step(STEP,10.+(i+1)*STEP,'ARCADE')
            self.assertGreater(c.distance,finish+5.); self.assertEqual(c.finished,10.); self.assertEqual(c.speed,0.)
            self.assertEqual(f.results('Player',12.)[1],('Player (YOU)',12.))
    def test_car_contact_and_height_separation(self):
        f=RaceField(self.stages[0],self.stages[0]['routes'][0],'duster',1,1); c=f.cars[0]
        c.x=c.y=c.z=c.yaw=0.; c.speed=0.
        x,z,vx,vz,hit=player_contact(f.cars,0,0,-2,0,20,1.6)
        self.assertTrue(hit); self.assertLess(vz,0.); self.assertLess(z,-3.)
        self.assertFalse(player_contact(f.cars,0,4,-2,0,20,1.6)[-1])
