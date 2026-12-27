"""Trusted-LAN Free Drive and Quick Race. One authoritative host, up to three peers.
No pickle, no internet discovery. All socket I/O is nonblocking and bounded.
"""
import argparse
from collections import deque
from dataclasses import asdict
import json
import hashlib
import ipaddress
import math
import secrets
import socket
import time
from pathlib import Path
from physics import STEP, PROFILES
from vehicles import VEHICLES
from vehicle_dynamics import VehicleCommand, VehicleConfig
from vehicle_session import VehicleSession
from terrain import road_info, height_at
from surfaces import SURFACES
from lan_recovery import SlotRecovery
from lan_race import LanRace, CpuDriver, race_spawn, valid_results, RACE_STAGES, COUNTDOWN, DIFFICULTIES

VERSION='0.13.3'
PORT=45621
MAX_PACKET=4096
TIMEOUT=8.
STAGES=('stunts_arena','stunt_circuit','polygon','adriatic_gp')

def options(argv):
    p=argparse.ArgumentParser(description='Poly Rally LAN prototype (trusted LAN only)')
    m=p.add_mutually_exclusive_group(required=True)
    m.add_argument('--host',action='store_true'); m.add_argument('--join',metavar='HOST_IP'); m.add_argument('--lan-replay',metavar='FILE')
    p.add_argument('--port',type=int,default=PORT); p.add_argument('--players',type=int,choices=(1,2,3,4),default=2)
    p.add_argument('--mode',choices=('free','race'),default='free'); p.add_argument('--ai',type=int,choices=(0,1,2,3),default=0)
    p.add_argument('--laps',type=int,choices=(1,3,5),default=1); p.add_argument('--difficulty',type=str.upper,choices=DIFFICULTIES,default='NORMAL')
    p.add_argument('--stage',choices=STAGES,default='stunts_arena'); p.add_argument('--profile',choices=tuple(PROFILES),default='ARCADE')
    p.add_argument('--car',choices=tuple(VEHICLES),default='duster'); p.add_argument('--tuned',action='store_true')
    p.add_argument('--no-assist',action='store_true'); p.add_argument('--no-boost',action='store_true')
    p.add_argument('--low',action='store_true'); p.add_argument('--res',type=int,choices=(0,1,2,3,4),default=2)
    p.add_argument('--software-safe',action='store_true')
    a=p.parse_args(argv)
    if not 1<=a.port<=65535: p.error('port must be 1..65535')
    if a.host and (a.players+a.ai>4 or (a.mode=='free' and a.ai) or (a.mode=='race' and (a.stage not in RACE_STAGES or a.players+a.ai<2))): p.error('Quick Race requires --stage polygon or adriatic_gp and 2–4 total vehicles; AI is race-only')
    return a

def local_ipv4_addresses(bind='0.0.0.0'):
    """Best-effort local IPv4 enumeration; no Internet connectivity probe.

    Linux: enumerate interfaces, including multiple Ethernet/Wi-Fi adapters.
    Other systems: fall back to the local hostname resolver. A specific bind
    address takes precedence. Loopback is a labelled last resort, never a LAN IP.
    """
    if bind != '0.0.0.0':
        return [(bind, 'loopback only' if ipaddress.IPv4Address(bind).is_loopback else 'bound interface')]
    found = []
    try:
        import fcntl
        import struct
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            for _, name in socket.if_nameindex():
                try:
                    raw = fcntl.ioctl(probe.fileno(), 0x8915, struct.pack('256s', name.encode()[:15]))
                    found.append((socket.inet_ntoa(raw[20:24]), name))
                except OSError:
                    continue
    except (ImportError, OSError, AttributeError):
        pass
    def usable(addr):
        try:
            ip = ipaddress.IPv4Address(addr)
            return not (ip.is_loopback or ip.is_unspecified or ip.is_multicast or ip.is_reserved)
        except ValueError:
            return False
    if not any(usable(addr) for addr, _ in found):
        try:
            found.extend((r[4][0], 'hostname') for r in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET, socket.SOCK_DGRAM))
        except OSError:
            pass
    # Prefer ordinary wired/wireless adapters over virtual/VPN interfaces.
    def rank(item):
        addr, name = item
        virtual = name.startswith(('docker', 'br-', 'virbr', 'veth', 'tun', 'tap', 'wg', 'tailscale', 'zt', 'podman', 'vbox'))
        ip = ipaddress.IPv4Address(addr)
        return (ip.is_link_local, virtual, not name.startswith(('en', 'eth', 'wl', 'wlan')), name, int(ip))
    unique = {}
    for addr, name in sorted((item for item in found if usable(item[0])), key=rank):
        unique.setdefault(addr, name)
    return list(unique.items()) or [('127.0.0.1', 'loopback only')]


