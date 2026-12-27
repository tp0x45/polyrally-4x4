"""Exercise host, client and offline replay presentation with a fake SDL API.
UDP transport is real localhost sockets; actual display/audio are not tested.
"""
import sys, tempfile, time, os, json
from pathlib import Path
from types import SimpleNamespace, ModuleType
from collections import defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from smoke_control_flow import Surface, Rect, Font, Clock, noop
from lan import Host, Client, options
from vehicle_dynamics import VehicleCommand
from world import get_all_stages
from physics import STEP
import lan

def run(mode):
    menu_mode=mode.startswith("menu-");mode=mode.removeprefix("menu-")
    coast_mode=mode.startswith("coast-"); mode=mode.removeprefix("coast-")
    race_mode=mode.startswith("race-"); mode=mode.removeprefix("race-")
    pg=ModuleType('pygame');sys.modules['pygame']=pg
    pg.Surface,pg.Rect,pg.SRCALPHA=Surface,Rect,1
    pg.init=pg.quit=noop;pg.KEYDOWN=1;pg.QUIT=2
    keys=['1','2','3','4','5','6','7','F1','F2','F3','F4','F5','PAUSE','TAB','F8','F9','F10','F11','F12','UP','DOWN','LEFT','RIGHT','RETURN','SPACE','ESCAPE','LSHIFT','RSHIFT','LCTRL','RCTRL',*'abcdefghijklmnopqrstuvwxyz']
    for i,k in enumerate(keys,100):setattr(pg,'K_'+k,i)
    pg.draw=SimpleNamespace(**{k:noop for k in ('line','lines','polygon','rect','circle','ellipse','arc')})
    pg.display=SimpleNamespace(set_mode=Surface,set_caption=noop,flip=noop)
    pg.transform=SimpleNamespace(smoothscale=lambda s,size:Surface(size))
    pg.font=SimpleNamespace(SysFont=Font);pg.time=SimpleNamespace(Clock=Clock)
    pg.joystick=SimpleNamespace(init=noop,get_count=lambda:0)
    def fail(*a,**k):raise RuntimeError('No mixer in smoke test')
    pg.mixer=SimpleNamespace(Sound=object,pre_init=noop,get_init=lambda:None,init=fail)
    count=[-1]; events={5:'RETURN',8:'RETURN',11:'RETURN',20:'F1',28:'F2',36:'F3',44:'F4',52:'F8',60:'F10',65:'p',70:'v',75:'h',76:'h'}
    if mode=='host' and not race_mode: events.update({24:'F5',30:'F5',40:'i',43:'TAB',46:'SPACE',49:'i',55:'r',58:'F5'})
    if mode!='replay':events[235 if race_mode else 80]='u'
    if menu_mode:events.update({0:'UP',1:'UP',2:'RETURN',3:'UP',4:'RETURN',5:'RETURN',8:'RETURN',11:'RETURN'})
    if mode=='replay': events.update({24:'TAB',30:'SPACE',35:'SPACE'})
    def get():
        count[0]+=1
        if count[0]>=(260 if race_mode else 100):return [SimpleNamespace(type=pg.QUIT)]
        k=events.get(count[0]);return [SimpleNamespace(type=pg.KEYDOWN,key=getattr(pg,'K_'+k))] if k else []
    def pressed():
        k=defaultdict(bool);k[pg.K_UP]=True;return k
    pg.event=SimpleNamespace(get=get);pg.key=SimpleNamespace(get_pressed=pressed)
    import polyrally
    original_render=Font.render;labels=[]
    def render(self,text,*args):labels.append(text);return original_render(self,text,*args)
    Font.render=render
    polyrally.load_records=lambda:{}
    polyrally.save_records=lambda r: (_ for _ in ()).throw(AssertionError('LAN wrote solo record'))
    stages=polyrally.get_all_stages();stage=next(s for s in stages if s['id']==('adriatic_gp' if coast_mode else 'polygon' if race_mode else 'stunts_arena'))
    polyrally.get_all_stages=lambda:[stage]
    real_host,real_client=Host,Client
    virtual=[time.monotonic()]; objects=[]
    with tempfile.TemporaryDirectory() as td:
        if mode=='host':
            class PumpHost(real_host):
                def __init__(self,stage,args):
                    args.port=0;super().__init__(stage,args,bind='127.0.0.1');objects.append(self)
                    self.peer=real_client(options(['--join','127.0.0.1','--port',str(self.sock.getsockname()[1]),'--car','yugo']))
                def poll(self,now):
                    virtual[0]+=STEP;self.peer.advance(VehicleCommand(.8),STEP,virtual[0]);super().poll(virtual[0])
                def save_replay(self,directory=None):return super().save_replay(td)
                def close(self):self.peer.close();super().close()
            lan.Host=PumpHost;sys.argv=['polyrally.py','--host','--res','0']+(['--stage',stage['id'],'--mode','race','--ai','2'] if race_mode else ['--stage','adriatic_gp'] if coast_mode else [])
            if menu_mode:sys.argv=['polyrally.py']
        elif mode=='client':
            h=real_host(stage,SimpleNamespace(port=0,players=2,profile='BALANCED',no_boost=False,car='golf',tuned=False,no_assist=False,mode='race' if race_mode else 'free',ai=2 if race_mode else 0,laps=1,difficulty='NORMAL'),bind='127.0.0.1')
            objects.append(h)
            class PumpClient(real_client):
                def __init__(self,args):args.port=h.sock.getsockname()[1];super().__init__(args)
                def poll(self,now):
                    virtual[0]+=STEP;super().poll(virtual[0]);h.poll(virtual[0]);h.start() if not h.started else None;h.advance(VehicleCommand(.6),STEP,virtual[0]);super().poll(virtual[0])
                def close(self):super().close();h.close()
            lan.Client=PumpClient;sys.argv=['polyrally.py','--join','127.0.0.1','--car','niva','--res','0']
        else:
            h=real_host(stage,SimpleNamespace(port=0,players=2,profile='ARCADE',no_boost=False,car='golf',tuned=False,no_assist=False),bind='127.0.0.1')
            h.add(1,('yugo',False,True));h.start()
            for i in range(180):h.advance(VehicleCommand(1),STEP,virtual[0]+i*STEP)
            archive=h.save_replay(td);h.close();sys.argv=['polyrally.py','--lan-replay',str(archive),'--res','0']
        try:polyrally.main()
        except SystemExit as exc:assert exc.code==0 and count[0]>=(260 if race_mode else 100),(exc.code,count[0])
        assert any(('LAN QUICK RACE' if race_mode else 'LAN FREE DRIVE' if mode!='replay' else 'LAN REPLAY') in t for t in labels),labels[-20:]
        assert any('km/h' in t for t in labels),labels[-20:]
        if race_mode:
            assert any('RACE START IN' in t for t in labels),labels[-20:]
            assert any('AI 1 | L1/1' in t for t in labels),labels[-20:]
            assert any('RACE TIME' in t for t in labels),labels[-20:]
        if mode=='host' and not race_mode:
            assert objects[0].session.tick>20 and objects[0].epoch>=5 and list(Path(td).glob('lan_*.json'))
            assert any('SESSION PAUSED BY HOST' in t for t in labels) and any('INSTANT REPLAY' in t for t in labels)
            assert any('Join: 127.0.0.1:' in t and 'loopback only' in t for t in labels)
        if menu_mode:assert any('LAN MULTIPLAYER SETUP' in t for t in labels),labels[-20:]
        if mode!='replay':assert any('U: RECOVER' in t for t in labels) and any('NET:' in t for t in labels),labels[-20:]
        if mode=='client':assert objects[0].session.tick>20
    print('PASS: '+('menu-' if menu_mode else '')+('coast-' if coast_mode else '')+('race-' if race_mode else '')+mode+' LAN renderer control flow (stub SDL; real loopback transport for live modes)')
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'host')
