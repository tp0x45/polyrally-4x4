import math, unittest
from world import get_all_stages
from vehicles import VEHICLES, build_wheel_polys
from race import crossed_gate, gate_at
from mesh_edges import normal, edge_masks
from terrain import road_info, inside_polygon, height_at
from physics import longitudinal_step, STEP

class RefinementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.stages=get_all_stages()
    def test_single_course(self):
        s=self.stages[0]; r=s['routes'][0]; road=s['roads'][0]; pts=road['points']
        self.assertEqual(s['id'],'stunt_circuit'); self.assertEqual(len(s['roads']),1)
        self.assertTrue(r['strict'] and r['required_jump'] and r['required_loop'])
        self.assertEqual(len(r['gates']),len(r['splits'])); self.assertGreaterEqual(len(r['gates']),10)
        indices=[pts.index(p) for p in r['splits']]+[pts.index(r['goal'])]
        self.assertEqual(indices,sorted(set(indices)))
        for i,g in zip(indices,r['gates']+[r['finish_gate']]):
            a=(pts[i-1][0],pts[i-1][2]); b=(pts[i+1][0],pts[i+1][2]); self.assertTrue(crossed_gate(g,a,b)); self.assertFalse(crossed_gate(g,b,a))
        self.assertEqual(set(road['seg_surfaces']),{'asphalt','gravel','mud'})
        for i in range(len(pts)-1):
            a,b=pts[i],pts[i+1]; p=[(x+y)*.5 for x,y in zip(a,b)]
            self.assertEqual(road_info(s,p[0],p[2])[2],road['seg_surfaces'][i])
    def test_wrong_way_and_outside_gate(self):
        g=(0.,10.,0.,1.,6.)
        self.assertTrue(crossed_gate(g,(1,8),(1,12)))
        self.assertFalse(crossed_gate(g,(1,12),(1,8)))
        self.assertFalse(crossed_gate(g,(9,8),(9,12)))
        self.assertFalse(crossed_gate(g,(0,8),(0,9)))
    def test_mud_mesh(self):
        s=next(s for s in self.stages if s['id']=='stunts_arena')
        self.assertTrue(s['_mud_patches'])
        for poly in s['_mud_patches']:
            for x,y,z in poly:
                self.assertTrue(any(inside_polygon(p,x,z) for p in s['_mud_polygons']))
                self.assertAlmostEqual(y,height_at(s,x,z)-.075)
        for x,z,r in s['mud_zones']:
            self.assertEqual(road_info(s,x,z)[2],'mud')
    def test_white_duster_and_clean_edges(self):
        self.assertEqual(VEHICLES['duster']['palette']['body'],(236,240,244))
        for car in VEHICLES.values():
            faces=car['faces']+car['detail_faces']; masks=car['wire_high']
            self.assertEqual(len(faces),len(masks)); self.assertLess(sum(map(len,masks)),.85*sum(len(p) for p,m in faces))
            self.assertTrue(all(normal(p)!=(0.,0.,0.) for p,m in faces))
        faces=[([(0,0,0),(0,0,1),(1,0,1),(1,0,0)],'body'), ([(1,0,0),(1,0,1),(2,0,1),(2,0,0)],'body')]
        self.assertEqual(sum(map(len,edge_masks(faces))),6)
    def test_wheel_normals(self):
        for pts,m in build_wheel_polys(0,.35,0,.35,.24,0,0,12):
            if m=='tire_tread':
                n=normal(pts); y=sum(p[1] for p in pts)/len(pts)-.35; z=sum(p[2] for p in pts)/len(pts)
                self.assertGreater(n[1]*y+n[2]*z,0)
    def test_braking(self):
        c=VEHICLES['duster']; v=100/3.6; distances={}
        for profile in ('ARCADE','BALANCED'):
            speed=v; d=0.
            while speed>0:
                next_v=longitudinal_step(speed,1,0,1,0,c,c['max_kmh']/3.6,1,.014,False,False,profile,0,True)
                d+=(speed+next_v)*.5*STEP; speed=next_v
            distances[profile]=d
        self.assertGreater(distances['ARCADE'],25); self.assertGreater(distances['BALANCED'],distances['ARCADE'])
        self.assertLess(distances['BALANCED'],50)
