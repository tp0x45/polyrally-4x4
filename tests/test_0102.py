import math, unittest
from cockpit import THEMES, dial_angle, layout
from impact_fx import impact_event, recent_impacts, camera_shake, samples, haze_color
from replay import ReplayManager
from vehicles import VEHICLES

class CockpitFXTests(unittest.TestCase):
    def test_all_vehicle_themes_and_layout(self):
        self.assertEqual(set(THEMES),set(VEHICLES))
        self.assertEqual(len(set(THEMES.values())),7)
        for w,h in ((800,600),(1024,768),(1280,760),(1920,1080)):
            s,x,y,r=layout(w,h)
            self.assertGreater(x-112*s,0); self.assertLess(x+112*s,w)
            self.assertGreater(y-r,h*.60); self.assertLess(y+r,h-95*s)
    def test_gauge_clamps_and_monotonicity(self):
        self.assertEqual(dial_angle(-1,180),dial_angle(0,180))
        self.assertEqual(dial_angle(999,180),dial_angle(180,180))
        self.assertAlmostEqual(dial_angle(180,180)-dial_angle(0,180),math.radians(270))
        self.assertLess(dial_angle(80,180),dial_angle(90,180))
    def test_impact_threshold_and_kind(self):
        self.assertIsNone(impact_event(0,0,0,0,1.5))
        e=impact_event(0,0,0,0,25)
        self.assertEqual(e[4],1.)
        self.assertEqual(len(samples(e,.1)),11)
        self.assertEqual(len(samples(e,.4)),5)
        self.assertEqual(samples(e,.8),())
        self.assertTrue(all(p[0]=='smoke' for p in samples(impact_event(0,0,0,0,12,'land'),.1)))
    def test_replay_fx_are_deterministic_and_bounded(self):
        r=ReplayManager(120)
        for i in range(80):
            e=impact_event(i,0,0,0,12) if i in (10,30,50) else None
            r.record(i,0,0,0,0,0,0,0,20,2000,2,False,'asphalt',impact=e)
        e=recent_impacts(r.frames,51)
        self.assertEqual(len(e),2); self.assertEqual(e[0][0][0],50)
        self.assertEqual(e,recent_impacts(r.frames,51)); self.assertEqual(camera_shake(e),camera_shake(e))
        self.assertLessEqual(max(abs(v) for v in camera_shake(e)),.015)
        self.assertEqual(camera_shake(recent_impacts(r.frames,79)),(0.,0.))
        self.assertEqual(recent_impacts([], -1),[])
    def test_haze_only_distant(self):
        c=(20,60,100); sky=(200,210,220)
        self.assertEqual(haze_color(c,sky,95,.4),c)
        self.assertEqual(haze_color(c,sky,500,0),c)
        self.assertEqual(haze_color(c,sky,500,.4),(92,120,148))
        self.assertEqual(haze_color(c,sky,500,.4),haze_color(c,sky,355,.4))
