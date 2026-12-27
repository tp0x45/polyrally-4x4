"""Small keyboard-driven LAN launcher; delegates validation to lan.options.
No sockets until the user launches a session.
"""
import ipaddress
from lan import STAGES, options
from lan_race import RACE_STAGES, DIFFICULTIES
from vehicles import VEHICLE_ORDER, VEHICLES
from physics import PROFILES

class Setup:
    def __init__(self, garage):
        self.role='HOST';self.mode='free';self.stage=STAGES[0];self.players=2;self.ai=0;self.laps=1
        self.difficulty=garage['difficulty'];self.profile=garage['profile'];self.boost=True
        self.car=garage['car_key'];self.tuned=garage['rally_tuned'];self.assist=garage['assist']
        self.address='127.0.0.1';self.res=garage['res_idx'];self.low=garage['detail']=='LOW'
    def fields(self):
        base=['role']
        host=['mode','stage','players']+(['ai','laps','difficulty'] if self.mode=='race' else [])+['profile','boost']
        return base+(host if self.role=='HOST' else ['address'])+['car','tuned','assist','launch']
    def change(self,key,delta):
        choices={'role':('HOST','JOIN'),'mode':('free','race'),'stage':RACE_STAGES if self.mode=='race' else STAGES,
                 'players':(1,2,3,4) if self.mode=='race' else (2,3,4),'ai':tuple(range(max(0,2-self.players),5-self.players)),
                 'laps':(1,3,5),'difficulty':DIFFICULTIES,'profile':PROFILES,'boost':(True,False),
                 'car':VEHICLE_ORDER,'tuned':(False,True),'assist':(True,False)}.get(key)
        if not choices:return
        old=getattr(self,key);setattr(self,key,choices[(choices.index(old)+delta)%len(choices)] if old in choices else choices[0])
        if self.mode=='free':
            self.ai=0;self.players=max(2,self.players)
        else:
            if self.stage not in RACE_STAGES:self.stage=RACE_STAGES[0]
            self.ai=max(2-self.players,min(self.ai,4-self.players))
    def argv(self):
        if self.role=='JOIN':
            address=str(ipaddress.IPv4Address(self.address));args=['--join',address]
        else:
            args=['--host','--mode',self.mode,'--stage',self.stage,'--players',str(self.players),'--ai',str(self.ai),'--laps',str(self.laps),'--difficulty',self.difficulty,'--profile',self.profile]
            if not self.boost:args.append('--no-boost')
        args+=['--car',self.car,'--res',str(self.res)]
        if self.low:args.append('--low')
        if self.tuned:args.append('--tuned')
        if not self.assist:args.append('--no-assist')
        options(args)
        return args
    def display(self,key,titles):
        if key=='launch':return 'ENTER TO LAUNCH'
        if key=='stage':return titles.get(self.stage,self.stage)
        if key=='car':return VEHICLES[self.car]['name']
        if key=='mode':return 'QUICK RACE' if self.mode=='race' else 'FREE DRIVE'
        val=getattr(self,key)
        return ('ON' if val else 'OFF') if type(val) is bool else str(val)

def run_setup(pg,screen,clock,font,font_sm,font_lg,garage,stages):
    model=Setup(garage);titles={s['id']:s['title'] for s in stages};sel=0;error=''
    while True:
        clock.tick(60)
        for event in pg.event.get():
            if event.type==pg.QUIT:return None
            if event.type!=pg.KEYDOWN:continue
            fields=model.fields();key=fields[sel];k=event.key
            if k==pg.K_ESCAPE:return None
            if k==pg.K_UP:sel=(sel-1)%len(fields)
            elif k==pg.K_DOWN:sel=(sel+1)%len(fields)
            elif k in (pg.K_LEFT,pg.K_RIGHT):model.change(key,1 if k==pg.K_RIGHT else -1);sel=min(sel,len(model.fields())-1)
            elif k==pg.K_RETURN:
                if key=='launch':
                    try:return model.argv()
                    except (ValueError,SystemExit):error='Invalid configuration or IPv4 address'
                elif key!='address':model.change(key,1);sel=min(sel,len(model.fields())-1)
                else:sel=(sel+1)%len(fields)
            elif key=='address':
                if k==getattr(pg,'K_BACKSPACE',-1):model.address=model.address[:-1]
                else:
                    ch=getattr(event,'unicode','')
                    if ch and ch in '0123456789.' and len(model.address)<15:model.address+=ch
        w,h=screen.get_size();screen.fill((19,29,39));screen.blit(font_lg.render('LAN MULTIPLAYER SETUP',True,(245,209,133)),(24,18))
        fields=model.fields();step=min(30,max(21,(h-125)//len(fields)))
        for i,key in enumerate(fields):
            y=62+i*step
            if i==sel:pg.draw.rect(screen,(43,66,86),(18,y-2,w-36,step-2),border_radius=4)
            label={'role':'ROLE','players':'HUMAN PLAYERS','ai':'AI OPPONENTS','address':'HOST IPv4','launch':'START','tuned':'RALLY TUNE'}.get(key,key.upper())
            screen.blit(font.render(label,True,(175,204,218)),(28,y));screen.blit(font.render(model.display(key,titles),True,(245,235,211)),(w//2,y))
        screen.blit(font_sm.render('UP/DOWN: select | LEFT/RIGHT: change | ENTER: confirm | ESC: back',True,(185,213,222)),(24,h-49))
        screen.blit(font_sm.render(error or 'JOIN: edit IPv4 with digits, dots and Backspace. Default UDP port 45621.',True,(244,202,133)),(24,h-27))
        pg.display.flip()
