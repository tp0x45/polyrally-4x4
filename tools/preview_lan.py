"""Reproduce the original LAN diagrams and measured v0.12.0 benchmark panel.
SVG only requires stdlib; optional CairoSVG writes PNG previews.
"""
from pathlib import Path
from xml.sax.saxutils import escape
import json
ROOT=Path(__file__).resolve().parents[1]; diagrams=ROOT/'docs/images/diagrams'; previews=ROOT/'docs/images/previews'
BG='#f2f5f4'; INK='#233c47'; MUT='#57727d'; TEAL='#4c7d75'; BLUE='#6a91a9'; GOLD='#d0aa65'; WHITE='#ffffff'
class Sheet:
    def __init__(self,title,subtitle,h=740):
        self.h=h;self.p=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{h}" viewBox="0 0 1200 {h}"><rect width="1200" height="{h}" fill="{BG}"/>'];self.text(35,48,title,30,bold=True);self.text(35,78,subtitle,17,MUT)
    def rect(self,x,y,w,h,fill=WHITE,stroke='#c6d2d3',r=10):self.p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>')
    def text(self,x,y,t,size=18,color=INK,bold=False,anchor='start'):self.p.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{size}" font-weight="{"bold" if bold else "normal"}" fill="{color}" text-anchor="{anchor}">{escape(str(t))}</text>')
    def line(self,x1,y1,x2,y2,color=MUT,dash=False,arrow=False):
        self.p.append(f'<path d="M{x1} {y1} L{x2} {y2}" fill="none" stroke="{color}" stroke-width="2.5"'+(' stroke-dasharray="7 5"' if dash else '')+('/>'))
        if arrow:
            import math
            a=math.atan2(y2-y1,x2-x1);p=[(x2-12*math.cos(a-.5),y2-12*math.sin(a-.5)),(x2-12*math.cos(a+.5),y2-12*math.sin(a+.5))];self.p.append(f'<path d="M{p[0][0]} {p[0][1]} L{x2} {y2} L{p[1][0]} {p[1][1]}" stroke="{color}" stroke-width="2.5" fill="none"/>')
    def car(self,x,y,angle,color,scale=1):
        self.p.append(f'<g transform="translate({x} {y}) rotate({angle}) scale({scale})"><rect x="-31" y="-53" width="62" height="106" rx="8" fill="{color}" stroke="#2d4048" stroke-width="2"/><rect x="-23" y="-35" width="46" height="27" rx="3" fill="#4d7184"/><rect x="-23" y="23" width="46" height="15" rx="3" fill="#4d7184"/><path d="M-33 -35 V-19 M33 -35 V-19 M-33 20 V38 M33 20 V38" stroke="#283138" stroke-width="9"/><rect x="-37" y="-57" width="74" height="114" rx="2" fill="none" stroke="#eef0df" stroke-width="2" stroke-dasharray="5 4"/></g>')
    def save(self,name):
        p=diagrams/(name+'.svg');p.write_text(''.join(self.p)+'</svg>')
        try:
            import cairosvg
            cairosvg.svg2png(url=str(p),write_to=str(previews/(name+'.png')))
        except ImportError:print('Optional CairoSVG not installed')

s=Sheet('Mass-weighted vehicle contact','v0.12.0 foundation / v0.12.1 authoritative LAN contact model',730)
s.rect(35,105,660,580,'#52616a','#52616a');s.line(365,120,365,670,'#d5c28f',True)
s.car(289,415,27,'#a0ae81',1.65);s.car(432,270,-12,'#d8b36c',1.25)
s.p.append('<circle cx="360" cy="346" r="10" fill="#f6d084" stroke="#fff2ce" stroke-width="3"/>');s.line(290,415,174,505,'#f6dfa9',arrow=True);s.line(432,270,556,180,'#f6dfa9',arrow=True)
s.text(58,145,'Approximate oriented footprints',20,'#e9f1eb',True);s.text(58,650,'DEFENDER / heavier vehicle',19,'#f1e9d0',True);s.text(670,163,'YUGO / lighter vehicle',19,'#f1e9d0',True,'end')
s.rect(718,105,447,580);s.text(742,145,'One shared contact response',24,bold=True)
for y,a,b in [(195,'1. Detect overlap','Planar oriented rectangles.'),(278,'2. Resolve closing velocity','Mass-weighted equal/opposite impulse.'),(361,'3. Separate footprints','Bounded position correction.'),(444,'4. Recheck static obstacles','Avoid pushing cars through objects.'),(527,'5. Broadcast the result','Host owns both updated states.')]:
    s.text(744,y,a,19,TEAL,True);s.text(744,y+29,b,17,MUT)
s.text(744,635,'No yaw impulse or body deformation.',15,MUT);s.text(744,660,'Loop occupants / different heights excluded.',15,MUT);s.save('lan_contacts_0121')
old=json.loads((ROOT/'docs/data/multi_vehicle_0120.json').read_text());user=json.loads((ROOT/'docs/data/multi_vehicle_0120_user.json').read_text())['results']
s=Sheet('Multi-vehicle physics timing','Actual headless v0.12.0 measurements • 600 ticks per configuration • lower is better',760)
s.rect(35,105,1130,440);s.text(59,145,'Simulation time (milliseconds)',22,bold=True)
for j,(title,col) in enumerate([('Development median',BLUE),('User median',TEAL),('User P95',GOLD)]):s.rect(59+j*340,166,18,18,col,col,2);s.text(85+j*340,181,title,16)
left=200;scale=1300
for v in [0,.1,.2,.3,.4,.5,.6,.7]:
    x=left+v*scale;s.line(x,211,x,505,'#dce4e3');s.text(x,529,f'{v:.1f}',14,MUT,anchor='middle')
