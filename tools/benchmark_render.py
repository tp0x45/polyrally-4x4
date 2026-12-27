"""Compare CPU-only static start scenes with the non-SDL smoke API.
Usage: python tools/benchmark_render.py [path-to-other-extracted-release]
Does not measure SDL pixel drawing, audio, present, or live AI costs.
"""
import sys, pathlib, subprocess, json, statistics
ROOT=pathlib.Path(__file__).resolve().parents[1]
if len(sys.argv)>1 and sys.argv[1]=='--worker':
    root=pathlib.Path(sys.argv[2]); stage=int(sys.argv[3]); rivals=int(sys.argv[4]); detail=sys.argv[5]
    sys.path.insert(0,str(root)); sys.path.insert(0,str(root/'tools'))
    src=(root/'tools/smoke_control_flow.py').read_text()
    src=src.replace('def run(trail=False):','def run(trail=False):\n    import time,statistics,json')
    pos=src.index('    def get():')
    src=src[:pos]+'''    events={}; end_frame=105
    times=[]; last=[None]
    def flip():
        now=time.perf_counter()
        if last[0] is not None and frame[0]>=25: times.append((now-last[0])*1000)
        last[0]=now
    pg.display.flip=flip
'''+src[pos:]
    pos=src.index('    polyrally.load_records=')
    src=src[:pos]+f'''    def menu(screen,clock,stages,font,font_sm,font_lg,state,**kwargs):
        state.update(stage_idx={stage},res_idx=0,opponents={rivals},race_mode={'QUICK RACE' if rivals else 'TIME TRIAL'!r},detail={detail!r})
        return True,pg.display.set_mode((800,600))
    polyrally.run_start_menu=menu
'''+src[pos:]
    src=src.replace('keys[pg.K_UP]=True','keys[pg.K_UP]=False')
    src=src[:src.index('    if trail:\n        assert steps')]+'''    print(json.dumps(dict(median=statistics.median(times),p95=sorted(times)[int(.95*len(times))-1],frames=len(times))))
run()
'''
    exec(compile(src,str(root/'tools/smoke_control_flow.py'),'exec'),{'__file__':str(root/'tools/smoke_control_flow.py'),'__name__':'benchmark'})
else:
    roots=[pathlib.Path(sys.argv[1]),ROOT] if len(sys.argv)>1 else [ROOT]
    for root in roots:
        for stage in (0,3):
            for rivals in (0,3):
                for detail in ('HIGH','LOW'):
                    out=subprocess.check_output([sys.executable,__file__,'--worker',str(root),str(stage),str(rivals),detail],text=True)
                    print(root.name,stage,rivals,detail,out.strip(),flush=True)
