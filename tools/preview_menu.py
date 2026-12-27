"""Offline preview of actual procedural art and route thumbnails (not SDL screenshot)."""
import sys
from pathlib import Path
from types import SimpleNamespace
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
class Surface:
    def __init__(self,size,*a): self.im=Image.new('RGB',tuple(map(int,size)))
    def convert(self): return self
    def fill(self,col): self.im.paste(col,(0,0,*self.im.size))
class Draw:
    @staticmethod
    def polygon(s,c,p): ImageDraw.Draw(s.im).polygon(p,fill=c)
    @staticmethod
    def line(s,c,a,b,width=1): ImageDraw.Draw(s.im).line([a,b],fill=c,width=width)
    @staticmethod
    def lines(s,c,closed,p,width=1): ImageDraw.Draw(s.im).line(list(p)+([p[0]] if closed else []),fill=c,width=width)
    @staticmethod
    def circle(s,c,p,r,width=0):
        x,y=p; ImageDraw.Draw(s.im).ellipse((x-r,y-r,x+r,y+r),fill=None if width else c,outline=c,width=max(1,width))
    @staticmethod
    def ellipse(s,c,rect,width=0):
        x,y,w,h=rect; ImageDraw.Draw(s.im).ellipse((x,y,x+w,y+h),fill=None if width else c,outline=c,width=max(1,width))
sys.modules['pygame']=SimpleNamespace(Surface=Surface,draw=Draw)
from menu_art import draw_menu_art, draw_route_thumbnail
from visual_design import THEMES
from world import get_all_stages

def main():
    out=Image.new('RGB',(1200,1000),(16,26,35)); d=ImageDraw.Draw(out)
    title=ImageFont.truetype('DejaVuSans-Bold.ttf',30); bold=ImageFont.truetype('DejaVuSans-Bold.ttf',19); text=ImageFont.truetype('DejaVuSans.ttf',14)
    d.text((24,17),'POLY RALLY 4×4  /  LANDSCAPE & ROUTE PREVIEWS',font=title,fill=(242,212,145))
    d.text((25,55),'Actual procedural artwork and road coordinates • offline Pillow drawing • not gameplay screenshots',font=text,fill=(182,207,218))
    stages=get_all_stages()
    for i,s in enumerate(stages):
        x=24+(i%3)*390; y=92+(i//3)*298
        d.rounded_rectangle((x,y,x+372,y+280),radius=8,fill=(27,40,49),outline=(83,111,124),width=1)
        art=draw_menu_art(356,192,s['id']); out.paste(art.im,(x+8,y+8))
        thumb=draw_route_thumbnail(s,96,65); out.paste(thumb.im,(x+8,y+207))
        label,desc,_=THEMES[s['id']]; d.text((x+115,y+212),label,font=bold,fill=(241,201,120))
        # split long descriptors, not compressed
        words=desc.split(' / ')
        d.text((x+115,y+239),' / '.join(words[:2]),font=text,fill=(196,214,222))
        if len(words)>2: d.text((x+115,y+256),' / '.join(words[2:]),font=text,fill=(196,214,222))
    path=ROOT/'docs/images/previews/menu_landscapes.png'; path.parent.mkdir(exist_ok=True); out.save(path)
if __name__=='__main__': main()
