"""Offline map + axonometric loop path, generated from actual stage data (Pillow optional)."""
import math,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from world import get_all_stages
from stunts import loop_pose,loop_lane
s=get_all_stages(); stage=s[-1]; road=stage['roads'][0]; pts=road['points']; lp=s[0]['loops'][0]
img=Image.new('RGB',(1080,750),(23,34,43)); d=ImageDraw.Draw(img)
font=lambda n,b=False: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
H=font(26,True); T=font(18,True); F=font(15); S=font(12)
cream=(241,223,171); grey=(183,202,211); yellow=(242,188,87); blue=(105,189,205)
d.text((24,18),'POLY RALLY 4x4 | v0.9.9',font=H,fill=cream)
d.text((25,55),'Actual stage coordinates and assisted loop path — offline engineering preview',font=F,fill=grey)
d.rounded_rectangle((24,91,525,720),radius=10,fill=(34,50,57)); d.rounded_rectangle((544,91,1055,720),radius=10,fill=(34,50,57))
d.text((42,110),'MORAČA CANYON RALLY',font=T,fill=cream);d.text((42,139),'3.68 km  /  22 checkpoints  /  point-to-point',font=F,fill=grey)
scale=.148; X=230; Y=685
P=lambda x,z:(X+x*scale,Y-z*scale)
river=[P(130+12*math.sin((z-2000)*.003),z) for z in range(0,3401,20)]
d.line(river,fill=(64,130,152),width=14);d.line([P(x,z) for x,y,z in pts],fill=(171,162,135),width=8);d.line([P(x,z) for x,y,z in pts],fill=(92,102,109),width=5)
for x,z,dx,dz,w in stage['routes'][0]['gates']:
    a,b=P(x,z); d.ellipse((a-2,b-2,a+2,b+2),fill=yellow)
for label,x,z in [('START',0,0),('TUNNEL 1',0,320),('TUNNEL 2',0,1380),('BRIDGE',130,2000),('FINISH',360,3350)]:
    a,b=P(x,z);d.ellipse((a-4,b-4,a+4,b+4),fill=blue);d.line((a,b,a+28,b),fill=blue);d.text((a+32,b-8),label,font=S,fill=cream)
d.text((42,688),'River and roads are stylized, not surveyed GIS data.',font=S,fill=grey)
d.text((562,110),'SPLIT-LANE LOOP',font=T,fill=cream);d.text((562,139),'Left climb → right descent → exit or repeat',font=F,fill=grey)
# Axonometric projection, local coordinates around the ring
P3=lambda p:(800+(p[0]-lp['x'])*10+(p[2]-lp['z'])*8,485-(p[1]-lp['y_base'])*11+(p[2]-lp['z'])*2.4)
for x in (-6.5,0,6.5):d.line([P3((x,0,lp['z']-23)),P3((x,0,lp['z']+23))],fill=(100,116,116),width=2)
lane,w=loop_lane(lp)
for x,za,zb,col in [(-lane,-22,0,(85,145,132)),(lane,0,22,blue)]:d.line([P3((x,0,lp['z']+za)),P3((x,0,lp['z']+zb))],fill=col,width=10)
for branch,col in ((False,yellow),(True,blue)):
    angles=[i*math.tau/128 for i in range(129)]; points=[P3(loop_pose(lp,a,exit_right=branch)) for a in angles]
    d.line(points,fill=col,width=5)
for label,point,offset,col in [('LEFT ENTRY',(-lane,0,lp['z']-20),(-32,15),cream),('RIGHT EXIT',(lane,0,lp['z']+20),(-25,13),blue),('REPEAT BRANCH',loop_pose(lp,1.89*math.pi),(-120,20),yellow)]:
    a,b=P3(point);d.ellipse((a-4,b-4,a+4,b+4),fill=col);d.text((a+offset[0],b+offset[1]),label,font=S,fill=col)
d.text((562,625),'Release Left before the lower turn to exit right.',font=F,fill=grey);d.text((562,650),'Hold Left at the branch decision to repeat.',font=F,fill=grey)
d.text((562,688),'Path diagram, not an in-game screenshot.',font=S,fill=grey)
img.save(root/'docs/scenic_preview.png')
