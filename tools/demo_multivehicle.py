"""Headless 1–4 slot smoke/CPU demonstration. Not a playable multiplayer mode."""
import argparse, json, sys, time, statistics, math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from world import get_all_stages
from vehicle_session import VehicleSession
from vehicle_dynamics import VehicleConfig, VehicleCommand

def run(count,ticks,stage):
    session=VehicleSession(stage)
    keys=('duster','niva','golf','yugo')
    for i in range(count):
        session.add(i,VehicleConfig(keys[i]),(-3.6+(i%2)*3.6,0.,-(i//2)*7.,0.))
    times=[]; contacts=0
    for i in range(ticks):
        commands={slot:VehicleCommand(throttle=1. if i<ticks*.8 else 0.,brake=0. if i<ticks*.8 else 1.) for slot in range(count)}
        t=time.perf_counter();frame=session.step(commands);times.append((time.perf_counter()-t)*1000)
        contacts+=len(frame.contacts)
    return dict(players=count,ticks=ticks,median_ms=round(statistics.median(times),4),p95_ms=round(sorted(times)[math.ceil(.95*len(times))-1],4),contact_events=contacts,final_speeds_kmh=[round(v.speed*3.6,2) for v in frame.vehicles])

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--ticks',type=int,default=600);args=parser.parse_args()
    if not 1<=args.ticks<=100000: parser.error('ticks must be 1..100000')
    stage=get_all_stages()[0]
    print(json.dumps([run(n,args.ticks,stage) for n in range(1,5)],indent=2))
