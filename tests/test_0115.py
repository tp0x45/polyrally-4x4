import math, unittest
from world import get_all_stages
from terrain import collide, height_at, road_info, road_clearance, prop_radius
from render_perf import road_quad
from world_integrity import Recovery, safe_pose, shoulder_faces, ordinary_road_visible, terrain_occludes, collider_outlines
from stunts import ramp_sample, ramp_launch, ramp_height, ramp_faces, loop_pose, loop_faces, loop_entry, loop_wrong_entry, loop_lane, stunt_world, stunt_local, stunt_forward, stunt_velocity

class WorldIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stages=get_all_stages(); cls.by_id={s['id']:s for s in cls.stages}
    def test_box_contact_matches_footprint(self):
        stage={'box_solids':[(0,0,4,2,0,3)]}
        # Long wall near corner; no false collision outside rounded footprint.
        x,z,vx,vz,hit=collide(stage,3.9,2.3,3.9,3.5,0,0,-10)
        self.assertTrue(hit); self.assertAlmostEqual(z,2.85); self.assertGreater(vz,0)
        self.assertFalse(collide(stage,4.8,2.8,5,3,0,-1,-1)[-1])
        self.assertFalse(collide(stage,0,0,0,0,5,0,0)[-1])
        self.assertEqual(len(list(collider_outlines(stage))),1)
    def test_scenery_clearance(self):
        for s in self.stages:
            for p in s['scenery']:
                r=prop_radius(p)
                if r is not None: self.assertGreaterEqual(road_clearance(s,p['x'],p['z'],r),-1e-8,(s['id'],p['type']))
            for x,z,w,d,y,h in s['box_solids']:
                self.assertGreaterEqual(road_clearance(s,x,z,math.hypot(w,d)),0)
    def test_recovery_anchor_and_traffic(self):
        s=self.by_id['lovcen']; pts=s['roads'][0]['points']; start=(*pts[0],0.)
        r=Recovery(start); chosen=[]
        for x,y,z in pts[20:90:15]:
            pose=safe_pose(s,x,y,z,0.)
            if pose is not None:
                r.observe(s,(x,y,z,0.),0.,False,.25); chosen.append(pose)
        self.assertGreaterEqual(len(r.anchors),2)
        self.assertFalse(r.observe(s,(10000,0,10000,0),0.,True,1.))
        self.assertFalse(r.observe(s,(10000,0,10000,0),0.,False,.25))
        self.assertTrue(any(r.observe(s,(10000,0,10000,0),0.,False,.25) for _ in range(10)))
        last=r.anchors[-1]
        restored=r.recover((last[:3],)); self.assertIsNotNone(restored); self.assertNotEqual(restored,last)
        self.assertEqual(r.anchors[-1],restored); self.assertEqual(r.count,1); self.assertEqual(r.lost_time,0.)
    def test_recovery_limits_and_hazard(self):
        s=self.stages[0]; r=Recovery((0,0,0,0))
        self.assertTrue(r.observe(s,(0,-600,0,0),-100,True,.01))
        self.assertTrue(r.observe(s,(float('nan'),0,0,0),0,False,.01))
        self.assertIsNone(r.recover(((0,0,0),)))
        rp=s['ramps'][0]; x,z=rp['x'],rp['z_start']; y=road_info(s,x,z)[0]
        self.assertIsNone(safe_pose(s,x,y,z,0.))
        self.assertIsNone(safe_pose(s,0,0,0,0.,airborne=True))
    def test_shoulder_seam_and_distance(self):
        s=self.by_id['lovcen']; road=s['roads'][0]; a,b=road['points'][35:37]; e1,e2=road['_edges'][35:37]
        deck=road_quad(a,b,e1,e2); faces=shoulder_faces(s,deck,(e1,e2))
        self.assertEqual(faces[0][:2],(deck[0],deck[3])); self.assertEqual(faces[1][:2],(deck[1],deck[2]))
        for face in faces:
            for x,y,z in face[2:]: self.assertAlmostEqual(y,height_at(s,x,z)-.08)
        self.assertTrue(ordinary_road_visible(70**2,10,128)); self.assertFalse(ordinary_road_visible(120**2,10,128))
    def test_conservative_occlusion(self):
        s={'_heights':{(i,j):20 for i in range(-5,6) for j in range(-5,10)}}
        c=(0,2,0); b=((0,3,100),3)
        self.assertTrue(terrain_occludes(s,c,b,208))
        self.assertFalse(terrain_occludes(s,c,((0,50,100),3),208))
        self.assertFalse(terrain_occludes(s,c,b,128))
        s['_heights'].clear(); self.assertFalse(terrain_occludes(s,c,b,208))
    def test_rotated_ramp(self):
        base=self.stages[0]['ramps'][0]
        for angle in (0.,.7,math.pi,-1.2):
            rp=dict(base,yaw=angle); x,z=stunt_world(rp,rp['x'],rp['z_start']+12)
            self.assertAlmostEqual(stunt_local(rp,x,z)[1],rp['z_start']+12)
            self.assertAlmostEqual(ramp_sample(rp,x,z)[0],ramp_height(base,rp['z_start']+12))
            for face,_ in ramp_faces(rp)[:36:3]:
                for x,y,z in face: self.assertAlmostEqual(y,ramp_height(base,stunt_local(rp,x,z)[1]))
            a,b=(stunt_world(rp,rp['x'],rp['z_end']+d) for d in (-1,1))
            self.assertGreater(ramp_launch(rp,a,b,rp['y_base']+rp['height']),0)
            self.assertIsNone(ramp_launch(rp,b,a,rp['y_base']+rp['height']))
            vx,vz=stunt_forward(rp,20); lat,fwd=stunt_velocity(rp,vx,vz); self.assertAlmostEqual(lat,0); self.assertAlmostEqual(fwd,20)
    def test_rotated_loop(self):
        base=self.stages[0]['loops'][0]; lane,_=loop_lane(base)
        for angle in (0.,math.pi/2,math.pi,-.7):
            lp=dict(base,yaw=angle); x,z,y=lp['x'],lp['z'],lp['y_base']
            left=[stunt_world(lp,x-lane,z+d) for d in (-1,1)]
            right=[stunt_world(lp,x+lane,z+d) for d in (-1,1)]
            self.assertTrue(loop_entry(lp,*left,y,angle,25)[1]); self.assertTrue(loop_wrong_entry(lp,*right,y,angle,25))
            self.assertIsNone(loop_entry(lp,*left[::-1],y,angle+math.pi,25))
            for a in (0.,.5,math.pi,math.tau):
                px,py,pz=loop_pose(base,a); xx,yy,zz=loop_pose(lp,a)
                self.assertAlmostEqual(py,yy); self.assertLess(math.dist(stunt_world(lp,px,pz),(xx,zz)),1e-8)
            original=loop_faces(base); rotated=loop_faces(lp); self.assertEqual(len(original),len(rotated))
            for (a,c),(b,d) in zip(original,rotated):
                self.assertEqual(c,d)
                for (px,py,pz),(xx,yy,zz) in zip(a,b):
                    self.assertAlmostEqual(py,yy); self.assertLess(math.dist(stunt_world(lp,px,pz),(xx,zz)),1e-8)
