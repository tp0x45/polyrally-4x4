import math, unittest
from world import get_all_stages
from terrain import road_info,height_at,coast_water,river_distance
from race import crossed_gate
from stunts import loop_pose,loop_lane,loop_entry,loop_faces,BRANCH_ANGLE,stunt_local,stunt_world,stunt_yaw

class ScenicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.stages=get_all_stages()
    def test_split_loop_geometry(self):
        for s in self.stages:
            for lp in s.get('loops',[]):
                lane,w=loop_lane(lp); x,z,y=lp['x'],lp['z'],lp['y_base']
                start=loop_pose(lp,0); finish=loop_pose(lp,math.tau,exit_right=True)
                self.assertAlmostEqual(stunt_local(lp,start[0],start[2])[0],x-lane); self.assertAlmostEqual(stunt_local(lp,finish[0],finish[2])[0],x+lane)
                self.assertAlmostEqual(finish[1],y); self.assertAlmostEqual(stunt_local(lp,finish[0],finish[2])[1],z)
                self.assertLess(math.dist(start,loop_pose(lp,math.tau)),1e-8)
                self.assertEqual(loop_pose(lp,BRANCH_ANGLE),loop_pose(lp,BRANCH_ANGLE,exit_right=True))
                for a in (BRANCH_ANGLE,1.75*math.pi,math.tau):
                    for exit_right in (False,True):
                        self.assertLess(math.dist(loop_pose(lp,a-1e-5,exit_right=exit_right),loop_pose(lp,a,exit_right=exit_right)),.001)
                self.assertIsNone(loop_entry(lp,stunt_world(lp,x+lane,z-1),stunt_world(lp,x+lane,z+.5),y,stunt_yaw(lp),25))
                self.assertTrue(loop_entry(lp,stunt_world(lp,x-lane,z-1),stunt_world(lp,x-lane,z+.5),y,stunt_yaw(lp),25)[1])
                self.assertLess(len(loop_faces(lp,16)),len(loop_faces(lp,32)))
                self.assertTrue(all(math.isfinite(v) for face,col in lp['faces'] for pt in face for v in pt))
    def test_canyon_course(self):
        s=next(st for st in self.stages if st['id']=='moraca'); road=s['roads'][0]; pts=road['points']; r=s['routes'][0]
        length=sum(math.dist(a,b) for a,b in zip(pts,pts[1:])); self.assertTrue(3500<length<4000)
        self.assertTrue(r['strict']); self.assertFalse(r.get('required_loop')); self.assertFalse(r.get('required_jump'))
        for p,g in zip(r['splits']+[r['goal']],r['gates']+[r['finish_gate']]):
            i=pts.index(p); a=pts[i-1]; b=pts[min(i+1,len(pts)-1)]
            self.assertTrue(crossed_gate(g,(a[0],a[2]),(b[0],b[2])))
            self.assertFalse(crossed_gate(g,(b[0],b[2]),(a[0],a[2])))
        self.assertGreater(road_info(s,130,2000)[0]-height_at(s,130,2000),20)
        self.assertAlmostEqual(river_distance(s,130,2000),0)
        for z,y in ((320,8),(1380,24)):
            self.assertAlmostEqual(road_info(s,0,z)[0],y,places=1)
        self.assertTrue(all(not road_info(s,p[0],p[2])[5] for p in pts))
    def test_scenic_surfaces(self):
        s=next(s for s in self.stages if s['id']=='mountain'); road=s['roads'][0]
        self.assertEqual(set(road['seg_surfaces']),{'snow','rain'})
        for i in (12,50,110,150,190):
            p,q=road['points'][i:i+2]; self.assertEqual(road_info(s,(p[0]+q[0])/2,(p[2]+q[2])/2)[2],road['seg_surfaces'][i])
        s=next(s for s in self.stages if s['id']=='adriatic_gp')
        self.assertTrue(coast_water(s,-90,350)); self.assertFalse(coast_water(s,0,350))
        self.assertFalse(any(coast_water(s,p[0],p[2]) for p in s['roads'][0]['points']))
