#!/usr/bin/env python3
"""Original engineering diagrams and design sketches; SVG source, optional PNG via CairoSVG."""
from pathlib import Path
from xml.sax.saxutils import escape
import math
ROOT=Path(__file__).resolve().parents[1]/'docs/images'
INK='#243b48'; CREAM='#f8f5eb'; GREEN='#779266'; ROAD='#596771'; SAND='#c7ad7b'; BLUE='#79a5bc'; GOLD='#d8ad60'; RED='#bc6e58'
class Plate:
    def __init__(self,title,subtitle,w=960,h=480):
        self.w=w;self.h=h;self.p=[];self.rect(0,0,w,h,CREAM,0);self.rect(0,0,w,76,INK,0);self.text(30,34,title,25,'#ffffff',True);self.text(30,58,subtitle,13,'#d3e3e8')
    def rect(self,x,y,w,h,c,r=7,stroke='none',sw=1): self.p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}" stroke="{stroke}" stroke-width="{sw}"/>')
    def path(self,d,c='none',stroke='none',sw=1,dash=''): self.p.append(f'<path d="{d}" fill="{c}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round" {f"stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>')
    def text(self,x,y,t,size=14,c=INK,bold=False,center=False): self.p.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans, sans-serif" font-size="{size}" fill="{c}" font-weight="{"bold" if bold else "normal"}" text-anchor="{"middle" if center else "start"}">{escape(t)}</text>')
    def line(self,x,y,X,Y,c=INK,sw=2,dash=''): self.path(f'M{x} {y} L{X} {Y}',stroke=c,sw=sw,dash=dash)
    def arrow(self,x,y,X,Y,c=INK):
        self.line(x,y,X,Y,c,2.5);a=math.atan2(Y-y,X-x);self.path(f'M{X-10*math.cos(a-.55)} {Y-10*math.sin(a-.55)} L{X} {Y} L{X-10*math.cos(a+.55)} {Y-10*math.sin(a+.55)}',stroke=c,sw=2.5)
    def circle(self,x,y,r,c,stroke='none',sw=1):self.p.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" stroke="{stroke}" stroke-width="{sw}"/>')
    def car(self,x,y,a=0,c='#e4e5dc',scale=1):
        self.p.append(f'<g transform="translate({x} {y}) rotate({a}) scale({scale})">');self.rect(-13,-24,26,48,c,4,INK,1.8);self.rect(-10,-13,20,12,'#507486',1);self.rect(-10,10,20,7,'#507486',1)
        for X in (-15,11):
            for Y in (-17,10):self.rect(X,Y,4,9,'#252d32',1)
        self.p.append('</g>')
    def road(self,d,w=28): self.path(d,stroke=SAND,sw=w+10);self.path(d,stroke=ROAD,sw=w);self.path(d,stroke='#e9d4a0',sw=1.4,dash='7 7')
    def save(self,folder,name):
        path=ROOT/folder/(name+'.svg');path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">'+''.join(self.p)+'</svg>\n')
        try:
            import cairosvg
            cairosvg.svg2png(url=str(path),write_to=str(ROOT/'previews'/(name+'.png')),output_width=self.w*1.5,output_height=self.h*1.5)
        except ImportError: pass

p=Plate('WORLD INTEGRITY / Road, terrain and visibility','v0.11.5  •  Implemented visual remedies and their limits',h=530)
for x,label in [(25,'01  Independent surfaces'),(495,'02  Connected visual shoulders')]:
    p.rect(x,99,440,190,'#d6e5e9');p.text(x+15,125,label,16,INK,True)
    if x==25:
        p.path(f'M{x} 253 L{x+90} 223 L{x+165} 147 L{x+240} 215 L{x+325} 266 L{x+440} 207 V289 H{x}Z',GREEN)
        p.path(f'M{x+8} 242 L{x+100} 215 L{x+170} 202 L{x+250} 221 L{x+330} 244 L{x+432} 196',stroke=ROAD,sw=9)
        p.arrow(x+170,164,x+170,198,RED);p.text(x+182,165,'Intrusion',12,RED,True);p.text(x+306,279,'Gap',12,INK,True)
    else:
        p.path(f'M{x} 253 L{x+90} 223 L{x+165} 147 L{x+240} 215 L{x+325} 266 L{x+440} 207 V289 H{x}Z',GREEN)
        p.path(f'M{x+8} 242 L{x+100} 215 L{x+170} 202 L{x+250} 221 L{x+330} 244 L{x+432} 196',stroke=SAND,sw=26)
        p.path(f'M{x+8} 242 L{x+100} 215 L{x+170} 202 L{x+250} 221 L{x+330} 244 L{x+432} 196',stroke=ROAD,sw=9)
        p.text(x+12,273,'Ribbons join deck edges to coarse ground',12,INK,True)
