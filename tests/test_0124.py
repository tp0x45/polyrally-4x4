import unittest
from types import SimpleNamespace
from cockpit import Cockpit,layout
from vehicles import VEHICLES
from visibility import RoadOccluders,supported_prop

class VisibilityTests(unittest.TestCase):
    def test_envelope_only_grounded(self):
        b=((230,2,0),3); camera=(0,4,0)
        self.assertFalse(supported_prop({'type':'spruce'},b,camera,208))
        self.assertTrue(supported_prop({'type':'spruce'},b,camera,240))
        self.assertTrue(supported_prop({'type':'structure'},b,camera,208))
        self.assertTrue(supported_prop({'type':'gate'},None,camera,208))
    def test_opaque_quad_hides_only_complete_far_bound(self):
        for reverse in (False,True):
            q=RoadOccluders(100,400,300)
            vertices=[(-10,-10,50),(10,-10,50),(10,10,50),(-10,10,50)]
            q.add(vertices[::-1] if reverse else vertices)
            self.assertTrue(q.hides((0,0,100),2))
            self.assertFalse(q.hides((19,0,100),3))
            self.assertFalse(q.hides((0,0,49),2))
            self.assertFalse(q.hides((0,0,100),13))
    def test_invalid_and_near_quads_retained(self):
        q=RoadOccluders(100,400,300)
        q.add([(-10,-10,0),(10,-10,50),(10,10,50),(-10,10,50)])
        q.add([(-10,-10,50),(10,10,50),(10,-10,50),(-10,10,50)])
        self.assertEqual(q.quads,[])
        self.assertFalse(q.hides((0,0,100),2))

class CockpitCacheTests(unittest.TestCase):
    def test_static_cache_all_cars_and_resolutions(self):
        class Surface:
            def __init__(self,size,*args): self.size=size
            def convert_alpha(self):return self
            def get_width(self):return self.size[0]
            def get_height(self):return self.size[1]
            def blit(self,*args):pass
        class Font:
            def __init__(self,*args,**kwargs):pass
            def render(self,*args):return Surface((20,10))
        def noop(*args,**kwargs):pass
        pg=SimpleNamespace(Surface=Surface,SRCALPHA=1,font=SimpleNamespace(SysFont=Font),draw=SimpleNamespace(line=noop,polygon=noop,rect=noop,circle=noop))
        cp=Cockpit(pg)
        for w,h in ((800,600),(1024,600),(1024,768),(1280,760),(1600,900),(1920,1080)):
            for key,car in VEHICLES.items():
                screen=Surface((w,h));cp.draw(screen,w,h,key,car,0,1000,0,0,False,False,0,'asphalt');cached=cp.static
                cp.draw(screen,w,h,key,car,120,5000,3,.3,True,True,1,'rain')
                self.assertIs(cp.static,cached)
                self.assertEqual(cp.key,(w,h,key))
                self.assertEqual(cached.size,(w,h))
