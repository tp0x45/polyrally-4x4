import math, unittest
from render_perf import blend_pose, blend_rivals, sphere_visible, lod_level, FrameMonitor, prop_bounds
from replay import ReplayManager
from vehicle_lod import simplified_body
from vehicles import VEHICLES

class PresentationTests(unittest.TestCase):
    def test_pose_interpolates_short_arc(self):
        a=(0,0,0,math.pi-.1,0,0,0,0); b=(2,0,0,-math.pi+.1,0,0,1,1)
        p=blend_pose(a,b,.5)
        self.assertAlmostEqual(p[0],1); self.assertAlmostEqual(p[3],math.pi); self.assertEqual(p[6],.5)
        self.assertEqual(blend_pose(a,(100,*b[1:]),.5),(100,*b[1:]))
    def test_rival_identity(self):
        a=('niva',0,0,0,0,0,0,0,0,False,False); b=('niva',2,0,0,0,0,0,0,0,True,False)
        self.assertEqual(blend_rivals((a,),(b,),.5)[0][1],1)
        self.assertEqual(blend_rivals((),(b,),.5),(b,))
    def test_frustum_conservative(self):
        self.assertTrue(sphere_visible((0,0,10),1,400,400,264,336))
        self.assertTrue(sphere_visible((11,0,10),1,400,400,264,336))
        self.assertFalse(sphere_visible((20,0,10),1,400,400,264,336))
        self.assertFalse(sphere_visible((0,0,-10),1,400,400,264,336))
        self.assertFalse(sphere_visible((0,20,10),1,400,400,264,336))
        self.assertTrue(sphere_visible((0,0,0),2,400,400,264,336))
    def test_lod_hysteresis(self):
        self.assertEqual(lod_level(130,True),0)
        self.assertEqual(lod_level(120,True,0),0)
        self.assertEqual(lod_level(120,True,1),1)
        self.assertEqual(lod_level(15,True,1),2)
        for key,model in VEHICLES.items():
            faces,masks=simplified_body(key)
            self.assertEqual(len(faces),20); self.assertEqual(len(masks),20)
            self.assertTrue(all(mat in model['palette'] for pts,mat in faces))
            self.assertTrue(all(len(pts)==4 for pts,mat in faces))
    def test_fractional_replay_and_reverse(self):
        r=ReplayManager()
        for x in range(4): r.record(x,0,0,0,0,0,0,0,0,950,1,False,'asphalt')
        r.start_playback(); r.rate=.5
        self.assertAlmostEqual(r.step(1/60)[0],.5)
        r.rate=-.5; self.assertEqual(r.step(1/60)[0],0)
        self.assertEqual(r.frames[1][0],1)
    def test_frame_metrics(self):
        m=FrameMonitor()
        for i in range(180): m.begin(i*.02)
        self.assertAlmostEqual(m.summary[0],20); self.assertAlmostEqual(m.summary[1],20); self.assertAlmostEqual(m.summary[2],50)
        m.reset(); self.assertFalse(m.frames)