def host_join_lines(addresses, port):
    return [f'python3 polyrally.py --join {addr} --port {port}  # {name}' for addr, name in addresses]

def packet(data):
    return json.dumps(dict(data,v=VERSION),separators=(',',':'),allow_nan=False).encode('ascii')

def decode(raw):
    if len(raw)>MAX_PACKET: return None
    try:
        msg=json.loads(raw)
        return msg if isinstance(msg,dict) and msg.get('v')==VERSION else None
    except (ValueError,UnicodeError,RecursionError): return None

def send(sock,addr,msg):
    try:
        raw=packet(msg)
        if len(raw)<=MAX_PACKET: sock.sendto(raw,addr)
    except (OSError,ValueError): pass

def incoming(sock):
    for _ in range(64):
        try: raw,addr=sock.recvfrom(MAX_PACKET+1)
        except BlockingIOError: break
        except OSError: break
        msg=decode(raw)
        if msg is not None: yield msg,addr

def car_selection(car,tuned,assist):
    if not isinstance(car,str) or car not in VEHICLES or type(tuned) is not bool or type(assist) is not bool: raise ValueError('invalid vehicle selection')
    return car,tuned,assist

def command_from(msg,boost_allowed):
    c=msg.get('cmd')
    if not isinstance(c,list) or len(c)!=6: raise ValueError('invalid command')
    if any(type(x) not in (int,float) or not -1<=x<=1 or not math.isfinite(x) for x in c[:4]): raise ValueError('invalid command values')
    if any(not 0<=x<=1 for x in c[:3]) or not -1<=c[3]<=1 or any(type(x) is not bool for x in c[4:]): raise ValueError('invalid command range')
    return VehicleCommand(*c[:4],boost=c[4] and boost_allowed,hold=c[5])

def command_list(c): return [c.throttle,c.brake,c.handbrake,c.steering,c.boost,c.hold]

def track_hash(stage):
    data=dict(id=stage['id'],roads=[dict(points=r['points'],width=r['width'],loop=r['loop'],surfaces=r['seg_surfaces'],**({'banks':r['banks']} if stage.get('banked_road') else {})) for r in stage['roads']],ramps=stage.get('ramps',[]),loops=stage.get('loops',[]))
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def valid_settings(st):
    if not isinstance(st,dict) or st.get('stage') not in STAGES or not isinstance(st.get('profile'),str) or st['profile'] not in PROFILES or type(st.get('players')) is not int or not 1<=st['players']<=4 or type(st.get('boost')) is not bool:return False
    if type(st.get('ai')) is not int or not 0<=st['ai']<=4-st['players'] or type(st.get('laps')) is not int or st['laps'] not in (1,3,5) or st.get('difficulty') not in DIFFICULTIES:return False
    if st.get('mode')=='FREE DRIVE':return st['ai']==0
    return st.get('mode')=='QUICK RACE' and st['stage'] in RACE_STAGES and st['players']+st['ai']>=2

