"""Session-control tests with real IPv4 loopback, no SDL or second PC."""
import json, tempfile, time, unittest
from pathlib import Path
from types import SimpleNamespace
from lan import Host, Client, Playback, packet, decode, spawn, VERSION, TIMEOUT
from world import get_all_stages
from physics import STEP
from vehicle_dynamics import VehicleCommand

class SessionControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.stage=next(s for s in get_all_stages() if s['id']=='stunts_arena')
    def setup_session(self,n=2):
        h=Host(self.stage,SimpleNamespace(port=0,players=n,profile='ARCADE',no_boost=False,car='duster',tuned=False,no_assist=False),bind='127.0.0.1')
        self.addCleanup(h.close)
        cs=[Client(SimpleNamespace(join='127.0.0.1',port=h.port,car=k,tuned=True,no_assist=True)) for k in ('niva','golf','yugo')[:n-1]]
        for c in cs:self.addCleanup(c.close)
        now=time.monotonic()
        for i in range(12):
            for c in cs:c.poll(now+i*.05)
            h.poll(now+i*.05)
        self.assertTrue(h.start())
        now+=.7
        now=self.drive(h,cs,now,120)
        return h,cs,now
    def drive(self,h,cs,now,n):
        for i in range(n):
            t=now+i*STEP
            for c in cs:c.advance(VehicleCommand(.85),STEP,t)
            h.advance(VehicleCommand(.8),STEP,t)
        now+=n*STEP
        for c in cs:c.poll(now)
        return now
    def test_pause_resume_four_players_heartbeat(self):
        h,cs,now=self.setup_session(4);tick=h.session.tick; rows=h.state(); history=list(h.history);serial=h.serial
        self.assertTrue(h.toggle_pause()); now=self.drive(h,cs,now,660)
        self.assertGreater(660*STEP,TIMEOUT)
        self.assertEqual(h.session.tick,tick);self.assertEqual(h.state(),rows);self.assertEqual(list(h.history),history)
        self.assertGreater(h.serial,serial)
        for c in cs:
            self.assertEqual(c.phase,'PAUSED');self.assertEqual(c.tick,tick);self.assertEqual(c.presentation(now),rows);self.assertFalse(c.error)
        self.assertFalse(h.error)
        self.assertTrue(h.toggle_pause());now=self.drive(h,cs,now,60)
        self.assertGreater(h.session.tick,tick);self.assertTrue(all(c.phase=='LIVE' and not c.error for c in cs))
    def test_instant_replay_isolated_and_focus(self):
        h,cs,now=self.setup_session(4);tick=h.session.tick;rows=h.state();history=list(h.history)
        self.assertTrue(h.toggle_replay());self.assertLessEqual(len(h.replay.frames),900);self.assertEqual(h.view_slot,0)
        for slot in (1,2,3,0,1):h.replay.cycle_focus();self.assertEqual(h.view_slot,slot)
        self.assertFalse(h.toggle_pause());self.assertFalse(h.restart());now=self.drive(h,cs,now,660)
        self.assertEqual(h.session.tick,tick);self.assertEqual(h.state(),rows);self.assertEqual(list(h.history),history)
        self.assertEqual(h.replay.rate,0.);self.assertTrue(all(c.phase=='REPLAY' and c.rows==rows and not c.error for c in cs))
        h.replay.rate=-2.;self.drive(h,cs,now,10);self.assertLess(h.replay.cursor,len(h.replay.frames)-1)
        self.assertTrue(h.toggle_replay());self.assertEqual(h.view_slot,0);self.assertEqual(h.phase,'LIVE')
    def test_replay_returns_to_prior_pause(self):
        h,cs,now=self.setup_session();h.toggle_pause();h.toggle_replay();h.toggle_replay()
        now=self.drive(h,cs,now,20);self.assertEqual(h.phase,'PAUSED');self.assertEqual(cs[0].phase,'PAUSED')
    def test_restart_preserves_slots_and_archive_rejects_stale_state(self):
        h,cs,now=self.setup_session(4);configs={i:p.config for i,p in h.session.players.items()};tokens=[p['token'] for p in h.peers.values()];old_epoch=h.epoch
        c=cs[0];old_rows=h.rows;old_tick=h.session.tick;old_serial=h.serial
        with tempfile.TemporaryDirectory() as td:
            saved=h.save_replay(td);self.assertTrue(saved.exists());self.assertTrue(h.restart());self.assertEqual(h.session.tick,0)
            self.assertEqual(h.phase,'PAUSED');self.assertEqual(h.contacts,0);self.assertFalse(h.history)
            self.assertEqual(configs,{i:p.config for i,p in h.session.players.items()});self.assertEqual(tokens,[p['token'] for p in h.peers.values()])
            for i,p in h.session.players.items():self.assertEqual(tuple(p.state.pose()[:4]),spawn(h.stage,i))
            now=self.drive(h,cs,now,20)
            self.assertTrue(all(c.tick==0 and c.phase=='PAUSED' for c in cs))
            # Delayed pre-restart snapshot and stale-epoch input must not alter the new session.
            addr=next(a for a,p in h.peers.items() if p['slot']==c.slot)
            h.sock.sendto(packet(dict(t='state',token=c.token,serial=old_serial,epoch=old_epoch,phase='LIVE',tick=old_tick,rows=old_rows)),addr)
            c.poll(now);self.assertEqual(c.tick,0);self.assertEqual(c.phase,'PAUSED')
            h.toggle_pause();h.advance(VehicleCommand(),STEP,now);c.poll(now)
            seq=c.seq+1;c.seq=seq
            c.sock.sendto(packet(dict(t='input',token=c.token,seq=seq,epoch=old_epoch,cmd=[1,0,0,0,False,False])),c.addr);h.poll(now)
            peer=h.peers[addr];self.assertEqual(peer['command'].throttle,0.)
            now=self.drive(h,cs,now+STEP,60);self.assertGreater(h.session.tick,0);self.assertTrue(all(c.phase=='LIVE' for c in cs))
            pb=Playback(saved);self.assertEqual(pb.frames[-1][0],old_tick)
    def test_legacy_archive_and_focus(self):
        h,cs,now=self.setup_session();
        with tempfile.TemporaryDirectory() as td:
            path=h.save_replay(td);d=json.loads(path.read_text());d['version']='0.12.1';path.write_text(json.dumps(d))
            pb=Playback(path);pb.cycle_focus();self.assertEqual(pb.slot,1);pb.advance(VehicleCommand(),STEP,now);self.assertEqual(pb.tick,pb.frames[1][0]);pb.cycle_focus();self.assertEqual(pb.slot,0)
        self.assertIsNone(decode(b'{"v":"0.12.1"}'))
    def test_pause_disconnect_still_detected(self):
        h,cs,now=self.setup_session();h.toggle_pause();h.advance(VehicleCommand(),STEP,now+TIMEOUT+1);self.assertIn('disconnected',h.error)
    def test_instant_replay_window_limit(self):
        h,cs,now=self.setup_session();now=self.drive(h,cs,now,920);self.assertTrue(h.toggle_replay());self.assertEqual(len(h.replay.frames),900);self.assertEqual(h.replay.frames[-1][0],h.session.tick)
if __name__=='__main__': unittest.main()
