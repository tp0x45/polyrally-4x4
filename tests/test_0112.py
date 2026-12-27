import tempfile, unittest, math
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from broadcast import BroadcastDirector,save_screenshot

class BroadcastTests(unittest.TestCase):
    def setUp(self):
        self.stage={'tv_cams':[(20,4,20),(-15,3,40)]}; self.ground=lambda st,x,z:0.; self.player=(0,0,0,0,0); self.rival=('golf',3,0,12,0,0,0,0,0,False,False)
    def test_live_trackside_hold(self):
        d=BroadcastDirector(); a=d.update(self.stage,self.player,(),0,.016,False,self.ground)
        b=d.update(self.stage,(0,0,8,0,0),(),.1,.1,False,self.ground)
        self.assertEqual(a.name,'TRACKSIDE'); self.assertEqual(a.position,b.position); self.assertNotEqual(a.yaw,b.yaw)
    def test_battle_and_pause(self):
        d=BroadcastDirector(); a=d.update(self.stage,self.player,(self.rival,),0,.016,True,self.ground)
        b=d.update(self.stage,self.player,(self.rival,),0,0.,True,self.ground)
        self.assertEqual(a.name,'BATTLE'); self.assertEqual(a,b)
    def test_stunt_and_rewind(self):
        d=BroadcastDirector(); a=d.update(self.stage,(0,5,0,0,math.pi),(),5,.016,True,self.ground)
        self.assertEqual(a.name,'STUNT'); b=d.update(self.stage,self.player,(),0,.016,True,self.ground); self.assertEqual(b.name,'TRACKSIDE')
    def test_aerial_and_ground_clearance(self):
        d=BroadcastDirector(); a=d.update(self.stage,self.player,(),6,.016,True,lambda *args:30.)
        self.assertEqual(a.name,'AERIAL'); self.assertGreaterEqual(a.position[1],31.5); self.assertTrue(math.isfinite(a.pitch))
    def test_screenshot(self):
        pg=SimpleNamespace(image=SimpleNamespace(save=lambda screen,path:Path(path).write_bytes(b'fake PNG')))
        with tempfile.TemporaryDirectory() as folder:
            p=save_screenshot(pg,None,folder,datetime(2026,1,1)); self.assertTrue(p.is_file()); self.assertEqual(p.suffix,'.png')
            pg.image.save=lambda *a: (_ for _ in ()).throw(OSError('test')); self.assertIsNone(save_screenshot(pg,None,folder))
