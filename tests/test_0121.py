"""Real IPv4 UDP loopback (not LAN hardware or SDL)."""
import json, socket, tempfile, time, unittest
from types import SimpleNamespace
from pathlib import Path
from lan import Host, Client, Playback, command_from, packet, decode, spawn, track_hash, valid_rows, local_ipv4_addresses, host_join_lines
from world import get_all_stages
from vehicle_dynamics import VehicleCommand
from physics import STEP

class LanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.stage=next(s for s in get_all_stages() if s['id']=='stunts_arena')
    def setup_pair(self,n,start=True):
        args=SimpleNamespace(port=0,players=n,profile='BALANCED',no_boost=True,car='duster',tuned=False,no_assist=False)
        host=Host(self.stage,args,bind='127.0.0.1');self.addCleanup(host.close)
        port=host.sock.getsockname()[1];clients=[]
        for car in ('yugo','golf','niva')[:n-1]:
            client=Client(SimpleNamespace(join='127.0.0.1',port=port,car=car,tuned=True,no_assist=True));self.addCleanup(client.close);clients.append(client)
        now=time.monotonic()
        for i in range(10):
            for c in clients:c.poll(now+i*.05)
            host.poll(now+i*.05)
        self.assertEqual(len(host.session.players),n)
        self.assertEqual(len({c.slot for c in clients}),n-1)
        for c in clients:
            self.assertEqual(c.settings,host.settings);self.assertEqual(c.settings['track_hash'],track_hash(self.stage))
            self.assertEqual(host.session.players[c.slot].config.car_key,c.selection[0]);self.assertTrue(host.session.players[c.slot].config.rally_tuned)
        if start:self.assertTrue(host.start())
        return host,clients,now+.6
    def test_host_join_address(self):
        h,_,_=self.setup_pair(2,start=False)
        self.assertEqual(h.port,h.sock.getsockname()[1])
        self.assertEqual(h.addresses,[('127.0.0.1','loopback only')])
        self.assertIn(f'--join 127.0.0.1 --port {h.port}',host_join_lines(h.addresses,h.port)[0])
        self.assertEqual(local_ipv4_addresses('192.168.1.42'),[('192.168.1.42','bound interface')])
    def test_local_address_candidates(self):
        import ipaddress
        candidates=local_ipv4_addresses()
        self.assertTrue(candidates)
        self.assertEqual(len(candidates),len({addr for addr,_ in candidates}))
        for addr,label in candidates:
            self.assertFalse(ipaddress.IPv4Address(addr).is_unspecified)
            self.assertTrue(label)
            if ipaddress.IPv4Address(addr).is_loopback:self.assertEqual(label,'loopback only')
    def test_two_players(self):
        h,cs,now=self.setup_pair(2); c=cs[0]
        for i in range(240):
            t=now+i*STEP;c.advance(VehicleCommand(1.,boost=True),STEP,t);h.advance(VehicleCommand(.7),STEP,t)
        c.poll(now+4.);self.assertTrue(c.started);self.assertGreater(c.tick,200)
        self.assertEqual(len(c.rows),2);self.assertGreater(c.rows[1][3],1);self.assertFalse(h.session.players[c.slot].state.boost_used)
        self.assertTrue(valid_rows(c.presentation(now+4.)))
        self.assertGreater(len(h.history),200)
        with tempfile.TemporaryDirectory() as td:
            f=h.save_replay(td);d=json.loads(f.read_text());self.assertEqual(len(d['frames'][-1][1]),2);self.assertEqual(d['tick_hz'],60)
            pb=Playback(f);pb.advance(VehicleCommand(),STEP,now);self.assertEqual(pb.tick,d['frames'][1][0]);pb.rate=-2;pb.advance(VehicleCommand(),STEP,now);self.assertEqual(pb.tick,d['frames'][0][0])
    def test_four_players_and_full_lobby(self):
        h,cs,now=self.setup_pair(4)
        for i in range(240):
            t=now+i*STEP
            for j,c in enumerate(cs):c.advance(VehicleCommand(.8+j*.06),STEP,t)
            h.advance(VehicleCommand(.5),STEP,t)
        for c in cs:
            c.poll(now+4.);self.assertTrue(c.started);self.assertEqual(len(c.rows),4);self.assertTrue(valid_rows(c.rows))
        other=Client(SimpleNamespace(join='127.0.0.1',port=h.sock.getsockname()[1],car='panda',tuned=False,no_assist=False));self.addCleanup(other.close)
        other.poll(now+4.1);h.poll(now+4.1);other.poll(now+4.2);self.assertIn('full',other.error)
    def test_wrong_token_and_sequence(self):
        h,cs,now=self.setup_pair(2);c=cs[0];h.advance(VehicleCommand(),STEP,now);c.poll(now)
        addr=c.sock.getsockname();peer=next(iter(h.peers.values()))
        c.sock.sendto(packet(dict(t='input',token='bad',seq=999,cmd=[1,0,0,0,False,False])),c.addr);h.poll(now+.01);self.assertEqual(peer['seq'],-1)
        for seq in (2,1):
            c.sock.sendto(packet(dict(t='input',token=c.token,seq=seq,cmd=[.5,0,0,0,False,False])),c.addr);h.poll(now+.02)
        self.assertEqual(peer['seq'],2)
        h.advance(VehicleCommand(),STEP,now+.5);self.assertGreaterEqual(h.session.tick,2)
    def test_lobby_reselection(self):
        h,cs,now=self.setup_pair(2,start=False); c=cs[0]
        h.select_car('defender');c.select_car('samurai')
        c.poll(now);h.poll(now);c.poll(now+.01)
        self.assertEqual(h.session.players[0].config.car_key,'defender')
        self.assertEqual(h.session.players[c.slot].config.car_key,'samurai')
        self.assertIn([c.slot,'samurai',True],c.members)
        self.assertTrue(h.start());h.select_car('panda');self.assertEqual(h.session.players[0].config.car_key,'defender')
    def test_host_contact_reaches_client(self):
        h,cs,now=self.setup_pair(2);c=cs[0]
        a=h.session.players[0].state;b=h.session.players[c.slot].state
        a.car_x=b.car_x=0.;a.car_z=18.;b.car_z=21.3;a.speed=a.vz=12.
        for i in range(10):
            t=now+i*STEP;c.advance(VehicleCommand(),STEP,t);h.advance(VehicleCommand(),STEP,t)
        c.poll(now+10*STEP)
        self.assertGreater(h.contacts,0);self.assertGreater(b.vz,0.);self.assertTrue(c.started)
        self.assertEqual(c.rows[1][0],c.slot);self.assertGreater(c.rows[1][3],0.)
    def test_invalid_packets(self):
        for raw in (b'broken',b'[]',b'{"v":"wrong"}',b'x'*4097):self.assertIsNone(decode(raw))
        for cmd in ([2,0,0,0,False,False],[1,0,0,0,1,False],[float('nan'),0,0,0,False,False],[10**500,0,0,0,False,False]):
            with self.assertRaises(ValueError):command_from({'cmd':cmd},True)
        self.assertFalse(valid_rows([[0]]))
    def test_timeout_and_spawn(self):
        h,cs,now=self.setup_pair(2);h.poll(now+10);self.assertIn('disconnected',h.error)
        self.assertEqual(len({spawn(self.stage,i) for i in range(4)}),4)
