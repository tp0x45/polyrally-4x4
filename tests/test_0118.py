"""Mountain corridor, painter order and playability regressions; no SDL."""
import math, unittest
from types import SimpleNamespace
from world import get_all_stages
from mountain_world import area, subtract_convex, merge_coplanar, ScenePainter, SHOULDER
from terrain import CELL, coarse_height_at, height_at, road_info, road_clearance, prop_radius, river_distance
from rivals import RaceField, Course
from physics import STEP
from stunts import ramp_sample, ramp_launch

class Mountain118Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stages=get_all_stages(); cls.changed={s['id']:s for s in cls.stages if s.get('route_revision')=='0118'}
    def test_clipping_area_and_merge(self):
        cell=[(0,0),(16,0),(16,16),(0,16)]
        cut=[(5,-2),(11,-2),(11,18),(5,18)]
        parts=subtract_convex(cell,cut); merged=merge_coplanar(parts)
        self.assertAlmostEqual(sum(abs(area(p)) for p in parts),160.)
        self.assertAlmostEqual(sum(abs(area(p)) for p in merged),160.)
        self.assertEqual(len(merged),2)
        self.assertEqual(subtract_convex(cell,[(-1,-1),(17,-1),(17,17),(-1,17)]),[])
        self.assertEqual(len(merge_coplanar([[(0,0),(1,0),(1,1)],[(0,0),(1,1),(0,1)]])),1)
    def test_corridor_geometry_and_clearance(self):
        self.assertEqual(set(self.changed),{'mountain','lovcen','moraca'})
        for s in self.changed.values():
            road=s['roads'][0]; self.assertTrue(s['_corridor_cells'])
            self.assertEqual(len(s['_corridor_shoulders']),len(road['_segments'])-len(road.get('_bridge_segments',())))
            for (i,j),faces in s['_corridor_cells'].items():
                total=sum(abs(area([(x,z) for x,_,z in face])) for face,_ in faces)
                self.assertLessEqual(total,CELL**2+1e-4)
                for face,tint in faces:
                    self.assertGreaterEqual(len(face),3)
                    for x,y,z in face:
                        self.assertTrue(i*CELL-1e-5<=x<=(i+1)*CELL+1e-5 and j*CELL-1e-5<=z<=(j+1)*CELL+1e-5)
                        self.assertAlmostEqual(y,coarse_height_at(s,x,z)-.12,places=6)
            for (ri,i),ribbons in s['_corridor_shoulders'].items():
                for face in ribbons:
                    for x,y,z in face[2:]: self.assertAlmostEqual(y,coarse_height_at(s,x,z)-.12,places=6)
            for i,(x,y,z,dx,dy,dz,l2,_) in enumerate(road['_segments']):
                if i in road.get('_bridge_segments',()):continue
                for t in (0.,.5):
                    for u in (-.85,0.,.85):
                        side=road['width']*.5*u/math.sqrt(l2); px=x+dx*t+dz*side; pz=z+dz*t-dx*side
                        if s.get('river') and river_distance(s,px,pz)<s['river'][2]: continue
                        self.assertLessEqual(height_at(s,px,pz),road_info(s,px,pz)[0]+1e-6)
            for p in s['scenery']:
                r=prop_radius(p)
                if r is not None:self.assertGreaterEqual(road_clearance(s,p['x'],p['z'],r,3.2),-1e-8)
        self.assertGreater(road_info(self.changed['moraca'],130,2000)[0]-height_at(self.changed['moraca'],130,2000),20)
    def test_depth_order_and_passthrough(self):
        calls=[]; draw=SimpleNamespace(polygon=lambda *a:calls.append(a),line=lambda *a:calls.append(a))
        painter=ScenePainter(draw,True)
        for depth,label in [(15,'near ground'),(70,'far prop'),(30,'road fill'),(30,'road line'),(8,'near prop')]:
            painter.depth=depth;painter.polygon(label)
        self.assertEqual(calls,[]);painter.flush()
        self.assertEqual([a[0] for a in calls],['far prop','road fill','road line','near ground','near prop'])
        painter.flush();self.assertEqual(len(calls),5)
        ScenePainter(draw,False).polygon('ordinary stage');self.assertEqual(calls[-1],('ordinary stage',))
    def test_new_crest_and_mountain_rhythm(self):
        s=self.changed['mountain']; rp=s['ramps'][0]
        for z in (55,65,79,84,94,114):
            y,_,surf,_,_,off,yaw=road_info(s,0,z)
            self.assertFalse(off);self.assertAlmostEqual(y,0.,places=2);self.assertEqual(surf,'rain');self.assertAlmostEqual(yaw,0.,places=3)
        self.assertIsNotNone(ramp_sample(rp,0,65));self.assertGreater(ramp_launch(rp,(0,78),(0,80),.85),0.)
        lv=self.changed['lovcen']['roads'][0]['_segments']; grades=[v[4]/math.sqrt(v[6]) for v in lv]
        self.assertLess(min(grades),-.02);self.assertLess(max(grades),.29)
        self.assertEqual(set(self.changed['moraca']['roads'][0]['seg_surfaces']),{'asphalt','rain','gravel'})
    def test_mountain_ai_and_crest(self):
        for s in self.changed.values():
            for profile in ('ARCADE','BALANCED'):
                f=RaceField(s,s['routes'][0],'duster',3,1); jumps=[0]*3; prev=[False]*3
                for i in range(60*240):
                    f.step(STEP,(i+1)*STEP,profile)
                    for j,c in enumerate(f.cars):
                        airborne=c.air_y is not None
                        if airborne and not prev[j]:jumps[j]+=1
                        prev[j]=airborne
                    if all(c.finished is not None for c in f.cars):break
                self.assertTrue(all(c.finished is not None for c in f.cars),(s['id'],profile))
                if s['id']=='mountain':self.assertEqual(jumps,[1,1,1])
