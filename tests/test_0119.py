"""Presentation-only regression tests; no SDL dependency."""
import math, unittest, ast
from pathlib import Path
from types import SimpleNamespace
from render_perf import mesh_bound, prepared_spruce, face_facing
from tools.analyze_performance import summarize
from world import get_all_stages

class Polish119Tests(unittest.TestCase):
    def test_mesh_bounds_cover_all_geometry(self):
        for stage in get_all_stages():
            for p in stage['scenery']:
                if p['type']!='structure': continue
                center,r=mesh_bound(p)
                for k in ('faces','faces_far','bridge_shell','bridge_piers'):
                    for face,_ in p.get(k,()):
                        self.assertTrue(all(math.dist(center,v)<=r for v in face))
        self.assertIsNone(mesh_bound({}))

    def test_cached_tree_facing_matches_original(self):
        prop=dict(x=90.,y=21.,z=100.,h=8.,r=2.5)
        faces=prepared_spruce(prop)
        self.assertEqual(len(faces),4)
        for k,(face,plane,light) in enumerate(faces):
            self.assertEqual(light,k in (0,3))
            a,b,c=face; u=[b[i]-a[i] for i in range(3)]; v=[c[i]-a[i] for i in range(3)]
            n=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
            for ang in range(0,360,15):
                q=(90+50*math.cos(math.radians(ang)),34.,100+50*math.sin(math.radians(ang)))
                old=sum(n[i]*(q[i]-a[i]) for i in range(3))>0
                # Facing exactly on a plane is numerically ambiguous in both implementations.
                if abs(sum(n[i]*(q[i]-a[i]) for i in range(3)))>1e-7:self.assertEqual(face_facing(plane,q),old)

    def test_static_outcodes_preserve_crossing_faces(self):
        src=Path(__file__).resolve().parents[1]/'polyrally.py';tree=ast.parse(src.read_text())
        names={'world_to_cam','cam_to_screen','clip_line','clip_poly','face_normal','draw_static_faces','draw_retro_face'}
        ns={'math':math,'NEAR_Z':.55}; calls=[]
        ns['pygame']=SimpleNamespace(draw=SimpleNamespace(polygon=lambda *a:calls.append(a),line=lambda *a:None))
        exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]),str(src),'exec'),ns)
        screen=SimpleNamespace(get_height=lambda:600)
        # All vertices offscreen, but this triangle crosses the viewport.
        across=([(-20,-2,5),(20,-2,5),(0,20,5)],(1,2,3))
        above=([(-1,20,5),(1,20,5),(0,21,5)],(4,5,6))
        near=([(-1,0,.2),(1,0,5),(0,1,5)],(7,8,9))
        ns['draw_static_faces'](screen,[across,above,near],0,0,0,1,0,1,0,450,400,264)
        self.assertEqual({a[1] for a in calls},{(1,2,3),(7,8,9)})
        self.assertTrue(all(math.isfinite(v) for a in calls for p in a[2] for v in p))

    def test_trace_groups_tail_and_screenshot_exclusion(self):
        def row(i,ms,detail='HIGH',shot='0'):
            return dict(stage='lovcen',detail=detail,sound='ON',camera='2',hud='FULL',opponents='3',frame=str(i),frame_ms=str(ms),screenshot=shot,work_ms='10',audio_restarts=str(i))
        rows=[row(i,16) for i in range(99)]+[row(99,40),row(100,1000,shot='1'),row(101,12,'LOW'),row(102,16)]
        groups=summarize(rows)
        self.assertEqual([g['frames'] for g in groups],[100,1,1]);g=groups[0]
        self.assertEqual(g['p95_ms'],16);self.assertEqual(g['max_ms'],40);self.assertEqual(g['low_1pct_fps'],25)
        self.assertEqual(g['screenshots_excluded'],1);self.assertEqual(g['over_33ms'],1)
        self.assertEqual(summarize(rows,include_screenshots=True)[0]['max_ms'],1000)
        self.assertEqual(len(summarize(rows,skip=1)),1)