p.rect(25,312,440,180,'#dce6d4');p.text(40,338,'03  Matched building footprint',16,INK,True)
p.rect(45,350,100,120,ROAD,0);p.line(95,350,95,470,'#e6d4ac',1.5,'6 5');p.rect(160,350,20,120,'#a0b889',0)
p.rect(225,367,110,75,'#b68e65',3,INK,2);p.circle(280,404,36,'none',RED,2);p.rect(223,365,114,79,'none',0,INK,2);p.text(350,387,'Box',12,INK,True);p.text(350,405,'Old circle',12,RED);p.line(335,388,346,388);p.line(310,414,346,406,RED)
p.rect(495,312,440,180,'#d6e5e9');p.text(510,338,'04  Conservative terrain occlusion',16,INK,True);p.path('M495 470 L560 460 L665 371 L720 378 L780 462 L935 455 V492 H495Z',GREEN)
p.circle(535,450,5,INK);p.text(510,439,'Eye',12);p.rect(833,417,42,36,'#b68e65',1,INK);p.circle(854,435,30,'none',RED,1.5);p.line(535,450,854,405,RED,1.5,'5 4');p.line(535,450,884,435,RED,1.5,'5 4');p.text(655,357,'Ridge blocks whole bound',12,INK,True)
p.text(25,514,'Visual remedies, not a new depth buffer. The physical heightfield and road centerlines remain unchanged.',13,INK);p.save('diagrams','world_integrity')

p=Plate('RECOVERY / Return without restarting','v0.11.5  •  Safe anchors, traffic clearance and ranking protection',h=465)
p.rect(25,100,540,335,GREEN);p.road('M70 430 V321 Q70 240 225 228 Q415 215 420 105',47);p.car(80,315,25);p.circle(105,280,28,'none','#d9f1bd',3);p.car(105,280,43,'#dbe9d7');p.car(460,354,112,GOLD);p.path('M105 280 Q248 295 460 354',stroke=RED,sw=3,dash='8 5');p.arrow(440,335,132,280,'#e9f3d3');p.text(38,170,'SAFE ROAD',16,'#f5f5e9',True);p.text(310,399,'LOST / STUCK',16,'#f5f5e9',True);p.text(155,267,'Recover to recent clear anchor',13,'#f5f5e9',True)
for y,title,body in [(111,'Sample safe positions','Grounded, interior, no stunt or ford'),(191,'Request recovery','U or far off course for about 2 s'),(271,'Select clear anchor','Avoid nearby rivals; reset velocities'),(351,'Resume session','+5 s and UNRANKED in timed modes')]:
    p.rect(590,y,345,60,'#e4ebe2',6,'#aabdab');p.text(605,y+23,title,16,INK,True);p.text(605,y+43,body,12)
    if y<351:p.arrow(762,y+60,762,y+78)
p.save('diagrams','vehicle_recovery')

p=Plate('STUNT FOUNDATIONS / Local coordinates','v0.11.5  •  Orientation-aware geometry, contact and launch',h=400)
for x,a,label in [(170,0,'Legacy +Z'),(480,48,'Oblique 48°'),(790,180,'Opposite straight 180°')]:
    p.rect(x-137,99,274,244,GREEN);p.p.append(f'<g transform="translate({x} 214) rotate({a})">');p.road('M0 98 V-98',46);p.rect(-23,-15,46,35,GOLD,0,INK)
    for Y in (-8,2,12):p.line(-22,Y,22,Y,'#a27f47',1.7)
    p.arrow(0,80,0,-70,'#fff0ca');p.car(0,52,0,scale=.7);p.p.append('</g>');p.text(x,364,label,15,INK,True,True)
p.text(25,389,'Shared world ↔ local transform. Current tracks still use yaw = 0; rotated placements are synthetic tests.',13);p.save('diagrams','oriented_stunts')

