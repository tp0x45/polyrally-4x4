import ast, math, unittest
from pathlib import Path
from render_perf import road_quad, ProjectionCache
from impact_fx import cached_haze, haze_color, _fog_band

class PerformanceII(unittest.TestCase):
    def test_banked_and_water_decks(self):
        a=(0,3,0); b=(0,4,10); edge=(2,0); bank=math.atan(.2)
        d=road_quad(a,b,edge,edge,bank,bank)
        self.assertAlmostEqual(d[0][1],3.44); self.assertAlmostEqual(d[1][1],2.64)
        self.assertAlmostEqual(d[2][1],3.64)
        wet=road_quad(a,b,edge,edge,0,0,5)
        self.assertTrue(all(p[1]==5.04 for p in wet))
        nxt=road_quad(b,(0,6,20),edge,edge,bank,bank)
        self.assertEqual(d[2],nxt[1]); self.assertEqual(d[3],nxt[0])
    def test_frame_local_projection(self):
        calls=[]; cache=ProjectionCache(lambda p: calls.append(p) or tuple(v+1 for v in p))
        p=(1,2,3); self.assertEqual(cache(p),(2,3,4)); self.assertEqual(cache(p),(2,3,4))
        self.assertEqual(cache.hits,1); self.assertEqual(calls,[p])
        self.assertEqual(ProjectionCache(lambda p:p)(p),p)
    def test_fog_palette_bounded_error(self):
        for strength in (.3,.42):
            for depth in range(0,470):
                a=haze_color((20,80,100),(220,230,240),depth,strength)
                b=cached_haze((20,80,100),(220,230,240),depth,strength)
                self.assertLessEqual(max(abs(x-y) for x,y in zip(a,b)),1)
        self.assertLessEqual(_fog_band.cache_info().currsize,4096)
    def test_near_clipping(self):
        tree=ast.parse((Path(__file__).resolve().parents[1]/'polyrally.py').read_text())
        ns={'NEAR_Z':.55}; funcs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('clip_poly','cam_to_screen')]
        exec(compile(ast.Module(body=funcs,type_ignores=[]),'renderer','exec'),ns)
        clip=ns['clip_poly']; a=((-1,0,2),(1,0,2),(0,1,2))
        self.assertEqual(clip(a,100,200,100),[(150,100),(250,100),(200,50)])
        self.assertEqual(clip(((0,0,.1),(1,1,.2),(2,0,.3)),100,200,100),[])
        self.assertEqual(len(clip(((-1,0,.2),(1,0,2),(0,1,2)),100,200,100)),4)
    def test_audio_pcm_phase_and_range(self):
        import sys, array
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
        from benchmark_audio import synth,state,ROOT
        f=synth(ROOT); s=state(); prev=s.phase
        buf=f(s,'diesel',3200,.8,False); pcm=array.array('h',buf)
        self.assertEqual(len(pcm),882); self.assertTrue(all(-32767<=v<=32767 for v in pcm))
        self.assertNotEqual(s.phase,prev); self.assertEqual(s.cur_rpm,3200); self.assertEqual(s.noise_idx,882)
        f(s,'diesel',2200,.5,True); self.assertEqual(s.noise_idx,1764)
