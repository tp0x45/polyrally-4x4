#!/usr/bin/env python3
"""Analyze F11 CSV captures using only Python's standard library.
Groups contiguous runs by session, route, car, physics, display and audio settings (when available). Older captures remain supported.
Screenshot frames are excluded by default; the first N rows of each run can
be skipped for warmup. Results characterize a capture, not a controlled A/B.
"""
import argparse, csv, json, math, statistics
from pathlib import Path

CONFIG=('stage','route','session','car','race_mode','profile','width','height','detail','render_mode','fps_cap','sound','camera','hud','opponents','replay')
PARTS=('sim_ms','audio_ms','camera_ms','ground_ms','road_ms','scenery_ms','cars_ms','hud_ms','flip_ms')


def number(row,key):
    try: v=float(row.get(key,''))
    except (TypeError,ValueError): return None
    return v if math.isfinite(v) and v>=0 else None


def percentile(values,p):
    return values[max(0,math.ceil(p*len(values))-1)]


def summarize(rows,skip=0,include_screenshots=False):
    """Keep groups contiguous, even if the same configuration returns later."""
    groups=[]; key=None
    for row in rows:
        cfg=tuple(row.get(k,'?') for k in CONFIG)
        if cfg!=key:
            groups.append((cfg,[]));key=cfg
        groups[-1][1].append(row)
    out=[]
    for idx,(cfg,group) in enumerate(groups,1):
        sampled=group[skip:]; shots=sum(r.get('screenshot')=='1' for r in sampled)
        if not include_screenshots: sampled=[r for r in sampled if r.get('screenshot')!='1']
        valid=[(r,number(r,'frame_ms')) for r in sampled]
        valid=[(r,t) for r,t in valid if t is not None and t>0]
        if not valid: continue
        values=sorted(t for _,t in valid); n=len(values); avg=statistics.mean(values)
        def mean(field):
            a=[v for r,_ in valid if (v:=number(r,field)) is not None]
            return statistics.mean(a) if a else None
        top=sorted(valid,key=lambda v:v[1],reverse=True)[:5]
        first,last=number(valid[0][0],'audio_restarts'),number(valid[-1][0],'audio_restarts')
        out.append(dict(run=idx,configuration=dict(zip(CONFIG,cfg)),frames=n,
                        warmup_rows_skipped=min(skip,len(group)),screenshots_excluded=0 if include_screenshots else shots,
                        invalid_rows=len(sampled)-n,duration_s=sum(values)/1000,avg_ms=avg,avg_fps=1000/avg,
                        p95_ms=percentile(values,.95),p99_ms=percentile(values,.99),max_ms=values[-1],
                        low_1pct_fps=1000/statistics.mean(values[-max(1,math.ceil(n*.01)):]),
                        over_25ms=sum(v>25 for v in values),over_33ms=sum(v>33.333 for v in values),
                        work_ms=mean('work_ms'),wait_ms=mean('wait_ms'),component_means_ms={k:mean(k) for k in PARTS},
                        audio_restart_delta=last-first if first is not None and last is not None and last>=first else None,
                        slowest=[dict(frame=r.get('frame','?'),frame_ms=t,work_ms=number(r,'work_ms'),wait_ms=number(r,'wait_ms'),x_m=r.get('x_m'),z_m=r.get('z_m'),speed_kmh=number(r,'speed_kmh')) for r,t in top]))
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv',type=Path,nargs='+');p.add_argument('--skip-first',type=int,default=0,help='skip this many rows per contiguous configuration')
    p.add_argument('--include-screenshots',action='store_true');p.add_argument('--json',type=Path)
    a=p.parse_args()
    if a.skip_first<0:p.error('--skip-first must be nonnegative')
    report=[]
    for f in a.csv:
        with f.open(newline='',encoding='utf-8-sig') as h:
            reader=csv.DictReader(h)
            if not reader.fieldnames or 'frame_ms' not in reader.fieldnames:p.error(f'{f}: missing frame_ms')
            groups=summarize(reader,a.skip_first,a.include_screenshots)
        report.append(dict(file=str(f),runs=groups));print(f'\n{f}')
        for g in groups:
            config=' / '.join(f'{k}={v}' for k,v in g['configuration'].items() if v not in ('?',''))
            print(f"  Run {g['run']}: {config} | {g['frames']} frames ({g['duration_s']:.1f}s), {g['screenshots_excluded']} captures excluded")
            print(f"    FPS {g['avg_fps']:.1f} | P95 {g['p95_ms']:.2f} ms | P99 {g['p99_ms']:.2f} ms | 1% low {g['low_1pct_fps']:.1f} FPS | max {g['max_ms']:.2f} ms")
            print(f"    >25ms {g['over_25ms']} | >33.3ms {g['over_33ms']} | audio restart delta {g['audio_restart_delta']}")
            print('    Mean parts: '+', '.join(f'{k}={v:.2f}' for k,v in g['component_means_ms'].items() if v is not None))
            if g['frames']<180: print('    Short sample: tail statistics are noisy.')
        if not groups:print('  No valid samples after filtering.')
    if a.json:a.json.write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':main()