p=Plate('LEVEL DESIGN / Speedway II and Stunt Park II','Future concepts, not implemented in v0.11.5',h=545)
p.rect(25,100,440,365,GREEN);p.road('M95 405 V174 Q95 135 135 135 H360 Q405 135 405 180 V395 Q405 435 363 435 H300 L263 402 L225 435 H140 Q95 435 95 405Z',30)
for x,y in [(95,337),(405,320),(405,365)]:p.rect(x-15,y-12,30,24,GOLD,1,INK)
for x,y in [(95,240),(405,225)]:p.p.append(f'<ellipse cx="{x}" cy="{y}" rx="20" ry="32" fill="{ROAD}" stroke="#e8e9dc" stroke-width="4"/>')
p.rect(212,118,70,34,'#9eadaf',3,INK);p.text(247,179,'TUNNEL / BRIDGE',12,'#fff1d4',True,True);p.text(118,340,'BIG JUMP',12,'#fff1d4',True);p.text(119,240,'LOOP A',12,'#fff1d4',True);p.text(382,225,'LOOP B',12,'#fff1d4',True,True);p.text(376,343,'RHYTHM',12,'#fff1d4',True,True);p.text(263,388,'CHICANE',12,'#fff1d4',True,True);p.text(245,285,'SPEEDWAY II',22,'#fff1d4',True,True)
p.rect(495,100,440,365,GREEN);p.road('M545 150 H885 V415 H545Z',24)
for x,y,w,h,col,t in [(565,172,140,105,'#b2a47d','JUMP ZONE'),(725,172,140,105,'#879f78','LOOP ZONE'),(565,296,140,96,'#6e9295','FORD / ROCKS'),(725,296,140,96,'#7c8588','DRIFT & BATTLE')]:
    p.rect(x,y,w,h,col,5);p.text(x+w/2,y+h-10,t,11,'#fff7e5',True,True)
for x in (590,650):p.path(f'M{x} 240 V212 L{x+37} 190 V240Z',GOLD,INK,1.5)
for x in (760,825):p.p.append(f'<ellipse cx="{x}" cy="215" rx="14" ry="24" fill="{ROAD}" stroke="#e8e9dc" stroke-width="4"/>')
p.car(770,335,-30);p.car(819,347,30,RED);p.path('M583 316 l14 -13 15 16 M637 347 l12 -14 17 16 M654 315 l10 -10 15 14',ROAD,INK,1.4)
p.text(25,494,'Speedway: memorable stunt sequence and recovery space.',14,INK,True);p.text(495,494,'Park: recognizable zones and open free-drive play.',14,INK,True);p.text(25,521,'Placement, approach speed, clearance, AI and checkpoint geometry still need validation.',13);p.save('concepts','stunt_track_expansion')

