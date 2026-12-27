"""Banking and single-loop Park III checks independent of graphics libraries."""
import math, unittest
from world import get_all_stages
from banking import lateral_gravity, crossfall
from terrain import road_info, height_at
from render_perf import road_quad
from vehicle_dynamics import VehicleState, VehicleConfig, VehicleCommand, step_vehicle
from physics import STEP
from lan import track_hash
from stunts import stunt_world

class BankedRoadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.speedway,cls.park=get_all_stages()[:2]
    def test_two_banks_and_smooth_transitions(self):
        r=self.speedway['roads'][0]; b=r['banks']; self.assertEqual(len(b),len(r['points']))
        self.assertAlmostEqual(min(b),-math.radians(25)); self.assertEqual(b[0],0.)
        self.assertEqual(sum(x==0 and y<0 for x,y in zip(b,b[1:])),2)
        self.assertLess(max(abs(x-y) for x,y in zip(b,b[1:])),math.radians(5.))
        for k in (0,1,2):
            self.assertGreaterEqual(self.speedway['routes'][0]['gates'][k][-1],r['width']/2)
    def test_geometry_and_gravity_sign(self):
        s=self.speedway;r=s['roads'][0];i=r['banks'].index(min(r['banks']));a,b=r['points'][i:i+2]
        x,y,z,dx,dy,dz,l2,_=r['_segments'][i];x+=dx*.5;z+=dz*.5;length=math.sqrt(l2);rx,rz=dz/length,-dx/length
        left=road_info(s,x-rx*4,z-rz*4);right=road_info(s,x+rx*4,z+rz*4)
        self.assertFalse(left[5] or right[5]);self.assertGreater(left[0]-right[0],3.5)
        self.assertGreater(lateral_gravity(left[4],0,'BALANCED'),0.)
        self.assertLess(lateral_gravity(left[4],math.pi,'BALANCED'),0.)
        self.assertAlmostEqual(lateral_gravity(0,0,'BALANCED'),0.)
        for u in (-4,0,4):
            px,pz=x+rx*u,z+rz*u;self.assertLess(height_at(s,px,pz),road_info(s,px,pz)[0])
        deck=road_quad(a,b,r['_edges'][i],r['_edges'][i+1],r['banks'][i],r['banks'][i+1]);self.assertGreater(deck[1][1],deck[0][1])
        self.assertIn((0,i),s['_corridor_shoulders'])
    def test_full_dynamics_crossfall(self):
        s=self.speedway;r=s['roads'][0];i=r['banks'].index(min(r['banks']));x,y,z,dx,dy,dz,l2,_=r['_segments'][i];x+=dx*.5;z+=dz*.5
        floor,_,_,_,bank,_,yaw=road_info(s,x,z); rx,rz=math.cos(yaw),-math.sin(yaw)
        # Same initial slide and command; bank downhill component reduces outward slip.
        cfg=VehicleConfig('golf','BALANCED');a=VehicleState(x,floor,z,yaw);b=VehicleState(x,floor,z,yaw)
        for v in (a,b):v.vx=math.sin(yaw)*12-rx*4;v.vz=math.cos(yaw)*12-rz*4;v.speed=12
        flat=dict(s,banked_road=False)
        cmd=VehicleCommand(handbrake=1.)
        step_vehicle(a,cfg,s,cmd,STEP);step_vehicle(b,cfg,flat,cmd,STEP)
        self.assertGreater((a.vx-b.vx)*rx+(a.vz-b.vz)*rz,.025)
        self.assertTrue(all(math.isfinite(v) for v in a.pose()))
    def test_revision_hash_includes_banks(self):
        s=self.speedway;r=s['roads'][0];other=dict(s,roads=[dict(r,banks=[0.]*len(r['banks']))]);self.assertNotEqual(track_hash(s),track_hash(other))
    def test_park_has_no_crossings(self):
        s=self.park;r=s['roads'][0];self.assertEqual(len(s['roads']),1);self.assertTrue(r['loop']);self.assertTrue(s['routes'][0]['free']);self.assertTrue(s['routes'][1]['strict']);self.assertIn('_map_overview',s)
        pts=[(x,z) for x,_,z in r['points']];n=len(pts)
        def ccw(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        for i in range(n):
            a,b=pts[i],pts[(i+1)%n]
            for j in range(i+2,n):
                if (j+1)%n==i:continue
                c,d=pts[j],pts[(j+1)%n]
                self.assertFalse(ccw(a,b,c)*ccw(a,b,d)<0 and ccw(c,d,a)*ccw(c,d,b)<0)
        for stunt in s['loops']:
            x,z=stunt_world(stunt,stunt['x'],stunt['z']);self.assertFalse(road_info(s,x,z)[5])
