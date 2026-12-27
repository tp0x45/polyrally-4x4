"""Additional closed circuit, recovery, network diagnostics and setup acceptance."""
import unittest, time, math, tempfile, json
from types import SimpleNamespace
from world import get_all_stages
from lan import Host, Client, options, packet, Playback
from lan_recovery import SlotRecovery, PENALTY_TICKS
from lan_race import LanRace, CpuDriver, race_spawn, COUNTDOWN
from lan_setup import Setup, run_setup
from vehicle_dynamics import VehicleConfig, VehicleCommand, VehicleState
from vehicle_session import VehicleSession, Participant
from physics import STEP
from terrain import road_info

class LanCompletionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stages={s['id']:s for s in get_all_stages()}
    def pair(self,race=False):
        flags=['--host','--stage','adriatic_gp','--players','2']+(['--mode','race','--ai','2'] if race else [])
        a=options(flags);a.port=0
        h=Host(self.stages['adriatic_gp'],a,bind='127.0.0.1');self.addCleanup(h.close)
        c=Client(options(['--join','127.0.0.1','--port',str(h.port),'--car','niva']));self.addCleanup(c.close)
        t=time.monotonic()
        for k in range(10):c.poll(t+k*.05);h.poll(t+k*.05)
        self.assertTrue(h.start());return h,c,t+.6
    def drive(self,h,c,t,n):
        for k in range(n):
            now=t+k*STEP;c.advance(VehicleCommand(.65),STEP,now);h.advance(VehicleCommand(.6),STEP,now)
        t+=n*STEP;c.poll(t);return t
    def test_coastal_race_mixed_and_replay(self):
        h,c,t=self.pair(True);t=self.drive(h,c,t,COUNTDOWN+100)
        self.assertEqual(c.settings['stage'],'adriatic_gp');self.assertEqual(len(c.results),4);self.assertTrue(all(p.state.speed>0 for p in h.session.players.values()));self.assertFalse(c.error)
        with tempfile.TemporaryDirectory() as d:
            p=h.save_replay(d);data=json.loads(p.read_text());self.assertIn('recoveries',data);self.assertEqual(len(Playback(p).rows),4)
            data['version']='0.12.6';p.write_text(json.dumps(data));self.assertEqual(len(Playback(p).rows),4)
    def test_client_recovery_ack_once_and_pause(self):
        h,c,t=self.pair();t=self.drive(h,c,t,180)
        s=h.session.players[1].state;s.car_x+=150.;s.car_y=road_info(h.stage,s.car_x,s.car_z)[0];s.car_vy=0.;s.jump_start=None
        self.assertTrue(c.request_recovery());self.assertFalse(c.request_recovery());t=self.drive(h,c,t,18)
        self.assertEqual(h.recovery_status[1],1);self.assertEqual(c.recovery_status[1],1);self.assertFalse(c.recover_pending)
        # Duplicate sequence at a fresh packet number is acknowledged, never repeated.
        peer=next(iter(h.peers.values()));seq=c.seq+1;c.seq=seq
        c.sock.sendto(packet(dict(t='input',token=c.token,seq=seq,epoch=c.epoch,cmd=[0,0,0,0,False,False],recover=c.recover_seq)),c.addr)
        h.poll(t);self.assertFalse(h.recover_pending)
        h.toggle_pause();t=self.drive(h,c,t,30);self.assertFalse(c.request_recovery());self.assertFalse(h.request_recovery());self.assertEqual(h.recovery_status[1],1)
        h.restart();t=self.drive(h,c,t,15);self.assertEqual(c.recovery_status[1],0)
    def test_checkpoint_rollback_penalty_and_no_gate_sweep(self):
        st=self.stages['polygon'];race=LanRace(st,3,[0]);session=VehicleSession(st);s=session.add(0,VehicleConfig(),race_spawn(race.course,0));p=session.players[0];r=race.progress[0]
        rec=SlotRecovery(s.pose()[:4]);r.lap=2;r.gate=4;r.distance=300.;s.boost=.3;s.stunt_score=240
        anchor=rec.spawn;rec.anchors.append((anchor,(2,2,150.)))
        self.assertTrue(rec.restore(p,[],600,r));self.assertEqual((r.lap,r.gate,r.distance,r.penalty),(2,2,150.,PENALTY_TICKS));self.assertEqual(p.state.boost,.3);self.assertEqual(p.state.stunt_score,240)
        self.assertFalse(rec.restore(p,[],601,r));self.assertFalse(rec.restore(p,[VehicleState(*anchor)],800,r))
        r.lap=3;r.gate=len(race.gates);x,z,dx,dz,_=race.finish;p.state.car_x=x+dx;p.state.car_z=z+dz;session.tick=COUNTDOWN+1000
        race.observe(session,{0:(x-dx,z-dz)},skip={0});self.assertIsNone(r.finished)
        race.observe(session,{0:(x-dx,z-dz)});self.assertEqual(r.finished,1300)
    def test_automatic_recovery_and_invalid_state(self):
        h,c,t=self.pair();t=self.drive(h,c,t,120)
        s=h.session.players[0].state;s.car_x=5000;s.car_z=5000;s.car_y=0;s.car_vy=0
        # Nonfinite fails closed or recovers before stepping, not serialized as NaN.
        s.car_x=float('nan');h.advance(VehicleCommand(),STEP,t)
        self.assertFalse(h.error);self.assertEqual(h.recovery_status[0],1);self.assertTrue(all(map(math.isfinite,h.session.players[0].state.pose())))
        self.assertEqual(h.recovery[0].count,1)
    def test_cpu_stuck_detection(self):
        st=self.stages['polygon'];r=LanRace(st,1,[0]);pose=race_spawn(r.course,0);s=VehicleState(*pose);rec=SlotRecovery(pose)
        self.assertFalse(any(rec.observe(st,s,t,r.progress[0],True,False) for t in range(299)))
        self.assertTrue(rec.observe(st,s,299,r.progress[0],True,False))
    def test_rtt_and_sequence_gap(self):
        h,c,t=self.pair();t=self.drive(h,c,t,150)
        self.assertIsNotNone(c.rtt_ms);self.assertGreaterEqual(c.rtt_ms,0);self.assertIn('RTT',c.net_status(t));self.assertEqual(c.net_metrics(t)['net_role'],'CLIENT')
        old=c.state_gaps;h.serial+=3;h.force_state=True;t=self.drive(h,c,t,10);self.assertGreaterEqual(c.state_gaps-old,3)
        peer=next(iter(h.peers.values()));old=peer['input_gaps'];c.seq+=4;t=self.drive(h,c,t,10);self.assertGreaterEqual(peer['input_gaps']-old,4)
        self.assertEqual(h.net_metrics(t)['net_role'],'HOST');self.assertIn('gaps',h.net_status(t))
    def test_setup_config_bounds_and_join(self):
        model=Setup(dict(difficulty='NORMAL',profile='ARCADE',car_key='duster',rally_tuned=False,assist=True,res_idx=0,detail='LOW'))
        model.change('mode',1);model.change('stage',1);model.change('players',-1)
        for _ in range(5):model.change('ai',1);a=options(model.argv());self.assertTrue(2<=a.players+a.ai<=4);self.assertEqual(a.stage,'adriatic_gp')
        model.change('role',1);model.address='192.168.1.22';self.assertEqual(options(model.argv()).join,model.address)
        model.address='300.1.1.1';self.assertRaises(ValueError,model.argv)
    def test_cpu_pass_on_straight_and_occupied_lane(self):
        st=self.stages['adriatic_gp'];r=LanRace(st,1,[0]);c=r.course
        # Choose a straight away from bridge/tunnel, on the initial coastal straight.
        x,y,z,yaw,*_=c.sample(25.);side=-1.25
        s=VehicleState(x+side*math.cos(yaw),y,z-side*math.sin(yaw),yaw,speed=13.)
        p=Participant(VehicleConfig('golf'),s);o=VehicleState(s.car_x+12*math.sin(yaw),y,s.car_z+12*math.cos(yaw),yaw,speed=5.)
        d=CpuDriver(c,0,'NORMAL');d.command(p,[o]);self.assertEqual(d.pass_hold,120);self.assertEqual(d.lane,2.6)
        other=VehicleState(x+2.6*math.cos(yaw),y,z-2.6*math.sin(yaw),yaw,speed=13.)
        d=CpuDriver(c,0,'NORMAL');d.command(p,[o,other]);self.assertEqual(d.pass_hold,0)
if __name__=='__main__':unittest.main()
