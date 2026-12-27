"""Deterministic full-physics CPU circuit validation; no SDL or LAN benchmark."""
import argparse,json,sys,time,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from world import get_all_stages
from lan_race import LanRace,CpuDriver,COUNTDOWN,race_spawn
from vehicle_session import VehicleSession
from vehicle_dynamics import VehicleConfig,VehicleCommand

def run(stage,profile,difficulty,laps=1,keys=('duster','niva','yugo','golf')):
    session=VehicleSession(stage);session.tick=COUNTDOWN
    race=LanRace(stage,laps,range(len(keys)))
    for i,key in enumerate(keys):session.add(i,VehicleConfig(key,profile=profile,assist_enabled=False),race_spawn(race.course,i))
    drivers={i:CpuDriver(race.course,i,difficulty) for i in session.players};contacts=0;times=[]
    for _ in range(15000*laps):
        t=time.perf_counter();old={i:(p.state.car_x,p.state.car_z) for i,p in session.players.items()};cmds={}
        for i,d in drivers.items():
            p=session.players[i];finish=race.progress[i].finished
            cmds[i]=VehicleCommand(brake=1. if p.state.speed>.5 else 0.) if finish is not None and session.tick-COUNTDOWN-finish>=120 else d.command(p,[o.state for j,o in session.players.items() if j!=i])
        f=session.step(cmds);race.observe(session,old);contacts+=len(f.contacts);times.append((time.perf_counter()-t)*1000)
        if all(p.finished is not None for p in race.progress.values()):break
    return dict(profile=profile,difficulty=difficulty,laps=laps,cars=list(keys),ticks=len(times),contacts=contacts,finished=sum(p.finished is not None for p in race.progress.values()),results=race.status(),median_ms=round(statistics.median(times),4),p95_ms=round(sorted(times)[int((len(times)-1)*.95)],4))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--json',type=Path);p.add_argument('--stage',choices=('polygon','adriatic_gp'),default='polygon');args=p.parse_args()
    stage=next(s for s in get_all_stages() if s['id']==args.stage);rows=[run(stage,p,d) for p,d in [('ARCADE','NORMAL'),('BALANCED','NORMAL'),('ARCADE','EASY'),('ARCADE','HARD')]]
    rows.append(run(stage,'ARCADE','NORMAL',3,('golf',)))
    result=dict(stage=stage['id'],tick_hz=60,description='Headless CPU commands, full physics, contacts and race rules; no networking or rendering.',scenarios=rows)
    text=json.dumps(result,indent=2);print(text)
    if args.json:args.json.write_text(text+'\n')
    return 0 if all(r['finished']==len(r['cars']) for r in rows) else 1
if __name__=='__main__':sys.exit(main())
