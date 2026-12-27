"""Mountain content regressions (no SDL required)."""
import json, math, unittest
from pathlib import Path
from world import get_all_stages
from terrain import height_at, road_info, nearest_road, river_distance, road_clearance
from rivals import RaceField, Course
from physics import STEP

ROOT=Path(__file__).resolve().parents[1]

def metrics(points):
    seg=[(math.hypot(b[0]-a[0],b[2]-a[2]),b[1]-a[1],math.atan2(b[0]-a[0],b[2]-a[2])) for a,b in zip(points,points[1:])]
    grades=[dy/d for d,dy,_ in seg]
    curv=[abs(math.remainder(b[2]-a[2],math.tau))/((a[0]+b[0])/2) for a,b in zip(seg,seg[1:])]
    return sum(s[0] for s in seg),min(grades),max(grades),max(curv)

class MountainRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stages=get_all_stages()
        cls.mountains={s['id']:s for s in cls.stages if s['id'] in ('mountain','moraca')}
        cls.baseline=json.loads((ROOT/'docs/data/mountain_v0_10_5.json').read_text())
    def test_revision_and_grade_changes(self):
        self.assertEqual(set(self.mountains),{'mountain','moraca'})
        for key,s in self.mountains.items():
            r=s['roads'][0]; length,down,up,curve=metrics(r['points']); old=metrics(self.baseline[key])
            self.assertGreater(up,old[2]+.12); self.assertGreater(up,.20); self.assertLess(up,.31)
            self.assertLess(down,-.12); self.assertGreater(down,-.31)
            self.assertGreater(length,old[0]*.85)
            self.assertLess(curve,1/10)
            if key=='mountain': self.assertGreater(curve,old[3]*1.5)
            else:
                # The east-bank sector is more technical, independent of the preserved bridge turn.
                self.assertGreater(metrics(r['points'][204:])[3],metrics(self.baseline[key][204:])[3]*2)
    def test_centerline_contact_and_cameras(self):
        for s in self.mountains.values():
            for x,y,z in s['roads'][0]['points']:
                info=road_info(s,x,z); self.assertFalse(info[5]); self.assertAlmostEqual(info[0],y,places=2)
            for x,y,z in s['tv_cams']: self.assertGreaterEqual(y,height_at(s,x,z)+2.5-1e-7)
    def test_portals_and_river_crossing(self):
        s=self.mountains['moraca']; r=s['roads'][0]
        for center,y,half in [(320,8,38),(1380,24,45)]:
            for z in range(center-half,center+half+1):
                info=road_info(s,0,z); self.assertAlmostEqual(info[0],y,places=2); self.assertFalse(info[5]); self.assertAlmostEqual(info[-1],0,places=2)
        for i,(x,y,z) in enumerate(r['points']):
            if river_distance(s,x,z)<s['river'][2]:
                self.assertIn(i,r['_bridge_segments']); self.assertGreater(y-height_at(s,x,z),0)
        self.assertGreater(road_info(s,130,2000)[0]-height_at(s,130,2000),20)
    def test_rail_clearance(self):
        for s in self.mountains.values():
            for p in s['scenery']:
                if not p.get('roadside_rail'): continue
                for face,_ in p['faces']:
                    for x,_,z in face: self.assertGreaterEqual(road_clearance(s,x,z,.2,.2),0)
    def test_rivals_balanced(self):
        for s in self.mountains.values():
            f=RaceField(s,s['routes'][0],'duster',3,1)
            for i in range(60*300):
                f.step(STEP,(i+1)*STEP,'BALANCED')
                if all(c.finished is not None for c in f.cars): break
            self.assertTrue(all(c.finished is not None for c in f.cars),s['id'])
