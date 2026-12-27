"""Optional developer preview using Pillow (not a game dependency).
Extracts pure geometry functions from polyrally.py without importing Pygame.
"""
import ast, math, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
root=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(root))
from vehicles import VEHICLES, build_wheel_polys, WHEEL_COLORS
ns={'math':math,'NEAR_Z':.55,'LIGHT_DIR':(.42,.80,.42)}
module=ast.parse((root/'polyrally.py').read_text())
funcs={'world_to_cam','cam_to_screen','clip_line','clip_poly','face_normal','shade_color','car_transform'}
exec(compile(ast.Module(body=[node for node in module.body if isinstance(node,ast.FunctionDef) and node.name in funcs],type_ignores=[]),'geometry','exec'),ns)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',12)
head=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',23)
def draw_car(draw,car,cx,cy,yaw,wire=0,scale=310):
    tr=ns['car_transform'](0,0,0,yaw,0,0); cam=(0,2.25,-6.6); pitch=-.20; faces=[]
    for i,(p,m) in enumerate(car['faces']+car['detail_faces']): faces.append((p,car['palette'][m],car['wire_high'][i],m in ('headlight','taillight','signal')))
    for x in (-car['track']/2,car['track']/2):
        for z in (-car['wheelbase']/2,car['wheelbase']/2):
            for p,m in build_wheel_polys(x,car['wheel_r'],z,car['wheel_r'],car['wheel_w'],0,0,12): faces.append((p,WHEEL_COLORS[m],(1,3) if m=='tire_tread' else tuple(range(len(p))),True))
    polys=[]
    for p,col,edges,bright in faces:
        w=[tr(v) for v in p]; n=ns['face_normal'](*w[:3]); d=sum(a*(b-c) for a,b,c in zip(n,cam,w[0]))
        if wire!=2 and d<=0: continue
        cp=[ns['world_to_cam'](*v,*cam,1.,0.,math.cos(pitch),math.sin(pitch)) for v in w]
        pp=ns['clip_poly'](cp,scale,cx,cy)
        if len(pp)>=3: polys.append((sum(v[2] for v in cp)/len(cp),pp,cp,ns['shade_color'](col,n,bright),edges))
    for _,pp,cp,col,edges in sorted(polys,key=lambda x:x[0],reverse=True):
        if wire==0: draw.polygon(pp,fill=col)
        elif wire==2: draw.line(pp+[pp[0]],fill=(181,203,213),width=1)
        else:
            draw.polygon(pp,fill=(14,22,29))
            for j in edges:
                line=ns['clip_line'](cp[j],cp[(j+1)%len(cp)],scale,cx,cy)
                if line: draw.line(line,fill=(181,203,213),width=1)
img=Image.new('RGB',(1020,1030),(22,31,41)); d=ImageDraw.Draw(img)
d.text((22,18),'POLY RALLY 4×4  |  v0.9.8 bodywork',font=head,fill=(239,221,170)); d.text((22,49),'Actual game meshes · offline projection · front and rear three-quarter views',font=font,fill=(182,196,208))
for i,(key,car) in enumerate(VEHICLES.items()):
    y=80+(i//2)*230; x=15+(i%2)*505
    d.rounded_rectangle((x,y,x+490,y+218),8,fill=(32,45,57),outline=(64,82,96))
    d.text((x+12,y+9),car['short'],font=font,fill=(235,239,241))
    draw_car(d,car,x+125,y+114,2.25,scale=305); draw_car(d,car,x+367,y+114,.70,scale=305)
    d.text((x+12,y+194),f"{len(car['faces'])+len(car['detail_faces'])} body + detail polygons; wheels excluded",font=small,fill=(174,193,205))
# final card shows Duster wire modes
x,y=520,770; d.rounded_rectangle((x,y,x+490,y+218),8,fill=(32,45,57),outline=(64,82,96)); d.text((x+12,y+9),'DUSTER  |  RETRO WIRE / DEBUG',font=font,fill=(235,239,241)); draw_car(d,VEHICLES['duster'],x+125,y+115,.70,1,305); draw_car(d,VEHICLES['duster'],x+367,y+115,.70,2,305)
img.save(root/'docs/vehicle_preview.png')
