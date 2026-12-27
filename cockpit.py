"""Original, vehicle-inspired 2-D cockpit art. Static layers cached per size/car.
No photographs, logos or external assets. All live needles use recorded telemetry.
"""
import math
from functools import lru_cache

# dashboard, trim, dial ink, needle, wheel spokes, console layout, speed dial max
THEMES={
 'duster': ((48,53,57),(135,140,141),(226,232,231),(244,102,70),3,'round',220),
 'panda': ((57,57,51),(115,115,99),(228,224,180),(255,134,56),2,'shelf',180),
 'niva': ((42,47,43),(100,107,89),(213,224,186),(237,127,65),2,'classic',180),
 'defender': ((50,57,52),(105,119,103),(213,226,195),(235,140,66),4,'utility',180),
 'yugo': ((58,54,47),(130,119,101),(236,222,177),(245,121,49),2,'shelf',180),
 'golf': ((38,43,44),(93,102,99),(194,224,174),(255,103,63),4,'classic',220),
 'samurai': ((49,51,53),(110,115,116),(222,230,214),(242,127,55),3,'utility',180),
}

def dial_angle(value, maximum):
    return math.radians(135+270*max(0.,min(1.,value/maximum)))

# Normalized, stylized H patterns, not exact factory reverse lockouts.
def gear_position(gear, count):
    if gear == 0: return (0., 0.)
    if gear == -1: return (-1.8,-1.) if count==6 else (1.,1.) if count==5 else (1.8,1.)
    if not 1 <= gear <= count: return (0.,0.)
    return (float((gear-1)//2-1), -1. if gear%2 else 1.)

def gear_motion(frames, cursor, gear, count, duration=9):
    """Reconstruct a shift from recorded 60 Hz telemetry (also reversible in replay).
    Interpolate via the neutral cross-gate; no render-clock state or physics changes.
    """
    target=gear_position(gear,count)
    if not frames or cursor<0: return target
    idx=min(int(cursor),len(frames)-1)
    if frames[idx][10]!=gear: return target
    for age in range(1,min(duration,idx)+1):
        old=frames[idx-age][10]
        if old!=gear:
            start=gear_position(old,count)
            t=max(0.,min(1.,(cursor-idx+age-1)/duration))
            # Release old gear, traverse neutral, then engage the new gear.
            if t<.30: return (start[0],start[1]*(1-t/.30))
            if t<.70: return (start[0]+(target[0]-start[0])*(t-.30)/.40,0.)
            return (target[0],target[1]*(t-.70)/.30)
    return target

def layout(w,h):
    s=min(w/800,h/600); return s, int(w*.36), h-int(146*s), int(42*s)

class Cockpit:
    def __init__(self,pg): self.pg=pg; self.key=None; self.static=None; self.fonts={}; self.labels={}
    def font(self,size):
        if size not in self.fonts: self.fonts[size]=self.pg.font.SysFont('monospace',size,bold=True)
        return self.fonts[size]
    def label(self,surf,text,x,y,size,color,center=True):
        k=(text,size,color)
        if k not in self.labels:
            if len(self.labels)>512: self.labels.clear()
            self.labels[k]=self.font(size).render(text,True,color)
        im=self.labels[k]; surf.blit(im,(int(x-im.get_width()/2 if center else x),int(y-im.get_height()/2)))
    def build(self,w,h,key,car):
        """Build original shaded 2.5D cabin art once per car/resolution.
        Transparent windshield; no baked telemetry or expensive second camera.
        """
        pg=self.pg; d=pg.draw; s,cx,cy,r=layout(w,h)
        dash,trim,ink,needle,spokes,style,vmax=THEMES[key]
        self.static=im=pg.Surface((w,h),pg.SRCALPHA)
        def P(x,y): return (round(x),round(y))
        def tone(col,f): return tuple(max(0,min(255,round(v*f))) for v in col)
        def poly(col,pts): d.polygon(im,col,[P(*p) for p in pts])
        def rect(col,x,y,ww,hh,rad=0):
            d.rect(im,col,(round(x),round(y),max(1,round(ww)),max(1,round(hh))),border_radius=max(0,round(rad*s)))
        def line(col,a,b,ww=1): d.line(im,col,P(*a),P(*b),max(1,round(ww*s)))
        def circ(col,x,y,rr): d.circle(im,col,P(x,y),max(1,round(rr)))
        def bevel(x,y,ww,hh,rad=3):
            rect(tone(trim,.52),x,y,ww,hh,rad); rect(tone(dash,.40),x+s,y+s,ww-2*s,hh-2*s,rad)
            line(tone(trim,.85),(x+3*s,y+s),(x+ww-3*s,y+s))
        top=h-187*s; dark=(15,18,19); shade=tone(dash,.64); bright=tone(trim,1.12)
        # Shape, bonnet ridge and proportions differ by vehicle. No fake mirror image.
        reach={'duster':29,'panda':17,'niva':38,'defender':47,'yugo':20,'golf':24,'samurai':40}[key]*s
        body=car['palette']['body']; hw={'duster':.23,'panda':.28,'niva':.25,'defender':.19,'yugo':.28,'golf':.25,'samurai':.22}[key]
        poly(tone(body,.70),[(w*.10,top+12*s),(w*hw,top-reach),(w*(1-hw),top-reach),(w*.90,top+12*s)])
        poly(body,[(w*.17,top+5*s),(w*(hw+.045),top-reach+3*s),(w*(1-hw-.045),top-reach+3*s),(w*.83,top+5*s)])
        line(tone(body,1.25),(w*(hw+.045),top-reach+3*s),(w*(1-hw-.045),top-reach+3*s),2)
        for x in (.31,.69): line(tone(body,.72),(w*x,top-reach+5*s),(w*(x+(.035 if x<.5 else -.035)),top+5*s))
        # Thin roof seal and tapered structural pillars; windshield remains clear.
        for side in (-1,1):
            x=0 if side==-1 else w; u=-side
            lean=({'defender':38,'samurai':50,'niva':66,'panda':72,'yugo':78,'golf':90,'duster':96}[key])*s
            poly(dark,[(x,0),(x+u*(lean+15*s),0),(x+u*19*s,top+10*s),(x,top+10*s)])
            poly(tone(dash,1.2),[(x+u*5*s,0),(x+u*lean,0),(x+u*11*s,top+8*s),(x,top+8*s)])
            line(tone(trim,.8),(x+u*(lean+10*s),0),(x+u*16*s,top+9*s))
        # Curved or angular upper dashboard cap, continuous perspective shading.
        rounded=style=='round'; peak=11 if rounded else 5
        outline=[(0,top+13*s),(w*.12,top+3*s),(cx-111*s,top-peak*s),(cx+111*s,top-peak*s),(w*.84,top+2*s),(w,top+12*s),(w,h),(0,h)]
        poly(dark,outline)
        poly(tone(dash,1.4),[(0,top+15*s),(w*.12,top+5*s),(cx-110*s,top-peak*s+2*s),(cx+110*s,top-peak*s+2*s),(w*.84,top+4*s),(w,top+14*s),(w,top+30*s),(0,top+30*s)])
        for j in range(68):
            y=top+(22+j*2.5)*s
            rect(tone(dash,1.07-.52*j/67),0,y,w,3*s)
        line(tone(trim,.66),(0,top+31*s),(w,top+31*s),2)
        line(dark,(0,top+111*s),(w,top+111*s),2)
        line(tone(dash,1.35),(0,top+113*s),(w,top+113*s))
        # Defroster vents and shallow material seams, all static.
        for side in (.14,.83):
            x=w*side
            for j in range(11): line(shade,(x+(j-5)*5*s,top+13*s),(x+(j-5)*5*s+2*s,top+18*s))
        # Distinct upholstery and molding accents above the lower footwell.
        if key=='panda':
            poly(tone(trim,.58),[(0,top+123*s),(w*.57,top+120*s),(w*.57,top+153*s),(0,top+160*s)])
            line(tone(trim,1.25),(0,top+123*s),(w*.57,top+120*s),2)
        elif key=='yugo':
            rect((94,71,49),0,top+118*s,w,6*s); line((150,124,86),(0,top+118*s),(w,top+118*s))
        elif key=='golf':
            rect((113,49,43),0,top+114*s,w,3*s); rect(tone(dash,.66),0,top+119*s,w,10*s)
        elif key=='defender':
            rect(tone(trim,.68),0,top+118*s,w,9*s); line(dark,(0,top+127*s),(w,top+127*s),2)
        elif key=='samurai':
            rect(tone(dash,1.35),0,top+119*s,w,6*s)
            for x in (.08,.50,.96): circ(dark,w*x,top+122*s,2*s)
        elif key=='niva':
            rect((69,76,57),0,top+116*s,w,6*s)
        else:
            poly(tone(dash,1.15),[(0,top+117*s),(w*.48,top+115*s),(w*.61,top+135*s),(w,top+123*s),(w,top+130*s),(w*.61,top+143*s),(w*.48,top+123*s),(0,top+125*s)])
        # Small side panels suggest cabin depth without occluding the road.
        for x,sgn in ((0,1),(w,-1)):
            poly(tone(dash,.70),[(x,top+30*s),(x+sgn*25*s,top+44*s),(x+sgn*40*s,h),(x,h)])
            line(tone(trim,.66),(x+sgn*25*s,top+44*s),(x+sgn*40*s,h),2)
        # Individual instrument housing silhouettes.
        if key=='niva':
            for off in (-53,53):
                circ(dark,cx+off*s,cy,49*s); circ(tone(trim,.80),cx+off*s,cy,47*s)
        elif key=='duster':
            poly(dark,[(cx-120*s,cy+44*s),(cx-116*s,cy-24*s),(cx-91*s,cy-51*s),(cx+91*s,cy-51*s),(cx+116*s,cy-24*s),(cx+120*s,cy+44*s)])
            poly(tone(dash,1.50),[(cx-113*s,cy+39*s),(cx-109*s,cy-23*s),(cx-87*s,cy-47*s),(cx+87*s,cy-47*s),(cx+109*s,cy-23*s),(cx+113*s,cy+39*s)])
        else:
            bevel(cx-115*s,cy-51*s,230*s,102*s,5 if key=='golf' else 2)
            if key=='yugo': rect(tone(trim,.55),cx-110*s,cy-49*s,220*s,5*s,1)
            if key=='defender': rect(tone(dash,1.15),cx-110*s,cy+38*s,220*s,5*s)
        for gx,maxv,unit in ((cx-53*s,vmax,'km/h'),(cx+53*s,6000,'RPM x1000')):
            # Beveled metallic rings; dark instrument glass with radial shading.
            for rr,col in ((r+5*s,dark),(r+3*s,bright),(r+1*s,tone(trim,.52)),(r,(12,16,17)),(r-3*s,(23,29,29)),(r-8*s,(18,23,24))): circ(col,gx,cy,rr)
            n=maxv//20 if maxv!=6000 else 12
            for j in range(n+1):
                a=dial_angle(j,n); major=(j%2==0 or j==n); col=(230,91,66) if maxv==6000 and j>=10 else ink
                outer=r-4*s; inner=r-(10 if major else 7)*s
                line(col,(gx+math.cos(a)*inner,cy+math.sin(a)*inner),(gx+math.cos(a)*outer,cy+math.sin(a)*outer),1.5 if major else 1)
                if major:
                    v=str(round(j*maxv/n/1000,1)).removesuffix('.0') if maxv==6000 else str(round(j*maxv/n))
                    self.label(im,v,gx+math.cos(a)*(r-19*s),cy+math.sin(a)*(r-19*s),max(9,round(9*s)),ink)
            self.label(im,unit,gx,cy+16*s,max(8,round(9*s)),ink)
        # Passenger panel: unique shelf, utilitarian exposed fasteners, or trim.
        px=w*.84; pw=w-px-12*s
        if key in ('panda','yugo'):
            bevel(px,top+30*s,pw,65*s,2)
            line(bright,(px+4*s,top+91*s),(w-16*s,top+91*s),2)
        elif key in ('defender','samurai'):
            bevel(px,top+28*s,pw,70*s,2)
            for x in (px+6*s,w-18*s):
                for yy in (top+35*s,top+89*s):
                    circ(trim,x,yy,2.4*s); line(dark,(x-1.5*s,yy),(x+1.5*s,yy))
        else:
            bevel(px,top+35*s,pw,59*s,5 if rounded else 2)
            line(tone(trim,1.12),(px+pw*.32,top+43*s),(px+pw*.68,top+43*s),2)
        self.label(im,car['short'],px+pw/2,top+67*s,max(8,round(9*s)),ink)
        # Center stack, vents, radio / HVAC. All decorative controls are static.
        vx=w*.65; vy=top+23*s
        bevel(vx-8*s,vy-6*s,124*s,90*s,8 if rounded else 2)
        for j in range(2):
            x=vx+j*62*s
            if rounded:
                circ(bright,x+24*s,vy+19*s,21*s); circ(dark,x+24*s,vy+19*s,18*s)
            else: bevel(x,vy,49*s,38*s,2)
            for k in range(5):
                yy=vy+(7+6*k)*s; line(tone(trim,.67),(x+9*s,yy),(x+39*s,yy),2)
                line(tone(trim,1.05),(x+9*s,yy-s),(x+39*s,yy-s))
            rect(tone(trim,.86),x+21*s,vy+15*s,6*s,11*s,1)
        bevel(vx,vy+42*s,111*s,15*s,2)
        rect((46,67,58),vx+6*s,vy+45*s,58*s,9*s,1)
        self.label(im,'RALLY 4x4',vx+35*s,vy+49.5*s,max(6,round(7*s)),(164,205,160))
        for j in range(3): circ(tone(trim,.8),vx+(78+12*j)*s,vy+49*s,3*s)
        for j in range(3):
            x=vx+(18+j*37)*s; circ(dark,x,vy+70*s,10*s); circ(trim,x,vy+70*s,8*s); circ(shade,x,vy+70*s,6*s)
            line(ink,(x,vy+64*s),(x,vy+67*s),1)
        # Lower console and sculpted tunnel, independent of live shifter.
        bx=w*.79; by=h-28*s
        poly(tone(dash,.75),[(bx-38*s,by-33*s),(bx+38*s,by-33*s),(bx+67*s,h),(bx-67*s,h)])
        line(tone(trim,.65),(bx-38*s,by-33*s),(bx-67*s,h),2)
        bevel(bx-38*s,by-23*s,76*s,45*s,5)
        if key in ('niva','defender','samurai','panda') and car['low_range']:
            ax=w*.91; ay=h-27*s; bevel(ax-23*s,ay-18*s,46*s,36*s,4)
            self.label(im,'LOW',ax,ay-22*s,max(8,round(9*s)),ink)
        self.static=im.convert_alpha()
    def draw(self,screen,w,h,key,car,kmh,rpm,gear,steer,awd,low,wiper,surface,shift_pose=None):
        pg=self.pg; d=pg.draw; s,cx,cy,r=layout(w,h)
        dash,trim,ink,needle,spokes,style,vmax=THEMES[key]
        cache=(w,h,key)
        if cache!=self.key: self.build(w,h,key,car); self.key=cache
        # Wipers on windshield behind static dashboard; park low on dry roads.
        top=h-187*s
        if surface in ('rain','snow'):
            a=-.9+1.25*(.5+.5*math.sin(wiper)); length=105*s
            for x in (w*.35,w*.65):
                b=(int(x),int(top-7*s)); end=(int(x+math.cos(a)*length),int(b[1]-math.sin(a)*length-35*s))
                d.line(screen,(39,43,46),b,end,max(2,int(3*s)))
        screen.blit(self.static,(0,0))
        for gx,val,maxv in ((cx-53*s,kmh,vmax),(cx+53*s,rpm,6000)):
            a=dial_angle(val,maxv); center=(int(gx),cy)
            end=(int(gx+math.cos(a)*(r-8*s)),int(cy+math.sin(a)*(r-8*s)))
            # Needle counterweight, thin highlight and metal hub.
            back=(int(gx-math.cos(a)*7*s),int(cy-math.sin(a)*7*s))
            d.line(screen,(70,32,22),back,end,max(2,int(3*s)))
            d.line(screen,needle,center,end,max(1,int(2*s)))
            d.circle(screen,(13,17,18),center,max(3,int(5*s)))
            d.circle(screen,trim,center,max(2,int(3*s)))
        # Compact digital strip keeps speed readable on low resolutions.
        x=int(w*.505); y=int(h-60*s); ww=int(112*s); hh=int(22*s)
        d.rect(screen,(16,21,21),(x,y,ww,hh),border_radius=3)
        g='R' if gear==-1 else 'N' if gear==0 else str(gear)
        self.label(screen,f'{round(kmh):3d} km/h  G{g}',x+ww/2,y+hh/2,max(10,int(11*s)),ink)
        for j,(name,on) in enumerate((('4WD',awd),('LOW',low))):
            x=w*.65+j*62*s; y=top+91*s
            d.rect(screen,(42,77,52) if on else (29,32,33),(int(x),int(y),int(49*s),int(17*s)),border_radius=2)
            self.label(screen,name,x+24*s,y+8*s,max(9,int(10*s)),(143,235,153) if on else (111,119,117))
        # Wheel cropped at the bottom, leaving gauge faces clear. Rotating spokes.
        wy=h-9*s; wr=84*s; rot=steer*7.5; center=(int(cx),int(wy))
        d.circle(screen,(10,12,13),center,int(wr),max(5,int(16*s)))
        d.circle(screen,(43,47,48),center,int(wr-3*s),max(2,int(7*s)))
        d.circle(screen,(83,87,87),center,int(wr-4*s),max(1,int(2*s)))
        d.circle(screen,(21,25,26),center,int(wr-12*s),max(1,int(2*s)))
        for j in range(spokes):
            a=rot+math.pi*(.12 if spokes==2 else .5)+j*math.tau/spokes
            end=(int(cx+math.cos(a)*(wr-7*s)),int(wy+math.sin(a)*(wr-7*s)))
            d.line(screen,(12,16,17),center,end,max(4,int(15*s)))
            d.line(screen,(57,62,63),center,end,max(4,int(10*s)))
            d.line(screen,trim,center,end,max(1,int(2*s)))
        d.circle(screen,(30,33,35),center,int(21*s)); d.circle(screen,trim,center,int(21*s),max(1,int(s)))
        self.label(screen,car["short"].split()[0],cx,wy,max(8,int(9*s)),ink)
        a=rot-math.pi/2
        d.line(screen,needle,(int(cx+math.cos(a)*(wr-12*s)),int(wy+math.sin(a)*(wr-12*s))),(int(cx+math.cos(a)*wr),int(wy+math.sin(a)*wr)),max(2,int(3*s)))

        # Perspective H-gate lever: moving boot, shaded shaft and knob. The
        # digital strip remains the authoritative instantaneous gear display.
        bx=w*.79; by=h-28*s
        gx,gy=gear_position(gear,car['gears']) if shift_pose is None else shift_pose
        kx=bx+gx*15*s; ky=by-22*s+gy*10*s
        def P(x,y): return (int(x),int(y))
        boot=[P(bx-30*s,by-12*s),P(bx+30*s,by-12*s),P(bx+32*s,by+15*s),P(bx-32*s,by+15*s)]
        tip=P(kx,by+gy*6*s)
        for i,col in enumerate(((46,49,50),(32,35,37),(25,28,29),(38,41,42))):
            d.polygon(screen,col,[boot[i],boot[(i+1)%4],tip])
            d.line(screen,(57,60,60),boot[i],tip,max(1,int(s)))
        d.line(screen,(13,15,16),tip,P(kx,ky),max(4,int(7*s)))
        d.line(screen,trim,P(kx-1*s,tip[1]),P(kx-1*s,ky),max(1,int(2*s)))
        d.circle(screen,(12,14,15),P(kx+2*s,ky+3*s),int(13*s))
        d.circle(screen,(49,52,54),P(kx,ky),int(12*s))
        d.circle(screen,trim,P(kx,ky),int(11*s),max(1,int(s)))
        self.label(screen,g,kx,ky,max(9,int(12*s)),ink)
        if key in ('niva','defender','samurai','panda') and car['low_range']:
            ax=w*.91; ay=h-27*s; ly=ay+(7 if low else -7)*s
            d.line(screen,trim,P(ax,ay+9*s),P(ax,ly-5*s),max(2,int(4*s)))
            d.circle(screen,(37,40,41),P(ax,ly-5*s),int(8*s))
            d.circle(screen,trim,P(ax,ly-5*s),int(8*s),max(1,int(s)))