p=Plate('MONTENEGRO / More distinct rally experiences','Future design storyboard  •  Not actual road geometry',h=530)
sectors=[('DURMITOR','Forest / village / open crest','#b9c9ce','#e6e9e6',True),('LOVCEN','Technical climb / hairpins / viewpoint','#8e9f7d','#adb2a1',False),('SKADAR','Gravel jump / reeds / village','#7e9b62','#91a3ac',False),('COAST','City / mountain pass / seaside','#849f7a','#9eb3ba',False),('MORACA','Tunnel / bridge / rock passage','#8e9a78','#9da6a6',False),('RALLYCROSS','Mixed grip / drift / short jumps','#92a16f','#a3b9c2',False)]
for i,(name,desc,land,mnt,snow) in enumerate(sectors):
    x=25+(i%3)*305;y=100+(i//3)*201;p.rect(x,y,285,177,'#a8c1ce');p.path(f'M{x} {y+75} L{x+58} {y+15} L{x+110} {y+58} L{x+180} {y+9} L{x+285} {y+65} V{y+177} H{x}Z',mnt);p.path(f'M{x} {y+88} Q{x+115} {y+58} {x+285} {y+80} V{y+177} H{x}Z',land)
    if i in (2,3):p.path(f'M{x+209} {y+145} Q{x+220} {y+78} {x+285} {y+84} V{y+177} H{x+191}Z',BLUE)
    p.road(f'M{x+15} {y+177} Q{x+162} {y+125} {x+108} {y+96} Q{x+74} {y+74} {x+250} {y+54}',17);p.car(x+89,y+144,53,scale=.55)
    if i in (0,2,3):p.rect(x+165,y+92,37,24,'#c3a88e',0,INK);p.path(f'M{x+160} {y+92} L{x+184} {y+76} L{x+207} {y+92}Z',RED,INK,1)
    if i==4:p.rect(x+203,y+43,40,27,ROAD,4,INK);p.rect(x+210,y+49,26,21,'#252f36',5)
    p.rect(x,y,285,38,INK,0);p.text(x+9,y+16,name,13,'white',True);p.text(x+9,y+31,desc,10,'#d4e3e8')
p.text(25,513,'Extreme Trail: alternate fast connectors with slow water, mud, climb and rock sections.',14,INK,True);p.save('concepts','rally_redesign_storyboard')

p=Plate('MULTIPLAYER / One simulation, two views','Design decision: LAN first; split-screen deferred. Neither mode is implemented.',h=535)
for x,title,sub in [(25,'HOST / PLAYER 1','Authoritative world at 60 Hz'),(495,'CLIENT / PLAYER 2','Predicted local car + interpolated remote car')]:
    p.rect(x,100,440,320,'#d9e4e7',8,'#9db5c0');p.text(x+15,127,title,18,INK,True);p.text(x+15,149,sub,12)
    p.rect(x+20,169,400,110,GREEN);p.road(f'M{x+40} 274 L{x+201} 174 H{x+230} L{x+390} 274',35);p.car(x+205,240,0,'#e1e7e3' if x==25 else GOLD,scale=.8);p.rect(x+20,292,400,37,INK);p.text(x+220,315,'Independent input, camera and audio',13,'white',True,True)
    p.rect(x+20,345,400,53,'#a7bfaf');p.text(x+220,367,'Physics & collisions' if x==25 else 'Snapshots + reconciliation',15,INK,True,True);p.text(x+220,386,'Race state, stunt events' if x==25 else 'Send sequenced input',12,INK,False,True)
p.arrow(440,350,520,350,RED);p.arrow(520,393,440,393,INK);p.rect(448,361,64,22,CREAM,4,INK);p.text(480,376,'LAN',11,INK,True,True)
p.text(25,450,'Split-screen alternative',15,INK,True);p.rect(25,461,125,55,INK);p.rect(31,467,113,20,BLUE,1);p.rect(31,491,113,20,GREEN,1);p.text(167,482,'Two camera passes / one CPU',12);p.text(167,501,'No network, shared controls',12)
p.text(495,450,'Contact model goal',15,INK,True);p.car(550,491,30,'#dce5de',.7);p.car(592,482,-12,GOLD,.7);p.arrow(553,488,521,507,RED);p.arrow(591,483,621,464,RED);p.text(643,482,'Mass and relative velocity',12);p.text(643,501,'Symmetric lateral response',12);p.save('concepts','lan_multiplayer')

p=Plate('TRACK PACING / Intensity, not just distance','Future design targets  •  Illustrative, not measured player speeds',h=440)
labels=['Start','Water','Forest','Mud','Climb','Crest','Rocks','Finish']; old=[24,12,24,24,12,24,12,24]; new=[40,12,35,22,15,35,12,40]
p.rect(25,99,910,283,'#e5ede6',7);p.text(45,125,'EXTREME TRAIL II — indicative target speed (km/h)',17,INK,True)
for v in range(0,41,10):
    yy=325-v*4.1;p.line(80,yy,900,yy,'#b0c0b3',1);p.text(45,yy+4,str(v),12)
for i,t in enumerate(labels):p.text(90+i*112,353,t,12,INK,True,True)
for values,col in [(old,'#9e9c96'),(new,'#417d6a')]:
    pts=[(90+i*112,325-v*4.1) for i,v in enumerate(values)];p.path('M'+' L'.join(f'{x} {y}' for x,y in pts),stroke=col,sw=3)
    for x,y in pts:p.circle(x,y,4,col)
p.line(55,407,93,407,'#9e9c96',3);p.text(103,412,'Current trial character',13);p.line(340,407,378,407,'#417d6a',3);p.text(388,412,'Proposed faster connectors',13);p.text(678,412,'Technical obstacles stay slow',13,INK,True);p.save('concepts','track_pacing')
