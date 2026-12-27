"""HUD geometry, translucent panel cache and version compatibility."""
import json
import unittest
from types import SimpleNamespace

from hud import DEFAULT_HUD, Panels, layout
from stability import HUD_MODES
from cockpit import layout as cockpit_layout
from lan import VERSION, packet, decode


class Image:
    def __init__(self, size, flags=0):
        self.size = size
        self.flags = flags
        self.blits = []

    def get_width(self): return self.size[0]
    def get_height(self): return self.size[1]
    def blit(self, image, pos): self.blits.append((image, pos))


class HudTests(unittest.TestCase):
    def test_layout_all_resolutions_and_cameras(self):
        self.assertEqual(HUD_MODES[DEFAULT_HUD], 'MINIMAL')
        for w,h in ((800,600),(1024,600),(1280,760),(1600,900),(1920,1080)):
            for cam in (1,2,3,4):
                with self.subTest(w=w,h=h,cam=cam):
                    q=layout(w,h,cam)
                    self.assertGreaterEqual(q.map_y-q.map_radius,h//2-1)
                    self.assertLess(q.left+q.panel_width,q.map_x-q.map_radius)
                    self.assertLess(q.map_x+q.map_radius,w)
                    self.assertLessEqual(q.map_y+q.map_radius+23,q.bottom)
                    if cam==1:
                        self.assertLess(q.bottom,cockpit_layout(w,h)[2])
                    else:
                        self.assertLess(q.bottom,h)

    def test_panel_fit_and_alpha_cache(self):
        calls=[]
        pg=SimpleNamespace(Surface=Image,SRCALPHA=1,draw=SimpleNamespace(rect=lambda *a,**k:calls.append(a)))
        panels=Panels(pg,limit=2)
        screen=Image((800,600))
        cache=SimpleNamespace(render=lambda font,text,color,width:Image((min(len(text)*8,width),13)))
        rows=[(None,'TIME 42.8s',(255,255,255)),(None,'CP 5/14',(255,255,255))]
        bounds=panels.draw(screen,cache,rows,10,590,500,progress=(.5,(200,200,200)))
        x,y,w,h=bounds
        self.assertEqual(y+h,590);self.assertLess(w,150)
        self.assertEqual(calls[0][1],(12,18,24,165))
        self.assertEqual(screen.blits[0][0].flags,1)
        self.assertIs(panels.background(w,h),screen.blits[0][0])
        panels.background(60,20); panels.background(80,20)
        self.assertEqual(len(panels.cache),2)
        self.assertNotIn((w,h,165),panels.cache)

    def test_long_row_constrained(self):
        pg=SimpleNamespace(Surface=Image,SRCALPHA=1,draw=SimpleNamespace(rect=lambda *a,**k:None))
        cache=SimpleNamespace(render=lambda f,t,c,w:Image((w,13)))
        q=layout(800,600,1)
        bounds=Panels(pg).draw(Image((800,600)),cache,[(None,'x'*200,(255,255,255))],q.left,q.bottom,q.panel_width)
        self.assertLessEqual(bounds[0]+bounds[2],q.map_x-q.map_radius)

    def test_live_version(self):
        self.assertEqual(VERSION,'0.13.3')
        self.assertIsNotNone(decode(packet({'t':'hello'})))
        self.assertIsNone(decode(json.dumps({'t':'hello','v':'0.13.2'}).encode('ascii')))
