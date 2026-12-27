"""Exercise real projection/draw helpers without importing SDL or mutating sys.modules."""
import ast
import math
from pathlib import Path
from types import SimpleNamespace
import unittest

class RenderModeTests(unittest.TestCase):
    def setUp(self):
        self.calls=[]
        def polygon(screen,color,points,width=0):
            self.assertGreaterEqual(len(points),3)
            self.assertTrue(all(math.isfinite(v) for p in points for v in p))
            self.calls.append(('polygon',color,width))
        def line(screen,color,a,b,width=1):
            self.assertTrue(all(math.isfinite(v) for p in (a,b) for v in p))
            self.calls.append(('line',color,width))
        tree=ast.parse((Path(__file__).resolve().parents[1]/'polyrally.py').read_text())
        names={'world_to_cam','cam_to_screen','clip_line','clip_poly','face_normal','shade_color','draw_solid_box','draw_static_faces','draw_retro_face'}
        subset=ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[])
        self.ns={'math':math,'NEAR_Z':.55,'LIGHT_DIR':(.42,.80,.42),'pygame':SimpleNamespace(draw=SimpleNamespace(polygon=polygon,line=line))}
        exec(compile(subset,'polyrally.py','exec'),self.ns)
    def test_box_all_modes(self):
        for mode in (0,1,2):
            with self.subTest(mode=mode):
                self.calls.clear()
                self.ns['draw_solid_box'](None,0,0,8,4,4,3,(160,100,50),(80,70,60),0,5,0,1,0,1,0,450,400,300,mode)
                self.assertTrue(self.calls)
                self.assertEqual(any(k=='line' for k,_,_ in self.calls),mode==1)
                self.assertEqual(any(k=='polygon' and w==0 for k,_,w in self.calls),mode!=2)
    def test_near_clipped_retro_box(self):
        self.ns['draw_solid_box'](None,1,0,1,1,2,3,(160,100,50),(80,70,60),0,5,0,1,0,1,0,450,400,300,1)
        self.assertTrue(any(k=='line' for k,_,_ in self.calls))
    def test_static_triangles_and_quads_all_modes(self):
        faces=[([(-1,0,5),(1,0,5),(0,2,5)],(200,120,40)),([(-1,0,7),(1,0,7),(1,2,7),(-1,2,7)],(100,120,130))]
        for mode in (0,1,2):
            with self.subTest(mode=mode):
                self.calls.clear(); self.ns['draw_static_faces'](None,faces,0,0,0,1,0,1,0,450,400,300,mode)
                self.assertEqual(sum(k=='polygon' for k,_,_ in self.calls),2)
                if mode==1: self.assertEqual(sum(k=='line' for k,_,_ in self.calls),5)
