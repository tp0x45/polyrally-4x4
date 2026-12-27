"""Rally redesign regression checks (no SDL required)."""
import math, unittest
from world import get_all_stages
from terrain import coast_water, road_info, height_at, road_clearance, prop_radius
from rivals import Course, RaceField
from physics import STEP
from stunts import stunt_world, ramp_sample, ramp_launch, stunt_yaw
from race import crossed_gate

class Rally117Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stages=get_all_stages(); cls.changed={s['id']:s for s in cls.stages if s.get('route_revision')=='0117'}
    def test_revisions_and_surface_mix(self):
        self.assertEqual(set(self.changed),{'polygon','skadar'})
        for k in ('polygon','skadar'):
            self.assertEqual(set(self.changed[k]['roads'][0]['seg_surfaces']),{'asphalt','gravel','mud'})
        self.assertEqual([len(self.changed[k]['ramps']) for k in ('polygon','skadar')],[1,2])
        self.assertEqual(len(self.changed['polygon']['routes']),2)
    def test_dry_road_and_shoulders(self):
        for s in self.changed.values():
            road=s['roads'][0]; zone=s.get('water_zone')
            for p,e in zip(road['points'],road['_edges']):
                for k in (-1.25,0,1.25):
                    x,z=p[0]+e[0]*k,p[2]+e[1]*k
                    self.assertFalse(coast_water(s,x,z))
                    if zone:
                        self.assertGreater(((x-zone[0])/zone[2])**2+((z-zone[1])/zone[3])**2,1)
            for x,y,z in s['tv_cams']: self.assertGreaterEqual(y,height_at(s,x,z)+2.5-1e-8)
    def test_ramp_alignment_and_landing(self):
        for s in self.changed.values():
            for r in s['ramps']:
                for f in (0,.25,.5,.75,1):
                    z=r['z_start']+f*(r['z_end']-r['z_start']); x,z=stunt_world(r,r['x'],z)
                    y,_,surf,_,_,off,yaw=road_info(s,x,z)
                    self.assertFalse(off); self.assertEqual(surf,'gravel'); self.assertAlmostEqual(y,r['y_base'],delta=.08)
                    self.assertLess(abs(math.remainder(yaw-stunt_yaw(r),math.tau)),.08)
                    self.assertIsNotNone(ramp_sample(r,x,z))
                a,b=[stunt_world(r,r['x'],r['z_end']+d) for d in (-1,1)]
                self.assertGreater(ramp_launch(r,a,b,r['y_base']+r['height']),0.)
                self.assertIsNone(ramp_launch(r,b,a,r['y_base']+r['height']))
                for d in (5,15,25,35):
                    x,z=stunt_world(r,r['x'],r['z_end']+d)
                    self.assertFalse(road_info(s,x,z)[5]); self.assertAlmostEqual(road_info(s,x,z)[0],r['y_base'],delta=.25)
                    self.assertTrue(all(math.hypot(x-px,z-pz)>radius+1.5 for px,pz,radius,*_ in s['solids']))
    def test_directional_routes(self):
        for s in self.changed.values():
            road=s['roads'][0]; pts=road['points']
            for route in s['routes']:
                self.assertTrue(route['strict']); c=Course(s,route)
                ds=[c.project(g[0],g[1]) for g in route['gates']]
                self.assertTrue(all(a<b for a,b in zip(ds,ds[1:]))); self.assertTrue(all(d<c.finish for d in ds))
                for p,g in zip(route['splits']+[route['goal']],route['gates']+[route['finish_gate']]):
                    i=pts.index(p); a=pts[i-1]; b=pts[min(i+1,len(pts)-1)]
                    self.assertTrue(crossed_gate(g,(a[0],a[2]),(b[0]+g[2]*.01,b[2]+g[3]*.01)))
    def test_ai_finish_and_jumps(self):
        for s in self.changed.values():
            for profile in ('ARCADE','BALANCED'):
                f=RaceField(s,s['routes'][0],'duster',3,1); jumps=[0]*3; airborne=[False]*3
                for tick in range(60*180):
                    f.step(STEP,(tick+1)*STEP,profile)
                    for i,c in enumerate(f.cars):
                        air=c.air_y is not None
                        if air and not airborne[i]: jumps[i]+=1
                        airborne[i]=air
                    if all(c.finished is not None for c in f.cars): break
                self.assertTrue(all(c.finished is not None for c in f.cars),(s['id'],profile))
                self.assertEqual(jumps,[len(s['ramps'])]*3)
