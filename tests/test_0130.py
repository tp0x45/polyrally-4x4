"""Release hardening: old records, damaged ghosts and reordered lobby messages."""
import gzip
import json
import tempfile
import time
import unittest
from pathlib import Path
from persistence import read_records, write_records
from ghost import load_ghost, path_for
from visibility import RoadOccluders
from lan import Host,Client,options,packet,Playback
from world import get_all_stages
from physics import STEP
from vehicle_dynamics import VehicleCommand

class PersistenceTests(unittest.TestCase):
    def test_bad_records_do_not_break_valid_records(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'records.json'
            p.write_text(json.dumps({'good':{'best':12.5,'splits':[2,7],'medal':'GOLD'},'bad':7,'nan':{'best':float('nan')},'bad_splits':{'best':4,'splits':['x']},'negative':{'best':-2}}))
            r=read_records(p)
            self.assertEqual(set(r),{'good','bad_splits'});self.assertEqual(r['bad_splits']['splits'],[])
            write_records(p,r);self.assertEqual(read_records(p),r);self.assertEqual(list(Path(td).glob('*.tmp')),[])
            p.write_text('{broken');self.assertEqual(read_records(p),{})
    def test_invalid_ghost_rejects_entire_timeline(self):
        with tempfile.TemporaryDirectory() as td:
            f=[0.,0.,0.,0.,0.,0.,0.,0.,10.,950.,1,False,'asphalt',False]
            p=path_for('old',td)
            for rows in ([f,f],[f,7,f],[f,f[:11]+['bad','asphalt',False]]):
                with gzip.open(p,'wt') as out:json.dump({'key':'old','frames':rows},out)
                self.assertEqual(len(load_ghost('old',td)),2 if rows==[f,f] else 0)
    def test_deferred_quad_preparation(self):
        q=RoadOccluders(100,400,300);v=[(-10,-10,50),(10,-10,50),(10,10,50),(-10,10,50)]
        q.add(v);self.assertEqual(len(q._pending),1);self.assertFalse(q.hides((0,0,30),2));self.assertEqual(len(q._quads),0)
        self.assertTrue(q.hides((0,0,100),2));self.assertEqual(len(q._pending),0);self.assertEqual(len(q.quads),1)
        q.add(v);self.assertTrue(q.hides((0,0,100),2));self.assertEqual(len(q.quads),2)

class LobbyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.stage=next(s for s in get_all_stages() if s['id']=='stunts_arena')
    def test_reordered_selection_and_welcome(self):
        a=options(['--host','--players','2']);a.port=0
        h=Host(self.stage,a,bind='127.0.0.1');self.addCleanup(h.close)
        c=Client(options(['--join','127.0.0.1','--port',str(h.port),'--car','niva']));self.addCleanup(c.close)
        t=time.monotonic()
        c.poll(t);h.poll(t);c.poll(t)
        self.assertFalse(c.selection_pending);self.assertEqual(c.members[1][1],'niva')
        old_serial=c.lobby_serial;old_lobby=c.members.copy()
        c.select_car('golf');self.assertTrue(c.selection_pending);c.poll(t+.1);h.poll(t+.1);c.poll(t+.1)
        self.assertEqual(h.session.players[1].config.car_key,'golf');self.assertFalse(c.selection_pending)
        # Inject the previous request and previous roster over real UDP.
        c.sock.sendto(packet(dict(t='hello',nonce=c.nonce,selection_seq=0,car='niva',tuned=False,assist=True)),c.addr)
        h.poll(t+.2)
        h.sock.sendto(packet(dict(t='welcome',token=c.token,nonce=c.nonce,slot=c.slot,settings=h.settings,started=False,lobby=old_lobby,lobby_serial=old_serial,selection_ack=0)),c.sock.getsockname() if c.sock.getsockname()[0]!='0.0.0.0' else ('127.0.0.1',c.sock.getsockname()[1]))
        c.poll(t+.2);self.assertEqual(h.session.players[1].config.car_key,'golf');self.assertEqual(c.members[1][1],'golf')
        self.assertTrue(h.start());h.advance(VehicleCommand(),STEP,t+.3);c.poll(t+.3);self.assertTrue(c.started)
        with tempfile.TemporaryDirectory() as td:
            p=h.save_replay(td);d=json.loads(p.read_text())
            for version in ('0.12.7','0.13.2'):
                d['version']=version;p.write_text(json.dumps(d));self.assertEqual(len(Playback(p).rows),2)

class ErrorScreenTests(unittest.TestCase):
    def test_error_screen_stays_until_acknowledged(self):
        # Subprocess isolates the fake pygame module from other test modules.
        import subprocess,sys
        code='''
import sys, types
sys.path.insert(0,'tools')
from smoke_control_flow import Surface, Font, Clock
pg=types.ModuleType('pygame');sys.modules['pygame']=pg
pg.Surface=Surface;pg.mixer=types.SimpleNamespace(Sound=object);pg.QUIT=1;pg.KEYDOWN=2;pg.K_RETURN=3;pg.K_ESCAPE=4
frames=[];shown=[]
pg.event=types.SimpleNamespace(get=lambda: [] if not frames else [types.SimpleNamespace(type=2,key=3)])
pg.display=types.SimpleNamespace(flip=lambda:frames.append(True))
class RecordingFont(Font):
    def render(self,text,*args):shown.append(text);return super().render(text,*args)
from polyrally import lan_error_screen
lan_error_screen(Surface((800,600)),Clock(),RecordingFont('mono',15),RecordingFont('mono',24),'Host timeout (check IP, firewall and version)')
assert len(frames)==1 and 'LAN SESSION ENDED' in shown and any('Host timeout' in x for x in shown)
'''
        subprocess.run([sys.executable,'-c',code],cwd=Path(__file__).resolve().parents[1],check=True)
