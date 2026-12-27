"""Actual coastal circuit geometry, structure and new landmark safety checks."""
import math,unittest
from world import get_all_stages
from terrain import road_info, height_at, coast_water, road_clearance, prop_radius, collide
from rivals import Course,RaceField
from race import crossed_gate
from physics import STEP
from lan import Host,Client,spawn,options,track_hash
from vehicle_dynamics import VehicleCommand
import time

class WorldExperienceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stages=get_all_stages();cls.coast=cls.stages[4]
    def test_closed_coastal_circuit(self):
        s=self.coast;r=s['roads'][0];pts=r['points'];route=s['routes'][0]
        self.assertEqual(s['id'],'adriatic_gp');self.assertEqual(s['route_revision'],'0126')
        self.assertNotIn('podgorica_coast',[t['id'] for t in self.stages]);self.assertEqual(len(self.stages),9)
        self.assertEqual(len(s['roads']),1);self.assertTrue(r['loop']);self.assertTrue(route['strict'])
        c=Course(s,route);self.assertTrue(2000<c.length<3000)
        ds=[c.project(*g[:2]) for g in route['gates']];self.assertTrue(all(a<b for a,b in zip(ds,ds[1:])));self.assertLess(ds[-1],c.finish)
        for p,e in zip(pts,r['_edges']):
            for k in (-1.5,0,1.5):self.assertFalse(coast_water(s,p[0]+e[0]*k,p[2]+e[1]*k))
        def ccw(a,b,c):return (b[0]-a[0])*(c[2]-a[2])-(b[2]-a[2])*(c[0]-a[0])
        for i,a in enumerate(pts):
            b=pts[(i+1)%len(pts)]
            for j in range(i+2,len(pts)):
                if (j+1)%len(pts)==i:continue
                p,q=pts[j],pts[(j+1)%len(pts)];self.assertFalse(ccw(a,b,p)*ccw(a,b,q)<0 and ccw(p,q,a)*ccw(p,q,b)<0)
    def test_bridge_tunnel_and_road_bed(self):
        s=self.coast;r=s['roads'][0];self.assertTrue(r['_bridge_segments']);self.assertTrue(s['_corridor_cells'])
        for x in (225,235,250,265,275):
            self.assertAlmostEqual(road_info(s,x,760)[0],8.,places=5);self.assertLess(height_at(s,x,760),0.) if 235<=x<=265 else None
        for z in (310,330,350,370,390):
            for x in (516,520,524):
                y,_,_,_,_,outside,_=road_info(s,x,z);self.assertFalse(outside);self.assertAlmostEqual(y,12.,places=5)
                self.assertFalse(collide(s,x,z,x,z,y,0,0)[-1])
            self.assertTrue(collide(s,527.35,z,526,z,12.,1.,0.)[-1])
        for i,(x,y,z,dx,dy,dz,l2,_) in enumerate(r['_segments']):
            if i in r['_bridge_segments']:continue
            for u in (-4.,0.,4.):
                a,b=x+dx*.5+u*dz/math.sqrt(l2),z+dz*.5-u*dx/math.sqrt(l2)
                self.assertLessEqual(height_at(s,a,b),road_info(s,a,b)[0]+1e-6)
    def test_landmark_clearance(self):
        counts={}
        for s in self.stages:
            counts[s['id']]=0
            for p in s['scenery']:
                if not p.get('landmark'):continue
                counts[s['id']]+=1;r=prop_radius(p);self.assertGreaterEqual(road_clearance(s,p['x'],p['z'],r,7.),-1e-7)
                self.assertAlmostEqual(p['y'],height_at(s,p['x'],p['z']))
                self.assertFalse(coast_water(s,p['x'],p['z']))
        self.assertGreaterEqual(counts['adriatic_gp'],45)
        for k in ('polygon','mountain','lovcen','skadar','moraca','extreme_trail'):self.assertGreater(counts[k],0)
    def test_coastal_solo_rivals(self):
        s=self.coast
        for profile in ('ARCADE','BALANCED'):
            f=RaceField(s,s['routes'][0],'duster',3,1)
            for tick in range(60*150):
                f.step(STEP,(tick+1)*STEP,profile)
                if all(c.finished is not None for c in f.cars):break
            self.assertTrue(all(c.finished is not None for c in f.cars))
    def test_coastal_lan(self):
        s=self.coast
        a=options(['--host','--stage','adriatic_gp','--players','2']);a.port=0
        h=Host(s,a,bind='127.0.0.1');self.addCleanup(h.close)
        c=Client(options(['--join','127.0.0.1','--port',str(h.port),'--car','golf']));self.addCleanup(c.close)
        now=time.monotonic()
        for i in range(10):c.poll(now+i*.05);h.poll(now+i*.05)
        self.assertEqual(c.settings['track_hash'],track_hash(s));self.assertEqual(c.settings['stage'],'adriatic_gp');self.assertTrue(h.start())
        for i in range(120):
            t=now+.6+i*STEP;c.advance(VehicleCommand(.8),STEP,t);h.advance(VehicleCommand(.7),STEP,t)
        c.poll(now+2.6);self.assertTrue(c.started);self.assertEqual(len(c.rows),2);self.assertGreater(c.tick,90)
        for i in range(4):
            x,y,z,yaw=spawn(s,i);self.assertFalse(road_info(s,x,z)[5]);self.assertAlmostEqual(y,3.)
