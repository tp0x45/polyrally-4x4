#!/usr/bin/env python3
"""Paired static-start CPU benchmark. Run without competing test jobs.
Each worker uses its own release's source and stub. No real SDL draw, mixer,
refresh, cap sleep or moving opponents. Alternate release order each repeat.
"""
import argparse, json, subprocess, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
STAGES={0:'Speedway',3:'Durmitor',5:'Lovcen',7:'Moraca'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('baseline',type=Path)
    p.add_argument('--repeat',type=int,default=2);p.add_argument('--output',type=Path,default=ROOT/'docs/data/performance_0119_stub.json')
    a=p.parse_args(); old=a.baseline.resolve()
    if a.repeat<1:p.error('--repeat must be positive')
    if not (old/'tools/benchmark_render.py').exists():p.error('Extract the baseline ZIP first')
    rows=[]
    for rep in range(a.repeat):
        for stage,name in STAGES.items():
            for detail in ('HIGH','LOW'):
                for root,label in (((old,'0118'),(ROOT,'0119')) if rep%2==0 else ((ROOT,'0119'),(old,'0118'))):
                    result=json.loads(subprocess.check_output([sys.executable,str(root/'tools/benchmark_render.py'),'--worker',str(root),str(stage),'3',detail],text=True).strip().splitlines()[-1])
                    row=dict(repeat=rep+1,version=label,stage=stage,name=name,detail=detail,**result);rows.append(row);print(row,flush=True)
    a.output.write_text(json.dumps(rows,indent=2)+'\n')

if __name__=='__main__':main()
