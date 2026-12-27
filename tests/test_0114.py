import csv, math, tempfile, unittest
from stability import clip_code, deck_planes, deck_visible, PerformanceCapture
from render_perf import FrameMonitor

class StabilityTests(unittest.TestCase):
    def test_frustum_rejection(self):
        code=lambda p:clip_code(p,400,400,264,336)
        self.assertEqual(code((0,0,10)),0)
        for tri in (((20,0,10),(21,1,10),(22,-1,10)),((0,0,-2),(1,0,-1),(-1,0,.2)),((0,20,10),(1,18,10),(2,17,10))):
            a,b,c=map(code,tri); self.assertTrue(a&b&c)
        a,b,c=map(code,((-20,0,10),(20,0,10),(0,20,10)))
        self.assertFalse(a&b&c) # all vertices outside, triangle crosses view
    def test_road_face_orientation(self):
        q=((-3,0,0),(3,0,0),(3,5,20),(-3,5,20))
        for pts in (q,q[::-1]):
            planes=deck_planes(pts)
            self.assertTrue(deck_visible(planes,(0,7,10)))
            self.assertFalse(deck_visible(planes,(0,0,10)))
            self.assertTrue(deck_visible(planes,(0,2.5,10)))
    def test_frame_tail(self):
        m=FrameMonitor(); now=0.; m.begin(now)
        for dt in [16]*176+[26,34,40,80]:
            now+=dt/1000; m.begin(now)
        # Refresh sampled summary without losing the spikes.
        for i in range(14): now+=.016; m.begin(now)
        p99,maximum,a,b=m.tail
        self.assertAlmostEqual(p99,40); self.assertAlmostEqual(maximum,80)
        self.assertEqual((a,b),(4,3)); m.reset(); self.assertEqual(m.tail,(0,0,0,0))
    def test_csv_bounded_and_export(self):
        c=PerformanceCapture(); c.LIMIT=2; c.append({'frame':0}); self.assertFalse(c.rows)
        c.start()
        for i in range(3): c.append({'frame':i,'stage':'speedway','frame_ms':16+i})
        self.assertEqual(len(c.rows),2)
        with tempfile.TemporaryDirectory() as d:
            p=c.stop(d); self.assertFalse(c.active)
            with p.open() as f: rows=list(csv.DictReader(f))
            self.assertEqual([r['frame'] for r in rows],['0','1'])
            self.assertEqual(rows[1]['frame_ms'],'17'); self.assertFalse(c.rows)