def valid_lobby(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=4: return False
    return all(isinstance(r,list) and len(r)==3 and type(r[0]) is int and 0<=r[0]<4 and isinstance(r[1],str) and r[1] in VEHICLES and type(r[2]) is bool for r in rows) and len({r[0] for r in rows})==len(rows)

def spawn(stage,slot):
    x=(-3.1 if slot%2==0 else 3.1); z=8.-(slot//2)*7.
    y,*_=road_info(stage,x,z)
    return x,y,z,0.

def row_for(slot,p):
    s=p.state
    return [slot,p.config.car_key,[round(x,5) for x in s.pose()],round(s.speed,5),round(s.rpm,2),s.gear,s.brake_lights_on,s.surface_key,s.stunt_score,s.in_loop is not None,p.config.rally_tuned,round(s.boost,4),s.off_road,s.is_drifting,s.jump_done,s.loop_done]

def blend_rows(a,b,t):
    from render_perf import blend_pose
    old={r[0]:r for r in a}; out=[]
    for r in b:
        q=old.get(r[0]); r=list(r)
        if q and q[1]==r[1] and math.dist(q[2][:3],r[2][:3])<8:
            r[2]=list(blend_pose(q[2],r[2],t));r[3]=q[3]+(r[3]-q[3])*t;r[4]=q[4]+(r[4]-q[4])*t
        out.append(r)
    return out

def valid_rows(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=4: return False
    ids=set()
    for r in rows:
        if not isinstance(r,list) or len(r)!=16 or type(r[0]) is not int or not 0<=r[0]<4 or r[0] in ids or not isinstance(r[1],str) or r[1] not in VEHICLES: return False
        ids.add(r[0]); pose=r[2]
        if not isinstance(pose,list) or len(pose)!=8: return False
        if any(type(x) not in (int,float) or abs(x)>1e8 or not math.isfinite(x) for x in [*pose,r[3],r[4],r[11]]): return False
        if type(r[5]) is not int or not -1<=r[5]<=6 or not isinstance(r[7],str) or r[7] not in SURFACES or type(r[8]) is not int: return False
        if any(type(r[i]) is not bool for i in (6,9,10,12,13,14,15)): return False
    return True

class Host:
    slot=0
    is_host=True
    def __init__(self,stage,args,bind='0.0.0.0'):
        self.sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); self.sock.bind((bind,args.port)); self.sock.setblocking(False)
        self.port=self.sock.getsockname()[1]
        self.addresses=local_ipv4_addresses(bind)
        self.stage=stage; mode=getattr(args,'mode','free'); ai=getattr(args,'ai',0); laps=getattr(args,'laps',1); difficulty=getattr(args,'difficulty','NORMAL')
        self.settings=dict(stage=stage['id'],profile=args.profile,players=args.players,boost=not args.no_boost,mode='QUICK RACE' if mode=='race' else 'FREE DRIVE',revision=stage.get('route_revision','0101'),track_hash=track_hash(stage),ai=ai,laps=laps,difficulty=difficulty)
        if not valid_settings(self.settings): self.sock.close(); raise ValueError('Invalid LAN race configuration')
        self.cpu_slots=tuple(range(args.players,args.players+ai)); self.cpu={}; self.race=None; self.results=[]
        self.race_course=LanRace(stage,laps,()).course if mode=='race' else None
        self.session=VehicleSession(stage); self.peers={}; self.started=False; self.error=''; self.last_broadcast=0.; self.acc=0.; self.rows=[]; self.prev_rows=[]; self.last_sent_tick=-2; self.history=deque(maxlen=18000); self.contacts=0
        self.phase="LIVE"; self.epoch=0; self.serial=0; self.last_state_at=-1e9; self.force_state=True; self.replay=None
        self.lobby_serial=0; self.recovery={}; self.recover_pending=set(); self.recovery_status={}; self.add(0,car_selection(args.car,args.tuned,not args.no_assist))
    def add(self,slot,selection):
        car,tuned,assist=selection
        self.session.add(slot,VehicleConfig(car,self.settings['profile'],tuned,VEHICLES[car]['drive']=='4WD',False,True,assist),self.spawn(slot))
    def spawn(self,slot):
        return race_spawn(self.race_course,slot) if self.race_course else spawn(self.stage,slot)
    def select_car(self,car):
        if self.started:return
        c=self.session.players[0].config
        selection=car_selection(car,c.rally_tuned,c.assist_enabled)
        self.session.remove(0);self.add(0,selection)
    def lobby(self): return [[i,p.config.car_key,p.config.rally_tuned] for i,p in sorted(self.session.players.items())]
    def state(self): return [row_for(i,p) for i,p in sorted(self.session.players.items())]
    def status(self): return f'HOST | {self.settings["players"] if self.started else len(self.session.players)}/{self.settings["players"]} HUMAN + {self.settings["ai"]} AI | '+(self.phase if self.started else 'WAITING')
    def welcome(self,addr,peer):
        self.lobby_serial+=1
        send(self.sock,addr,dict(t='welcome',token=peer['token'],nonce=peer['nonce'],slot=peer['slot'],settings=self.settings,started=self.started,lobby=self.lobby(),lobby_serial=self.lobby_serial,selection_ack=peer['selection_seq']))
    def poll(self,now):
        for msg,addr in incoming(self.sock):
            t=msg.get('t'); peer=self.peers.get(addr)
            if t=='hello':
                nonce=msg.get('nonce'); selection_seq=msg.get('selection_seq')
                if not isinstance(nonce,str) or len(nonce)!=24 or type(selection_seq) is not int or not 0<=selection_seq<2**53: continue
                if peer:
                    if nonce==peer['nonce']:
                        peer['last']=now
                        if not self.started and selection_seq>peer['selection_seq']:
                            try: selection=car_selection(msg.get('car'),msg.get('tuned'),msg.get('assist'))
                            except ValueError: continue
                            c=self.session.players[peer['slot']].config
                            if selection!=(c.car_key,c.rally_tuned,c.assist_enabled):
                                self.session.remove(peer['slot']);self.add(peer['slot'],selection)
                            peer['selection_seq']=selection_seq
                        self.welcome(addr,peer)
                    continue
                if self.started or len(self.session.players)>=self.settings['players']: send(self.sock,addr,dict(t='reject',nonce=nonce,reason='Session full or already started')); continue
                try: selection=car_selection(msg.get('car'),msg.get('tuned'),msg.get('assist'))
                except ValueError: continue
                slot=next(i for i in range(1,4) if i not in self.session.players)
                self.add(slot,selection); peer=dict(slot=slot,token=secrets.token_hex(16),nonce=nonce,selection_seq=selection_seq,last=now,seq=-1,command=VehicleCommand(),input_at=now,recover_ack=0,input_gaps=0,input_received=0); self.peers[addr]=peer; self.welcome(addr,peer)
                continue
            if not peer or msg.get('token')!=peer['token']: continue
            if t=='bye': peer['last']=now-TIMEOUT-1; continue
            if t=='ping':
                peer['last']=now
                ping=msg.get('ping')
                if type(ping) is int and 0<=ping<2**53:send(self.sock,addr,dict(t='pong',token=peer['token'],ping=ping))
                continue
            if t=='input' and self.started:
                seq=msg.get('seq')
                if type(seq) is not int or not peer['seq']<seq<2**53: continue
                try: c=command_from(msg,self.settings['boost'])
                except ValueError: continue
                if peer['seq']>=0:peer['input_gaps']+=seq-peer['seq']-1
                peer['input_received']+=1
                peer.update(seq=seq,last=now)
                if self.phase=='LIVE' and msg.get('epoch')==self.epoch:
                    peer.update(command=c,input_at=now)
                    req=msg.get('recover',0)
                    if type(req) is int and peer['recover_ack']<req<2**53:
                        peer['recover_ack']=req;self.request_recovery(peer['slot']);self.force_state=True
        for addr,p in list(self.peers.items()):
            if now-p['last']>TIMEOUT:
                if self.started: self.error=f'Player {p["slot"]+1} disconnected'; continue
                self.session.remove(p['slot']); del self.peers[addr]
        if not self.started and now-self.last_broadcast>=.2:
            for addr,p in self.peers.items(): self.welcome(addr,p)
            self.last_broadcast=now
    def start(self):
        if self.started or len(self.session.players)!=self.settings['players']: return False
        for i in self.cpu_slots:
            used={p.config.car_key for p in self.session.players.values()}
            key=next(k for k in ('yugo','golf','niva','panda','duster','samurai','defender') if k not in used)
            self.add(i,(key,False,False));self.cpu[i]=CpuDriver(self.race_course,i,self.settings['difficulty'])
        if self.race_course:self.race=LanRace(self.stage,self.settings['laps'],self.session.players);self.results=self.race.status()
        self.started=True; self.reset_recovery(); self.rows=self.state(); self.prev_rows=self.rows; self.last_sent_tick=-2; return True
    def set_phase(self,phase):
        if self.phase==phase:return
        self.phase=phase; self.epoch+=1; self.recover_pending.clear(); self.acc=0.; self.prev_rows=self.rows; self.force_state=True
        for p in self.peers.values():
            p['command']=VehicleCommand(brake=1.); p['input_at']=-1e9
    def toggle_pause(self):
        if not self.started or self.replay is not None:return False
        self.set_phase('LIVE' if self.phase=='PAUSED' else 'PAUSED'); return True
    def toggle_replay(self):
        if not self.started:return False
        if self.replay is not None:
            self.replay=None; self.set_phase(self.return_phase); return True
        if len(self.history)<2:return False
        self.return_phase=self.phase
        self.replay=ReplayCursor(list(self.history)[-900:]); self.set_phase('REPLAY'); return True
    def restart(self):
        if not self.started or self.replay is not None:return False
        configs=[(i,p.config) for i,p in self.session.players.items()]
        self.session=VehicleSession(self.stage)
        for i,config in configs:self.session.add(i,config,self.spawn(i))
        if self.race_course:self.race=LanRace(self.stage,self.settings['laps'],self.session.players);self.results=self.race.status()
        self.cpu={i:CpuDriver(self.race_course,i,self.settings['difficulty']) for i in self.cpu_slots}
        self.history.clear(); self.contacts=0; self.reset_recovery(); self.rows=self.state();self.prev_rows=self.rows
        # Restart in a paused state, so every driver sees the new grid before release.
        self.phase='RESTART'; self.set_phase('PAUSED'); self.last_sent_tick=-2;return True
    def reset_recovery(self):
        self.recovery={i:SlotRecovery(self.spawn(i)) for i in self.session.players}
        self.recover_pending.clear();self.recovery_status={i:0 for i in self.session.players}
    def request_recovery(self,slot=0):
        if not self.started or self.phase!='LIVE' or slot not in self.recovery:return False
        if self.race is not None and (self.session.tick<COUNTDOWN or self.race.progress[slot].finished is not None):return False
        self.recover_pending.add(slot);return True
    def recovery_step(self):
        restored=set()
        for i,p in self.session.players.items():
            progress=self.race.progress[i] if self.race else None
            if progress is not None and progress.finished is not None:continue
            rec=self.recovery[i];s=p.state
            auto=rec.observe(self.stage,s,self.session.tick,progress,i in self.cpu,self.race is None)
            if i not in self.recover_pending and not auto:continue
            self.recover_pending.discard(i)
            if rec.restore(p,[other.state for j,other in self.session.players.items() if j!=i],self.session.tick,progress):
                restored.add(i);self.recovery_status[i]=rec.count;self.force_state=True
                if i in self.cpu:self.cpu[i]=CpuDriver(self.race_course,i,self.settings['difficulty'])
            elif not all(map(math.isfinite,(*s.pose(),s.vx,s.vz,s.car_vy,s.speed))) or s.car_y<-500 or max(abs(s.car_x),abs(s.car_z))>20000:
                self.error='Invalid vehicle state and no safe recovery pose';return restored
        return restored
    def net_metrics(self,now):
        return dict(net_role='HOST',net_rtt_ms='',net_snapshot_age_ms='',net_peer_age_ms=round(max((max(0.,now-p['last'])*1000 for p in self.peers.values()),default=0.),2),net_sequence_gaps=sum(p['input_gaps'] for p in self.peers.values()),net_recoveries=self.recovery_status.get(0,0))
    def net_status(self,now):
        if not self.peers:return 'NET: HOST LOCAL | no remote clients'
        return 'NET: '+ ' | '.join(f'P{p["slot"]+1} age {max(0.,now-p["last"])*1000:.0f}ms gaps {p["input_gaps"]}' for p in self.peers.values())
    @property
    def view_slot(self):return self.replay.slot if self.replay is not None else self.slot
    def advance(self,command,dt,now):
        self.poll(now)
        if not self.started or self.error: return
        if self.phase=='LIVE':
            from physics import step_budget
            ticks,self.acc=step_budget(self.acc,dt)
            for _ in range(ticks):
                cmds={0:command_from({'cmd':command_list(command)},self.settings['boost'])}
                cmds.update({p['slot']:p['command'] if now-p['input_at']<=.35 else VehicleCommand(brake=1.) for p in self.peers.values()})
                if self.race is not None and self.session.tick<COUNTDOWN:
                    self.session.tick+=1
                    self.race.tick=self.session.tick
                else:
                    restored=self.recovery_step()
                    if self.error:return
                    if self.race is not None:
                        for i,driver in self.cpu.items():
                            cmds[i]=driver.command(self.session.players[i],[p.state for j,p in self.session.players.items() if j!=i])
                        for i,p in self.race.progress.items():
                            if i in self.cpu and p.finished is not None and self.session.tick-COUNTDOWN-(p.finished-p.penalty)>=120:
                                # Stop forward motion without holding DOWN long enough to engage reverse.
                                cmds[i]=VehicleCommand(brake=1. if self.session.players[i].state.speed>0.5 else 0.)
                        old={i:(p.state.car_x,p.state.car_z) for i,p in self.session.players.items()}
                    f=self.session.step(cmds); self.contacts+=len(f.contacts)
                    if self.race is not None:self.race.observe(self.session,old,restored);self.results=self.race.status()
                self.prev_rows=self.rows; self.rows=self.state(); self.history.append([self.session.tick,self.rows])
        elif self.replay is not None:self.replay.advance(command,dt,now)
        if self.force_state or self.session.tick-self.last_sent_tick>=2 or now-self.last_state_at>=.1:
            self.serial+=1
            for addr,p in self.peers.items(): send(self.sock,addr,dict(t='state',token=p['token'],serial=self.serial,epoch=self.epoch,phase=self.phase,tick=self.session.tick,rows=self.rows,results=self.results,recoveries=[[i,n] for i,n in sorted(self.recovery_status.items())],recover_ack=p['recover_ack']))
            self.last_sent_tick=self.session.tick; self.last_state_at=now; self.force_state=False
    def presentation(self,now):
        if self.replay is not None:return self.replay.presentation(now)
        if self.phase!='LIVE':return self.rows
        return blend_rows(self.prev_rows,self.rows,min(1.,max(0.,self.acc/STEP)))
    def save_replay(self,directory=None):
        if not self.history:return None
        directory=Path(directory or Path.home()/'.local/share/polyrally-4x4/lan_replays'); directory.mkdir(parents=True,exist_ok=True)
        path=directory/f'lan_{time.time_ns()}.json'; tmp=path.with_suffix('.tmp'); tmp.write_text(json.dumps(dict(version=VERSION,settings=self.settings,tick_hz=60,frames=list(self.history),results=self.results,recoveries=self.recovery_status),separators=(',',':'))); tmp.replace(path); return path
    def close(self):
        for addr,p in self.peers.items(): send(self.sock,addr,dict(t='end',token=p['token']))
        self.sock.close()

class Client:
    is_host=False
    def __init__(self,args):
        self.addr=(socket.gethostbyname(args.join),args.port)
        self.sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); self.sock.bind(('0.0.0.0',0)); self.sock.setblocking(False)
        self.nonce=secrets.token_hex(12); self.selection=car_selection(args.car,args.tuned,not args.no_assist)
        self.selection_seq=0; self.selection_ack=-1; self.lobby_serial=-1; self.slot=None; self.token=None; self.settings=None; self.started=False; self.error=''; self.last_send=-1e9; self.last_receive=time.monotonic(); self.seq=0; self.tick=-1; self.rows=[]; self.members=[]; self.samples=deque(maxlen=4); self.phase="LIVE"; self.epoch=-1; self.serial=-1; self.results=[]; self.recovery_status={}; self.recover_seq=0; self.recover_pending=0; self.ping_seq=0; self.ping_at=-1e9; self.ping_sent={}; self.rtt_ms=None; self.state_gaps=0; self.state_received=0; self.last_snapshot=-1e9
    def status(self): return 'CLIENT | '+(f'P{self.slot+1} | {len(self.members)}/{self.settings["players"]} | '+(self.phase if self.started else 'WAITING') if self.settings else 'CONNECTING')
    def select_car(self,car):
        if not self.started:
            self.selection=car_selection(car,*self.selection[1:]);self.selection_seq+=1;self.last_send=-1e9
    @property
    def selection_pending(self):return self.selection_ack<self.selection_seq
    def lobby(self):return self.members
    def poll(self,now):
        for msg,addr in incoming(self.sock):
            if addr!=self.addr: continue
            t=msg.get('t')
            if t=='reject' and msg.get('nonce')==self.nonce and self.token is None: self.error=str(msg.get('reason','Rejected'))[:100]; continue
            if t=='welcome' and msg.get('nonce')==self.nonce:
                st=msg.get('settings'); slot=msg.get('slot'); token=msg.get('token'); serial=msg.get('lobby_serial'); ack=msg.get('selection_ack')
                if self.started or type(serial) is not int or serial<=self.lobby_serial or type(ack) is not int or not self.selection_ack<=ack<=self.selection_seq:continue
                if not valid_settings(st) or type(slot) is not int or not 1<=slot<st['players'] or not isinstance(token,str) or len(token)!=32: continue
                if not valid_lobby(msg.get('lobby')) or not isinstance(st.get('track_hash'),str) or len(st['track_hash'])!=64: continue
                if self.token is not None and (token!=self.token or st!=self.settings or slot!=self.slot): continue
                if not any(r[0]==slot for r in msg['lobby']):continue
                self.lobby_serial=serial;self.selection_ack=ack;self.token=token; self.slot=slot; self.settings=st; self.members=msg.get('lobby',[]); self.last_receive=now
                continue
            if self.token is None or msg.get('token')!=self.token: continue
            if t=='pong':
                ping=msg.get('ping')
                if type(ping) is int and ping in self.ping_sent:
                    sample=max(0.,now-self.ping_sent.pop(ping))*1000
                    self.rtt_ms=sample if self.rtt_ms is None else .75*self.rtt_ms+.25*sample
                    self.last_receive=now
                continue
            if t=='end': self.error='Host ended the session'; continue
            if t=='state':
                tick=msg.get('tick'); rows=msg.get('rows'); serial=msg.get('serial'); epoch=msg.get('epoch'); phase=msg.get('phase')
                if type(serial) is not int or serial<=self.serial or type(epoch) is not int or epoch<self.epoch or phase not in ('LIVE','PAUSED','REPLAY') or type(tick) is not int or tick<0 or (epoch==self.epoch and (tick<self.tick or phase!=self.phase)) or not valid_rows(rows) or not any(r[0]==self.slot for r in rows): continue
                results=msg.get('results',[])
                if self.settings['mode']=='QUICK RACE':
                    if {r[0] for r in rows}!=set(range(self.settings['players']+self.settings['ai'])) or not valid_results(results,{r[0] for r in rows},self.settings['laps']):continue
                elif results!=[]:continue
                recoveries=msg.get('recoveries',[]);ack=msg.get('recover_ack',0)
                if not isinstance(recoveries,list) or len(recoveries)!=len(rows) or any(not isinstance(r,list) or len(r)!=2 or type(r[0]) is not int or type(r[1]) is not int or not 0<=r[1]<=2**31 for r in recoveries) or {r[0] for r in recoveries}!={r[0] for r in rows} or type(ack) is not int or not 0<=ack<=self.recover_seq:continue
                rec=dict(recoveries)
                if epoch!=self.epoch or rec!=self.recovery_status:self.samples.clear()
                if epoch!=self.epoch or ack>=self.recover_pending:self.recover_pending=0
                self.recovery_status=rec
                if self.serial>=0:self.state_gaps+=serial-self.serial-1
                self.state_received+=1;self.last_snapshot=now
                self.results=results
                self.serial=serial; self.epoch=epoch; self.phase=phase; self.tick=tick; self.rows=rows; self.samples.append((now,rows)); self.last_receive=now; self.started=True
        if now-self.last_receive>TIMEOUT or (self.started and now-self.last_snapshot>TIMEOUT): self.error='Host timeout (check IP, firewall and version)'
        if not self.started and now-self.last_send>=.3:
            car,tuned,assist=self.selection; send(self.sock,self.addr,dict(t='hello',nonce=self.nonce,car=car,tuned=tuned,assist=assist,selection_seq=self.selection_seq)); self.last_send=now
    def request_recovery(self):
        if not self.started or self.phase!='LIVE' or self.recover_pending:return False
        if self.settings['mode']=='QUICK RACE' and (self.tick<COUNTDOWN or any(r[0]==self.slot and r[3] is not None for r in self.results)):return False
        self.recover_seq+=1;self.recover_pending=self.recover_seq;return True
    def net_metrics(self,now):
        return dict(net_role='CLIENT',net_rtt_ms='' if self.rtt_ms is None else round(self.rtt_ms,2),net_snapshot_age_ms='' if self.last_snapshot<0 else round(max(0.,now-self.last_snapshot)*1000,2),net_peer_age_ms='',net_sequence_gaps=self.state_gaps,net_recoveries=self.recovery_status.get(self.slot,0))
    def net_status(self,now):
        rtt='--' if self.rtt_ms is None else f'{self.rtt_ms:.0f}ms'
        age='--' if self.last_snapshot<0 else f'{max(0.,now-self.last_snapshot)*1000:.0f}ms'
        return f'NET: RTT {rtt} | state age {age} | gaps {self.state_gaps}'
    def advance(self,command,dt,now):
        self.poll(now)
        if self.started and now-self.ping_at>=1.:
            self.ping_seq+=1;self.ping_sent={k:v for k,v in self.ping_sent.items() if now-v<5.};self.ping_sent[self.ping_seq]=now;self.ping_at=now
            send(self.sock,self.addr,dict(t='ping',token=self.token,ping=self.ping_seq))
        if self.started and now-self.last_send>=1/60-.002:
            self.seq+=1; send(self.sock,self.addr,dict(t='input',token=self.token,seq=self.seq,epoch=self.epoch,cmd=command_list(command),recover=self.recover_pending)); self.last_send=now
    def presentation(self,now):
        # 45 ms interpolation delay; never extrapolate or locally resolve contacts.
        if self.phase!='LIVE':return self.rows
        target=now-.045
        if len(self.samples)<2:return self.rows
        a,b=self.samples[0],self.samples[-1]
        for i in range(len(self.samples)-1):
            if self.samples[i][0]<=target<=self.samples[i+1][0]: a,b=self.samples[i],self.samples[i+1]; break
        if target<=a[0]:return a[1]
        if target>=b[0]:return b[1]
        return blend_rows(a[1],b[1],(target-a[0])/max(1e-6,b[0]-a[0]))
    def close(self):
        if self.token:send(self.sock,self.addr,dict(t='bye',token=self.token))
        self.sock.close()


class ReplayCursor:
    """Read-only playback of an isolated snapshot history, with local focus."""
    def __init__(self,frames):
        self.frames=frames; self.slot=0; self.cursor=0.; self.rate=1.; self.rows=frames[0][1]; self.tick=frames[0][0]
    def cycle_focus(self):
        slots=sorted(r[0] for r in self.rows)
        self.slot=slots[(slots.index(self.slot)+1)%len(slots)] if self.slot in slots else slots[0]
    def status(self):return f'LAN REPLAY | P{self.slot+1} | {self.rate:+.1f}x | {self.cursor/60:.1f}/{(len(self.frames)-1)/60:.1f}s'
    def advance(self,command,dt,now):
        self.cursor=max(0.,min(len(self.frames)-1.,self.cursor+dt*60*self.rate))
        if self.cursor==0 and self.rate<0 or self.cursor==len(self.frames)-1 and self.rate>0:self.rate=0.
        i=int(self.cursor);self.tick=self.frames[i][0];self.rows=self.frames[i][1]
    def presentation(self,now):
        i=int(self.cursor)
        return blend_rows(self.rows,self.frames[i+1][1],self.cursor-i) if i+1<len(self.frames) else self.rows

class Playback(ReplayCursor):
    """Offline host archive viewer; no sockets or replay-driven physics."""
    is_host=False
    slot=0
    started=True
    error=''
    def __init__(self,path):
        path=Path(path).expanduser()
        if path.stat().st_size>40_000_000: raise ValueError('LAN replay file too large')
        try: data=json.loads(path.read_text(encoding='utf-8'))
        except (ValueError,RecursionError) as exc: raise ValueError('Invalid LAN replay JSON') from exc
        if not isinstance(data,dict) or data.get('version') not in (VERSION,'0.13.2','0.13.1','0.13.0','0.12.7','0.12.6','0.12.5','0.12.4','0.12.3','0.12.2','0.12.1') or data.get('tick_hz')!=60: raise ValueError('Incompatible LAN replay')
        self.settings=data.get('settings'); frames=data.get('frames')
        if not isinstance(self.settings,dict) or self.settings.get('stage') not in STAGES or not isinstance(self.settings.get('profile'),str) or self.settings.get('profile') not in PROFILES: raise ValueError('Invalid replay settings')
        if not isinstance(frames,list) or not 1<=len(frames)<=18000: raise ValueError('Invalid replay frame count')
        last=None
        for f in frames:
            if not isinstance(f,list) or len(f)!=2 or type(f[0]) is not int or (last is not None and f[0]!=last+1) or not valid_rows(f[1]) or not any(r[0]==0 for r in f[1]): raise ValueError('Invalid replay frame')
            last=f[0]
        self.results=data.get("results",[])
        super().__init__(frames)
    def close(self): pass
