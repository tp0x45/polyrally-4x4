"""Optional Pillow developer preview: actual route data and stunt geometry, not SDL screenshots."""
import sys, math, ast
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
root=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(root))
from world import get_all_stages
from terrain import height_at
s=get_all_stages()[0]; road=s['roads'][0]; pts=road['points']; rt=s['routes'][0]
fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; boldpath=fontpath.replace('.ttf','-Bold.ttf')
font=ImageFont.truetype(fontpath,15); small=ImageFont.truetype(fontpath,12); title=ImageFont.truetype(boldpath,23); sub=ImageFont.truetype(boldpath,15)
img=Image.new('RGB',(1020,730),(24,35,44)); d=ImageDraw.Draw(img)
d.text((24,18),'PODGORICA STUNT SPEEDWAY | v0.9.9',font=title,fill=(239,221,170));d.text((24,51),'Actual road centerline, surfaces, landmarks and directional checkpoints',font=font,fill=(188,205,213))
scale=.65; xmin=min(p[0] for p in pts); zmax=max(p[2] for p in pts)
def P(x,z): return (90+(x-xmin)*scale,92+(zmax-z)*scale)
# plot ground and canal
x,z,rx,rz=s['bridge_channel']; a=P(x-rx,z+rz);b=P(x+rx,z-rz);d.rounded_rectangle((*a,*b),radius=8,fill=(67,122,146))
for i,p in enumerate(pts):
 q=pts[(i+1)%len(pts)];a,b=P(p[0],p[2]),P(q[0],q[2]);d.line([a,b],fill=(152,143,113),width=14)
for i,p in enumerate(pts):
 q=pts[(i+1)%len(pts)];a,b=P(p[0],p[2]),P(q[0],q[2]);c={'asphalt':(111,119,124),'mud':(129,81,51),'gravel':(184,147,98)}[road['seg_surfaces'][i]];d.line([a,b],fill=c,width=9)
for i,g in enumerate(rt['gates'],1):
 x,z,dx,dz,w=g;a=P(x-dz*w,z+dx*w);b=P(x+dz*w,z-dx*w);d.line([a,b],fill=(237,215,150),width=2); x,y=P(x,z); d.ellipse((x-3,y-3,x+3,y+3),fill=(237,215,150))
for name,x,z,col in [('START',0,0,(108,217,165)),('JUMP',0,165,(251,193,86)),('LOOP',0,390,(251,193,86)),('TUNNEL',0,510,(148,205,225)),('MUD',410,400,(203,156,104)),('GRAVEL',410,195,(203,156,104)),('BRIDGE',200,-135,(148,205,225)),('GRANDSTAND',19,65,(240,158,118))]:
 px,py=P(x,z);d.ellipse((px-5,py-5,px+5,py+5),fill=col); dx=11 if x<100 else -11; w=d.textlength(name,font=small);d.text((px+dx if dx>0 else px+dx-w,py-10),name,font=small,fill=col)
d.text((24,684),'Road geometry from world.py  •  13 m wide  •  2.28 km  •  20 CPs  •  one timed lap',font=font,fill=(188,205,213))
# Side profile of actual shared ramp and loop data, right column.
from stunts import ramp_height, loop_pose
rp=s['ramps'][0]; lp=s['loops'][0]
d.rounded_rectangle((435,100,990,348),radius=8,fill=(34,49,59),outline=(73,90,102));d.text((451,114),'01 / CURVED RAMP',font=sub,fill=(239,221,170))
a,b=rp['z_start'],rp['z_end'];base=305;start=469;f=12
xy=[(start+(a+(b-a)*i/12-a)*f,base-(ramp_height(rp,a+(b-a)*i/12)-rp['y_base'])*f) for i in range(13)]
d.polygon([*xy,(xy[-1][0],base+2),(xy[0][0],base+2)],fill=(156,116,64));d.line(xy,fill=(240,210,127),width=4);d.line([(start,base),(964,base)],fill=(170,180,178),width=1)
for p in xy:d.ellipse((p[0]-2,p[1]-2,p[0]+2,p[1]+2),fill=(239,221,170))
d.text((451,146),'12 joined sections • height 4 m • length 40 m',font=font,fill=(188,205,213));d.text((451,327),'Shared physical height and visible deck',font=small,fill=(188,205,213))
d.rounded_rectangle((435,365,990,656),radius=8,fill=(34,49,59),outline=(73,90,102));d.text((451,379),'02 / SPLIT-LANE LOOP',font=sub,fill=(239,221,170));d.text((451,407),'Left climb / right descent • radius 13 m • 65+ km/h',font=font,fill=(188,205,213));base=624; cx=718; f=6.8
path=[]
for i in range(65):
 x,y,z=loop_pose(lp,i*math.tau/64);path.append((cx+(z-lp['z'])*f,base-(y-lp['y_base'])*f))
d.line([(466,base),(967,base)],fill=(125,138,144),width=3);d.line(path,fill=(190,194,191),width=15);d.line(path,fill=(235,190,102),width=3);d.ellipse((cx-5,base-5,cx+5,base+5),fill=(119,217,166));d.text((451,635),'Side profile; see scenic_preview.png for separated lanes',font=small,fill=(188,205,213))
img.save(root/'docs/circuit_map.png')
