"""Non-SDL integration smoke test. Pygame API stub validates Python control flow,
not pixel output, input hardware, real audio, or rendering performance.
Run: python tools/smoke_control_flow.py
"""
import sys
from pathlib import Path
from types import SimpleNamespace, ModuleType
from collections import defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

def noop(*args,**kwargs): pass
class Surface:
    def __init__(self,size,*args): self.size=tuple(map(int,size))
    def get_size(self): return self.size
    def get_width(self): return self.size[0]
    def get_height(self): return self.size[1]
    def convert(self): return self
    def convert_alpha(self): return self
    fill=blit=set_at=noop
class Rect:
    def __init__(self,x,y,w,h): self.x,self.y,self.w,self.h=map(int,(x,y,w,h))
    right=property(lambda s:s.x+s.w); bottom=property(lambda s:s.y+s.h)
    centerx=property(lambda s:s.x+s.w//2); centery=property(lambda s:s.y+s.h//2)
    topleft=property(lambda s:(s.x,s.y))
class Font:
    def __init__(self,name,size,**kwargs): self.h=size
    def size(self,text): return (int(len(text)*self.h*.62),self.h)
    def get_height(self): return self.h
    def render(self,text,*args): return Surface(self.size(text))
class Clock:
    def tick(self,*args): return 17
    def get_fps(self): return 60.

def run(trail=False):
    pg=ModuleType('pygame'); sys.modules['pygame']=pg
    pg.Surface,pg.Rect,pg.SRCALPHA=Surface,Rect,1
    pg.init=pg.quit=noop; pg.KEYDOWN=1; pg.QUIT=2
    # Key constants ordered for range checks in the game.
    keys=['1','2','3','4','5','6','7','F1','F2','F3','F4','F8','F9','F10','F11','F12','UP','DOWN','LEFT','RIGHT','RETURN','SPACE','ESCAPE','LSHIFT','RSHIFT','LCTRL','RCTRL',*'abcdefghijklmnopqrstuvwxyz']
    for i,k in enumerate(keys,100): setattr(pg,'K_'+k,i)
    pg.draw=SimpleNamespace(**{k:noop for k in ('line','lines','polygon','rect','circle','ellipse','arc')})
    pg.display=SimpleNamespace(set_mode=Surface,set_caption=noop,flip=noop)
    pg.transform=SimpleNamespace(smoothscale=lambda s,size:Surface(size))
    pg.font=SimpleNamespace(SysFont=Font); pg.time=SimpleNamespace(Clock=Clock)
    pg.joystick=SimpleNamespace(init=noop,get_count=lambda:0)
    def fail(*a,**k): raise RuntimeError('No mixer in smoke test')
    pg.mixer=SimpleNamespace(Sound=object,pre_init=noop,get_init=lambda:None,init=fail)
    frame=[-1]; events={1:['RETURN'],4:['F10'],5:['F8'],6:['v'],9:['v'],12:['v'],15:['F8'],18:['v'],21:['v'],24:['v'],25:['h'],26:['h'],27:['h'],28:['F11'],30:['j'],31:['j'],34:['F11'],109:['F12'],110:['p'],113:['F1'],118:['F4'],124:['p'],130:['F2'],150:['m'],158:['n'],166:['m'],172:['u'],175:['r'],190:['ESCAPE'],192:['DOWN']*4+['RIGHT'],193:['UP']*4+['RETURN'],210:['ESCAPE'],212:['DOWN']*4+['RIGHT'],213:['UP']*4+['RETURN'],245:['p'],250:['ESCAPE']}
    events={k+(185 if k>1 else 0):v for k,v in events.items()}
    end_frame=445
    mountain='--mountain' in sys.argv
    if mountain:
        events={1:['RETURN'],4:['F10'],7:['j'],12:['F1'],17:['F2'],22:['u'],27:['F3'],32:['F4'],37:['F8'],42:['v'],47:['v'],52:['v'],57:['j'],60:['F10'],62:['h'],67:['h'],72:['h']}
        end_frame=85
    if trail:
        # Isolate the ford render/physics path; spawn inside the water for a
        # short smoke test rather than waiting for a full manual approach.
        events={1:['RETURN'],4:['F10'],5:['F8'],6:['v'],9:['v'],12:['v'],15:['F8'],18:['v'],21:['v'],24:['v'],35:['F1'],45:['F2'],55:['p'],60:['F3'],70:['p'],80:['l'],85:['d']}
        end_frame=100
    def get():
        frame[0]+=1
        if frame[0]>=end_frame: return [SimpleNamespace(type=pg.QUIT)]
        return [SimpleNamespace(type=pg.KEYDOWN,key=getattr(pg,'K_'+k)) for k in events.get(frame[0],[])]
    def pressed():
        keys=defaultdict(bool); keys[pg.K_UP]=True
        if 225<=frame[0]<245: keys[pg.K_LSHIFT]=True
        if 250<=frame[0]<265: keys[pg.K_LCTRL]=True
        return keys
    pg.event=SimpleNamespace(get=get); pg.key=SimpleNamespace(get_pressed=pressed)
    import polyrally
    recovered=[0]; original_recover=polyrally.Recovery.recover
    def counted_recover(self,*args,**kwargs):
        anchor=original_recover(self,*args,**kwargs)
        if anchor is not None: recovered[0]+=1
        return anchor
    polyrally.Recovery.recover=counted_recover
    hud_text=[]; hud_rows={}
    if mountain:
        original_panel=polyrally.Panels.draw
        def checked_panel(self,screen,cache,rows,x,bottom,max_width,**kwargs):
            if bottom>screen.get_height()//2:
                hud_rows[frame[0]]=(bottom,[text for _,text,_ in rows])
            return original_panel(self,screen,cache,rows,x,bottom,max_width,**kwargs)
        polyrally.Panels.draw=checked_panel
        original_render=Font.render
        def checked_render(self,text,*args):
            hud_text.append(text); return original_render(self,text,*args)
        Font.render=checked_render
        stages=polyrally.get_all_stages(); chosen=next(s for s in stages if s['id']=='lovcen')
        polyrally.get_all_stages=lambda:[chosen]
        def menu(screen,clock,stages,font,font_sm,font_lg,state,**kwargs):
            state.update(stage_idx=0,opponents=0,race_mode='TIME TRIAL')
            return True,pg.display.set_mode((800,600))
        polyrally.run_start_menu=menu
    captures_png=[]
    captures_csv=[]
    def stop_capture(self):
        self.active=False; captures_csv.extend(self.rows); self.rows=[]
    polyrally.PerformanceCapture.stop=stop_capture
    polyrally.save_screenshot=lambda *args: captures_png.append(True)
    polyrally.load_records=lambda:{}; polyrally.save_records=lambda r:None
    if trail:
        stages=polyrally.get_all_stages(); stage=next(s for s in stages if s.get('trail'))
        stage['routes'][0]['start']=stage['roads'][0]['points'][42]
        polyrally.get_all_stages=lambda:[stage]
        water_calls=[0]; orig_clip=polyrally.trail_model.clip_above
        def counted_clip(*a,**k):
            water_calls[0]+=1; return orig_clip(*a,**k)
        polyrally.trail_model.clip_above=counted_clip
        captures=[]; orig_record=polyrally.ReplayManager.record
        def record(self,*a,**k):
            captures.append((a[10],a[12])); return orig_record(self,*a,**k)
        polyrally.ReplayManager.record=record
    # Prove that actual box rendering reaches every mode, not just the key handlers.
    modes=set(); box_draw=polyrally.draw_solid_box
    def checked_box(*args,**kwargs):
        mode=int(kwargs.get('wireframe',args[-1]))
        modes.add(mode)
        return box_draw(*args,**kwargs)
    polyrally.draw_solid_box=checked_box
    steps=[0]; original=polyrally.RaceField.step
    def counted(self,*args,**kwargs):
        steps[0]+=1; return original(self,*args,**kwargs)
    polyrally.RaceField.step=counted
    try: polyrally.main()
    except SystemExit as exc:
        assert exc.code==0 and frame[0]>=end_frame,(exc.code,frame[0])
    if mountain:
        assert recovered[0]>0,recovered
        assert any("RECOVERY / +5s / UNRANKED" in t for t in hud_text),hud_text[-10:]
        assert any('km/h' in t for t in hud_rows[61][1]),hud_rows.get(61)
        assert not any('km/h' in t for t in hud_rows[14][1]),hud_rows.get(14)
        assert 63 not in hud_rows and 68 in hud_rows and 73 in hud_rows,hud_rows.keys()
        assert len(hud_rows[68][1])>len(hud_rows[73][1]),(hud_rows[68],hud_rows[73])
        print('PASS: Lovcen world, recovery, HUD modes, collider overlay, four cameras and three render modes (stub only)')
        return
    if trail:
        assert steps[0]==0 and water_calls[0]>0 and captures, (steps,water_calls)
        assert all(-1<=g<=2 and surf=='water' for g,surf in captures),captures[-5:]
        print('PASS: isolated trail ford, technical two-gear sector, water-plane clipping, camera/replay and graphics switches (stub only)')
        return
    assert captures_csv and all(r["frame_ms"]>=0 for r in captures_csv), "F11 capture failed"
    assert all(r["version"]=="0.13.3" and r["width"]>0 and r["height"]>0 and "x_m" in r and "route" in r for r in captures_csv), "F11 metadata missing"
    assert captures_png, "F12 was not dispatched"
    assert steps[0]>40,steps
    assert modes=={0,1,2},modes
    print('PASS: menu, race driving, Shift/Ctrl, replay/cameras, stage/route/restart, return to menu, solo/ghost modes, HIGH/LOW and all V modes (stub only)')

if __name__=='__main__': run('--trail' in sys.argv)
