"""Pure-Python PCM synth benchmark. No SDL/mixer playback; compare with an extracted release."""
import array, ast, math, random, statistics, sys, time
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]

def synth(root):
    tree=ast.parse((Path(root)/'audio.py').read_text())
    cls=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='RetroAudio')
    func=next(x for x in cls.body if isinstance(x,ast.FunctionDef) and x.name=='_render_engine_chunk')
    ns=dict(array=array,math=math,pygame=SimpleNamespace(mixer=SimpleNamespace(Sound=lambda buffer:buffer)))
    exec(compile(ast.Module(body=[func],type_ignores=[]),'audio.py','exec'),ns)
    return ns[func.name]

def state():
    # Same oscillator and noise input for both versions. Real table construction is unchanged.
    rng=random.Random(77)
    return SimpleNamespace(tables={k:[math.sin(i*math.tau/512)+.1*math.sin(i*math.tau/256) for i in range(512)] for k in ('diesel','rally_tuned')},chunk_samples=882,sample_rate=22050,noise_ring=[rng.uniform(-.2,.2) for _ in range(2048)],noise_idx=0,cur_rpm=950.,cur_throttle=0.,phase=0.,sub_phase=0.,shift_dip=0.)

def run(root,n=400):
    f=synth(root); s=state(); times=[]; samples=[]
    for i in range(n):
        if i%20==0: s.shift_dip=1.
        t=time.perf_counter(); pcm=f(s,'diesel',950.+(i%40)*110,.1+(i%8)*.12,i%3==0)
        times.append((time.perf_counter()-t)*1000); samples.extend(array.array('h',pcm))
    return statistics.median(times),sorted(times)[math.ceil(n*.95)-1],samples

if __name__=='__main__':
    current=run(ROOT); print(f'Current: median {current[0]:.3f} ms, P95 {current[1]:.3f} ms')
    if len(sys.argv)>1:
        old=run(Path(sys.argv[1])); print(f'Baseline: median {old[0]:.3f} ms, P95 {old[1]:.3f} ms')
        diffs=[abs(a-b) for a,b in zip(current[2],old[2])]; print(f'PCM: {len(diffs)} samples; max delta {max(diffs)}, different samples {sum(d!=0 for d in diffs)}')