for i,(a,b) in enumerate(zip(old,user)):
    y=216+i*74;s.text(58,y+30,f'{i+1} car'+('s' if i else ''),19,bold=True)
    for j,(v,col) in enumerate([(a['median_ms'],BLUE),(b['median_ms'],TEAL),(b['p95_ms'],GOLD)]):
        yy=y+j*19;s.rect(left,yy,v*scale,15,col,col,2);s.text(left+v*scale+9,yy+13,f'{v:.4f}',14,INK)
s.rect(35,565,550,150);s.text(58,603,'4 cars / user measurement',21,bold=True);s.text(58,647,'0.5322 ms',34,TEAL,True);s.text(58,678,'Median = 3.2% of 16.67 ms at 60 Hz',17,MUT)
s.rect(605,565,560,150);s.text(628,603,'What this does NOT measure',21,bold=True);s.text(628,635,'No SDL rendering, sound, networking or race rules.',17,MUT);s.text(628,662,'Different traffic scenarios; not a scaling benchmark.',17,MUT);s.text(628,690,'541 contact events are not 541 unique crashes.',17,MUT);s.save('lan_timing_0121')
s=Sheet('LAN host / join — one world, four slots','v0.12.1 implemented Free Drive prototype / planned race and mixed-AI expansion',760)
s.rect(35,105,470,440,'#e5eeea');s.text(58,143,'HOST / PLAYER 1',24,bold=True);s.text(58,178,'Defines stage, physics, boost, player count',17,MUT)
for y,title,sub in [(201,'Local keyboard','Choose own vehicle + local view'),(282,'VehicleSession at 60 Hz','Full dynamics, six possible contact pairs'),(363,'Authoritative snapshot','Nominal 30 Hz / sequence by tick'),(444,'Host replay archive','60 Hz telemetry / up to five minutes')]:
    s.rect(58,y,422,66,TEAL if y==282 else WHITE,TEAL if y==282 else '#c6d2d3');s.text(76,y+26,title,19,WHITE if y==282 else INK,True);s.text(76,y+50,sub,16,'#e5f2ed' if y==282 else MUT)
s.rect(555,105,610,440);s.text(578,143,'CLIENTS / PLAYERS 2–4',24,bold=True)
for i in range(3):
    y=165+i*105;s.rect(578,y,560,88,'#e8eef0');s.text(598,y+27,f'P{i+2}  •  own car and keyboard',20,bold=True);s.text(598,y+53,'Input → host / snapshots → delayed interpolation',16,MUT);s.text(598,y+73,'One local renderer and audio output',15,MUT)
s.line(555,294,505,294,GOLD,arrow=True);s.line(505,376,555,376,TEAL,arrow=True);s.text(860,509,'Trusted IPv4 LAN / UDP port 45621',17,TEAL,True,'middle')
s.rect(35,565,1130,150);s.text(58,603,'Release sequence',21,bold=True)
for i,(v,a,b) in enumerate([('0.12.0','Full driving states','Headless test'),('0.12.1','LAN Free Drive','2–4 slots / host replay'),('0.12.2+','Race, ready state, AI fill','Recovery / latency polish')]):
    x=58+i*367;s.rect(x,620,343,70,TEAL if i==1 else '#edf2f2',TEAL if i==1 else '#c6d2d3');s.text(x+15,644,v+' — '+a,17,WHITE if i==1 else INK,True);s.text(x+15,669,b,16,'#e9f4ee' if i==1 else MUT)
s.save('lan_host_plan_0121')
s=Sheet('LAN lobby — ownership of settings','Reconstructed UI design sketch • actual v0.12.1 lobby is a compact text-based Pygame screen',680)
s.rect(35,108,1130,530,'#202f3a','#536c7a');s.text(65,157,'POLY RALLY 4x4 / LAN FREE DRIVE',27,'#edf2ef',True)
s.text(65,196,'HOST SETTINGS',19,'#a9c5c1',True)
for i,(a,b) in enumerate([('Stage','Stunt Park II'),('Physics','Arcade'),('Boost','Allowed'),('Slots','4 (fixed by host)')]):
    s.text(65,233+i*42,a,18,'#c4d2d6');s.text(300,233+i*42,b,18,'#f3f5ef',True)
s.text(620,196,'INDEPENDENT VEHICLE SELECTION',19,'#a9c5c1',True)
for i,(n,k,c) in enumerate([('P1 / HOST','Duster','#dce4df'),('P2','Niva','#a0ae81'),('P3','Golf II','#85a7b8'),('P4','Yugo','#d5b06c')]):
    y=213+i*80;s.rect(620,y,510,67,'#31434f','#536c7a',6);s.car(661,y+33,90,c,.43);s.text(706,y+28,n,18,'#f3f5ef',True);s.text(706,y+51,k,17,'#c4d2d6')
s.rect(65,432,480,78,'#4d7d74','#4d7d74');s.text(305,463,'ENTER / START — HOST ONLY',20,WHITE,True,'middle');s.text(305,488,'When the configured slots are occupied',16,'#e2f0e9',anchor='middle')
s.text(65,572,'1–7  Select own car     ESC  Leave',18,'#e7eee9');s.text(620,572,'Ready-state and AI filling: future work',17,'#d4b77d');s.save('lan_lobby_0121')
