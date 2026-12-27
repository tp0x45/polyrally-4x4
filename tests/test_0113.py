import unittest, math
from world import get_all_stages
from terrain import road_clearance,height_at
from visual_design import THEMES,menu_layout,overview,sign_faces

class VisualPolishTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.stages=get_all_stages()
    def test_layout_all_resolutions(self):
        for w,h in [(800,600),(1024,600),(1280,760),(1600,900),(1920,1080)]:
            l=menu_layout(w,h); m=l['margin']; x,y,rw,rh=l['garage']; rx,ry,mw,mh=l['route']
            self.assertGreaterEqual(l['step'],19)
            self.assertLessEqual(10+16*l['step'],l['panel_h'])
            self.assertLessEqual(l['top']+l['panel_h']+l['gap']+l['spec'],h-m)
            self.assertGreater(x,m+l['left']); self.assertLessEqual(x+rw,w-m)
            self.assertEqual(y+rh+l['gap'],ry); self.assertEqual(ry+mh,h-m)
            self.assertEqual((x,rw),(rx,mw)); self.assertGreater(rh,170)
    def test_map_actual_routes(self):
        self.assertEqual({s['id'] for s in self.stages},set(THEMES))
        for s in self.stages:
            paths,start,finish,length=overview(s,134,124)
            self.assertEqual(len(paths),len(s['roads']))
            self.assertGreater(length,500)
            for p in [start,finish]+[p for path,_ in paths for p in path]:
                self.assertTrue(5<=p[0]<=129 and 5<=p[1]<=119,(s['id'],p))
    def test_sign_clearance_and_collision(self):
        for s in self.stages:
            signs=[p for p in s['scenery'] if p['type']=='turn_sign']
            if s['id'] in ('mountain','lovcen','moraca','adriatic_gp','skadar','polygon'): self.assertTrue(1<=len(signs)<=6)
            else: self.assertFalse(signs)
            for p in signs:
                self.assertAlmostEqual(p['y'],height_at(s,p['x'],p['z']))
                self.assertIn(p['direction'],(-1,1))
                self.assertAlmostEqual(math.hypot(p['dx'],p['dz']),1.)
                for face,_ in sign_faces(p):
                    for x,y,z in face: self.assertGreaterEqual(road_clearance(s,x,z,0,.4),0)
                self.assertFalse(any(abs(x-p['x'])<1e-5 and abs(z-p['z'])<1e-5 for x,z,*_ in s['solids']))
