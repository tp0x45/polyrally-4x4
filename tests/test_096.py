import math
import unittest
from terrain import coarse_height_at,height_at,vertex,CELL,road_info,collide,nearest_road
from world import get_all_stages
from vehicles import VEHICLES,VEHICLE_ORDER
from replay import ReplayManager
from physics import longitudinal_step,STEP

class ExpansionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.stages=get_all_stages()
    def test_content(self):
        self.assertEqual(len(VEHICLE_ORDER),7)
        self.assertEqual(len(self.stages),9)
        st=next(s for s in self.stages if s['id']=='stunts_arena'); self.assertTrue(st['routes'][0]['free'])
        self.assertEqual(len(st['ramps']),3); self.assertEqual(len(st['loops']),2)
        for x,z in [(0,150),(320,485),(320,300)]:
            near=nearest_road(st,x,z); self.assertLess(near[-1],.01)
            self.assertFalse(road_info(st,x,z)[5])
    def test_terrain(self):
        for st in self.stages:
            for i,j in [(0,0),(5,10),(10,-3)]:
                self.assertAlmostEqual(coarse_height_at(st,i*CELL,j*CELL),vertex(st,i,j))
                self.assertAlmostEqual(coarse_height_at(st,(i+.25)*CELL,(j+.25)*CELL),.5*vertex(st,i,j)+.25*vertex(st,i+1,j)+.25*vertex(st,i,j+1))
            self.assertTrue(math.isfinite(road_info(st,5000,5000)[0]))
        self.assertNotEqual(height_at(self.stages[0],150,1000),height_at(self.stages[0],200,1000))
    def test_contact(self):
        st={'solids':[(0.,0.,1.,0.,2.)]}
        x,z,vx,vz,hit=collide(st,1.,0.,3.,0.,0.,-10.,0.)
        self.assertTrue(hit); self.assertGreaterEqual(x,1.85); self.assertGreater(vx,0)
        self.assertFalse(collide(st,1.,0.,3.,0.,5.,-10.,0.)[-1])
    def test_tune_continuity(self):
        c=VEHICLES['duster']; speed=48.; target=c['max_kmh']/3.6
        after=longitudinal_step(speed,1.,1.,0.,0.,c,target,1.,.014,False,False,'ARCADE',0,True,STEP)
        self.assertLess(abs(speed-after),.2)
    def test_recent_replay(self):
        r=ReplayManager(2000)
        for i in range(1200): r.record(i,0,0,0,0,0,0,0,10,1000,1,False,'gravel',i>=500)
        self.assertTrue(r.start_recent(15)); self.assertEqual(r.cursor,299)
        self.assertFalse(r.frames[299][13]); self.assertTrue(r.frames[500][13]); self.assertEqual(r.step(STEP)[0],300)
    def test_mesh_quality(self):
        for key in VEHICLE_ORDER:
            c=VEHICLES[key]
            self.assertGreater(len(c['faces']),80)
            self.assertLess(len(c['faces'])+len(c['detail_faces']),220)
            self.assertIn(c['drive'],('FWD','4WD'))
        self.assertEqual(VEHICLES['yugo']['drive'],'FWD')
        self.assertEqual(VEHICLES['golf']['drive'],'FWD')
