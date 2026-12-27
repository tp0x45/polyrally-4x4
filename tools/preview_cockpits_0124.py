"""Offline Pillow approximation of actual cockpit draw calls on a mock road.
Optional developer tool, not a screenshot or a runtime dependency.
"""
from pathlib import Path
import sys
from types import SimpleNamespace
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cockpit import Cockpit
from vehicles import VEHICLES

class Surface:
    def __init__(self,size,*args): self.im=Image.new('RGBA',tuple(map(int,size)))
    def get_width(self): return self.im.width
    def get_height(self): return self.im.height
    def convert_alpha(self): return self
    def blit(self,other,pos): self.im.alpha_composite(other.im,dest=tuple(map(int,pos)))
class Font:
    def __init__(self,name,size,**kw): self.font=ImageFont.truetype('DejaVuSansMono-Bold.ttf',size)
    def render(self,text,aa,color):
        box=self.font.getbbox(text); s=Surface((max(1,box[2]-box[0]),max(1,box[3]-box[1])))
        ImageDraw.Draw(s.im).text((-box[0],-box[1]),text,font=self.font,fill=tuple(color)+(255,)); return s
class Draw:
    @staticmethod
    def line(s,c,a,b,width=1): ImageDraw.Draw(s.im).line([tuple(map(int,a)),tuple(map(int,b))],fill=c,width=width)
    @staticmethod
    def polygon(s,c,pts,width=0): ImageDraw.Draw(s.im).polygon(pts,fill=c if not width else None,outline=c if width else None,width=max(1,width))
    @staticmethod
    def circle(s,c,p,r,width=0):
        x,y=p; ImageDraw.Draw(s.im).ellipse((x-r,y-r,x+r,y+r),fill=c if not width else None,outline=c if width else None,width=max(1,width))
    @staticmethod
    def rect(s,c,r,width=0,border_radius=0):
        x,y,w,h=r; ImageDraw.Draw(s.im).rounded_rectangle((x,y,x+w-1,y+h-1),radius=border_radius,fill=c if not width else None,outline=c if width else None,width=max(1,width))
pg=SimpleNamespace(Surface=Surface,SRCALPHA=1,font=SimpleNamespace(SysFont=Font),draw=Draw)

def scene(w,h):
    s=Surface((w,h)); d=ImageDraw.Draw(s.im)
    d.rectangle((0,0,w,h),fill=(158,184,197)); d.rectangle((0,int(h*.44),w,h),fill=(108,129,89))
    d.polygon([(0,int(h*.44)),(int(w*.17),int(h*.19)),(int(w*.34),int(h*.38)),(int(w*.5),int(h*.26)),(int(w*.7),int(h*.4)),(int(w*.88),int(h*.2)),(w,int(h*.44))],fill=(106,127,121))
    d.polygon([(int(w*.47),int(h*.44)),(int(w*.53),int(h*.44)),(int(w*.92),h),(int(w*.08),h)],fill=(87,93,96))
    d.line([(w//2,int(h*.44)),(w//2,h)],fill=(215,212,188),width=2)
    return s

def main():
    w,h=800,600; cp=Cockpit(pg)
    canvas=Image.new('RGB',(1200,4*475),(24,29,32)); d=ImageDraw.Draw(canvas); title=ImageFont.truetype('DejaVuSansMono-Bold.ttf',19)
    for i,(key,car) in enumerate(VEHICLES.items()):
        sc=scene(w,h); cp.draw(sc,w,h,key,car,89,3500,3,.12,key in ('duster','niva'),False,1.,'asphalt')
        tile=sc.im.convert('RGB').resize((590,443),Image.Resampling.LANCZOS); x=(i%2)*600+5; y=(i//2)*475+25
        d.text((x+6,y-23),car['short'],font=title,fill=(232,237,231)); canvas.paste(tile,(x,y))
    d.text((605,4*475-380),'OFFLINE COCKPIT PREVIEW',font=title,fill=(232,237,231))
    d.text((605,4*475-350),'Mock background / actual draw calls',font=ImageFont.truetype('DejaVuSansMono.ttf',15),fill=(168,183,185))
    folder=Path(__file__).resolve().parents[1]/'docs'
    canvas.save(folder/'images/previews/cockpit_0124.png',optimize=True)
    gears=Image.new('RGB',(4*205,2*128),(24,29,32)); gd=ImageDraw.Draw(gears)
    for i,g in enumerate((1,2,3,4,5,6,0,-1)):
        sc=scene(w,h); cp.draw(sc,w,h,'duster',VEHICLES['duster'],89,3500,g,0,True,False,1.,'asphalt')
        crop=sc.im.convert('RGB').crop((550,485,755,600)); x=(i%4)*205; y=(i//4)*128
        gears.paste(crop,(x,y+13)); gd.text((x+5,y),f'GEAR {g if g>0 else "N" if g==0 else "R"}',font=ImageFont.truetype('DejaVuSansMono.ttf',11),fill=(238,239,230))
    gears.save(folder/'images/previews/cockpit_shifter_0124.png',optimize=True)
if __name__=='__main__': main()
