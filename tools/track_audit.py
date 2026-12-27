#!/usr/bin/env python3
"""Reproducible static road/terrain/clearance audit (no SDL dependencies).
Run from any directory: python tools/track_audit.py [--json output.json]
Numbers describe the model, not the rendered image or playability.
"""
import argparse,json,math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from world import get_all_stages
from terrain import height_at, road_clearance, prop_radius, road_info
from world_integrity import safe_pose
from rivals import Course,supports_race,RaceField
from physics import STEP


def audit(stage):
    road=stage['roads'][0]; segs=road['_segments']; lengths=[math.sqrt(s[6]) for s in segs]
    grades=[s[4]/max(.001,l) for s,l in zip(segs,lengths)]
    headings=[math.atan2(s[3],s[5]) for s in segs]
    bends=list(zip(headings,headings[1:],lengths,lengths[1:]))
    if road['loop']: bends.append((headings[-1],headings[0],lengths[-1],lengths[0]))
    curvature=max((abs(math.remainder(b-a,math.tau))/max(.001,(l1+l2)/2) for a,b,l1,l2 in bends),default=0.)
    intrusion=gap=0.; anchors=0; samples=0; worst=None
    for i,(x,y,z,dx,dy,dz,l2,_) in enumerate(segs):
        if i in road.get('_bridge_segments',()): continue
        for t in (0.,.5):
            xx,zz=x+t*dx,z+t*dz
            for u in (-.85,0.,.85):
                offset=road['width']*.5*u; px,pz=xx+dz/max(.001,math.sqrt(l2))*offset,zz-dx/max(.001,math.sqrt(l2))*offset
                ry,_,surf,_,_,outside,_=road_info(stage,px,pz)
                if outside or surf=='water': continue
                delta=height_at(stage,px,pz)-ry; samples+=1
                if delta>intrusion: intrusion=delta; worst=[round(px,2),round(pz,2)]
                gap=max(gap,-delta)
        if safe_pose(stage,x,y,z,headings[i]) is not None: anchors+=1
    intruders=[]; gaps=[]
    for p in stage['scenery']:
        r=prop_radius(p)
        if r is None: continue
        v=road_clearance(stage,p['x'],p['z'],r); gaps.append(v)
        if v<-1e-6: intruders.append(dict(type=p['type'],x=p['x'],z=p['z'],gap=round(v,3)))
    routes=[]
    for route in stage['routes']:
        strict=bool(route.get('strict')); ordered=None
        if strict and len(stage['roads'])==1:
            c=Course(stage,route); positions=[c.project(g[0],g[1]) for g in route.get('gates',[])]
            ordered=all(v is not None for v in positions) and all(a<b for a,b in zip(positions,positions[1:]))
        routes.append(dict(name=route['name'],free=bool(route.get('free')),strict=strict,gates=len(route.get('gates',[])),ordered=ordered))
    return dict(id=stage['id'],title=stage['title'],roads=len(stage['roads']),length_m=round(sum(lengths),1),
        elevation_range_m=round(max(p[1] for p in road['points'])-min(p[1] for p in road['points']),2),
        min_grade_pct=round(min(grades)*100,2),max_grade_pct=round(max(grades)*100,2),min_radius_m=round(1/curvature,2) if curvature else None,
        ramps=len(stage.get('ramps',[])),loops=len(stage.get('loops',[])),surface_samples=samples,
        terrain_intrusion_m=round(intrusion,3),terrain_gap_m=round(gap,3),worst_intrusion_xz=worst,
        safe_anchor_candidates=anchors,scenery_checked=len(gaps),min_clearance_m=round(min(gaps),3) if gaps else None,
        unexpected_scenery=intruders,box_colliders=len(stage.get('box_solids',())),routes=routes)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--json',type=Path); p.add_argument('--simulate',action='store_true',help='Also run three route-following AI cars in each profile'); args=p.parse_args()
    stages=get_all_stages(); data=[audit(s) for s in stages]
    if args.simulate:
        for s,d in zip(stages,data):
            if not supports_race(s,s['routes'][0]): continue
            d['ai_finish_seconds']={}
            for profile in ('ARCADE','BALANCED'):
                f=RaceField(s,s['routes'][0],'duster',3,1)
                for tick in range(60*300):
                    f.step(STEP,(tick+1)*STEP,profile)
                    if all(c.finished is not None for c in f.cars): break
                times=[round(c.finished,2) if c.finished is not None else None for c in f.cars]
                d['ai_finish_seconds'][profile]=times
                print(s['id'],profile,times,flush=True)
    print('Stage              Length(m)  Grade min/max(%)  Terrain intr/gap(m)  Safe anchors  Unexpected props')
    for d in data:
        print(f"{d['id']:18} {d['length_m']:9.1f} {d['min_grade_pct']:7.2f}/{d['max_grade_pct']:6.2f} {d['terrain_intrusion_m']:10.3f}/{d['terrain_gap_m']:6.3f} {d['safe_anchor_candidates']:12} {len(d['unexpected_scenery']):17}")
    if args.json: args.json.parent.mkdir(parents=True,exist_ok=True); args.json.write_text(json.dumps(data,indent=2)+'\n')
    if any(d['unexpected_scenery'] for d in data): sys.exit(1)
