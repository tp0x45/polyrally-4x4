"""Mixed human/CPU Quick Race rules and actual UDP loopback transport."""
import unittest, time, tempfile, json
from types import SimpleNamespace
from world import get_all_stages
from lan import Host, Client, Playback, options, packet
from lan_race import LanRace, CpuDriver, COUNTDOWN, race_spawn, valid_results
from vehicle_session import VehicleSession
from vehicle_dynamics import VehicleConfig, VehicleCommand
from physics import STEP

class QuickRaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.stage=next(s for s in get_all_stages() if s['id']=='polygon')
    def make(self,humans=2,ai=2,laps=1):
        h=Host(self.stage,SimpleNamespace(port=0,players=humans,ai=ai,laps=laps,mode='race',difficulty='NORMAL',profile='ARCADE',no_boost=False,car='duster',tuned=False,no_assist=False),bind='127.0.0.1'); self.addCleanup(h.close)
        cs=[Client(SimpleNamespace(join='127.0.0.1',port=h.port,car=k,tuned=False,no_assist=False)) for k in ('niva','golf','yugo')[:humans-1]]
        for c in cs:self.addCleanup(c.close)
        now=time.monotonic()
        if cs:self.assertFalse(h.start())
        for i in range(12):
            for c in cs:c.poll(now+i*.05)
            h.poll(now+i*.05)
        self.assertTrue(h.start());self.assertFalse(h.start());return h,cs,now+.7
    def drive(self,h,cs,now,n):
        for i in range(n):
            t=now+i*STEP
            for c in cs:c.advance(VehicleCommand(.8),STEP,t)
            h.advance(VehicleCommand(.8),STEP,t)
        now+=n*STEP
        for c in cs:c.poll(now)
        return now
    def test_mixed_counts_and_countdown(self):
        for humans,ai in ((1,3),(2,2),(3,1),(4,0)):
            with self.subTest(humans=humans,ai=ai):
                h,cs,now=self.make(humans,ai);before=h.state();self.assertEqual(set(h.cpu),set(range(humans,4)))
                now=self.drive(h,cs,now,COUNTDOWN);self.assertEqual(h.session.tick,COUNTDOWN);self.assertEqual(h.state(),before)
                now=self.drive(h,cs,now,150);self.assertTrue(all(p.state.speed>0 for p in h.session.players.values()))
                self.assertTrue(all(len(c.rows)==4 and len(c.results)==4 and c.settings['ai']==ai and not c.error for c in cs))
    def test_order_reverse_laps_and_finish(self):
        r=LanRace(self.stage,3,[0]);session=VehicleSession(self.stage);session.add(0,VehicleConfig(),race_spawn(r.course,0));s=session.players[0].state
        def cross(g,forward=True):
            x,z,dx,dz,_=g;sign=1 if forward else -1;s.car_x=x+dx*sign;s.car_z=z+dz*sign;session.tick+=1;r.observe(session,{0:(x-dx*sign,z-dz*sign)})
        cross(r.finish);cross(r.gates[1]);cross(r.gates[0],False);self.assertEqual(r.progress[0].gate,0)
        session.tick=COUNTDOWN
        for lap in range(1,4):
            for gate in r.gates:cross(gate)
            self.assertEqual(r.progress[0].gate,len(r.gates));cross(r.finish)
            if lap<3:self.assertEqual((r.progress[0].lap,r.progress[0].gate,r.progress[0].finished),(lap+1,0,None))
        result=r.status();self.assertIsNotNone(result[0][3]);cross(r.finish);self.assertEqual(r.status(),result)
    def test_pause_restart_results_and_archive(self):
        h,cs,now=self.make();now=self.drive(h,cs,now,220);h.toggle_pause();tick=h.session.tick;rows=h.results;now=self.drive(h,cs,now,40);self.assertEqual(h.session.tick,tick);self.assertEqual(h.results,rows)
        with tempfile.TemporaryDirectory() as d:
            f=h.save_replay(d);pb=Playback(f);self.assertEqual(len(pb.frames[-1][1]),4);self.assertEqual(pb.results,rows)
        h.toggle_replay();now=self.drive(h,cs,now,15);self.assertEqual(h.results,rows);h.toggle_replay();h.restart();now=self.drive(h,cs,now,20);self.assertEqual(h.session.tick,0);self.assertEqual(h.phase,'PAUSED');self.assertEqual(set(h.cpu),{2,3});self.assertTrue(all(r[1:]==[1,0,None] for r in h.results));self.assertEqual(cs[0].results,h.results)
    def test_cpu_finishes_full_physics(self):
        r=LanRace(self.stage,1,[0]);session=VehicleSession(self.stage);session.tick=COUNTDOWN;session.add(0,VehicleConfig('golf',assist_enabled=False),race_spawn(r.course,0));driver=CpuDriver(r.course,0,'NORMAL')
        for _ in range(8000):
            p=session.players[0];old={0:(p.state.car_x,p.state.car_z)};session.step({0:driver.command(p,[])});r.observe(session,old)
            if r.progress[0].finished is not None:break
        self.assertIsNotNone(r.progress[0].finished);self.assertEqual(r.progress[0].gate,len(r.gates))
    def test_malformed_results_and_limits(self):
        self.assertFalse(valid_results([[0,1,0,None],[0,1,0,None]],{0,1},1));self.assertFalse(valid_results([[0,2,0,None]],{0},1));self.assertFalse(valid_results([[0,1,0,-1]],{0},1))
        for flags in (['--host','--mode','race','--stage','stunt_circuit'],['--host','--mode','race','--stage','polygon','--players','3','--ai','2'],['--host','--ai','1']):
            with self.assertRaises(SystemExit):options(flags)
    def test_rank_order_and_finished_time(self):
        r=LanRace(self.stage,3,range(4));r.progress[0].gate=4;r.progress[1].lap=2;r.progress[2].finished=500;r.progress[3].finished=400
        self.assertEqual([v[0] for v in r.status()],[3,2,1,0])
if __name__=='__main__':unittest.main()
