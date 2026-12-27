"""Original cached procedural landscapes; no third-party imagery."""
import random, math
import pygame
from visual_design import THEMES, overview

PALETTES={
 'arena': ((34,57,80),(227,161,89),(98,110,116),(75,99,103),(97,114,79),(165,148,108)),
 'snow': ((37,65,99),(185,212,225),(130,158,177),(100,129,153),(196,214,218),(112,130,143)),
 'coast': ((31,79,112),(236,193,130),(100,141,154),(78,117,108),(123,145,91),(155,143,111)),
 'mountain': ((36,60,88),(224,182,127),(126,137,143),(85,105,107),(105,128,83),(157,146,118)),
 'canyon': ((37,58,79),(216,174,115),(133,132,125),(106,111,103),(100,119,85),(155,143,120)),
 'trail': ((33,59,71),(180,190,140),(94,118,101),(60,94,79),(79,109,65),(136,111,77)),
}
def draw_menu_art(w,h,stage_id):
    canvas=pygame.Surface((w,h)).convert(); rng=random.Random(96+sum(map(ord,stage_id)))
    theme=THEMES.get(stage_id,THEMES['lovcen'])[2]; sky,horizon,far,mid,land,road=PALETTES[theme]
    def P(x,y): return (int(w*x),int(h*y))
    def polygon(col,pts): pygame.draw.polygon(canvas,col,[P(*p) for p in pts])
    for y in range(h):
        t=min(1,y/(h*.72)); col=tuple(int(a+(b-a)*t) for a,b in zip(sky,horizon)); pygame.draw.line(canvas,col,(0,y),(w,y))
    pygame.draw.circle(canvas,(245,216,155) if theme!='snow' else (230,240,242),P(.82,.24),int(h*.055))
    for k,(col,base,amp) in enumerate([(far,.59,.34),(mid,.67,.23)]):
        pts=[(i/12,base-rng.uniform(.04,amp)) for i in range(13)]
        polygon(col,pts+[(1,1),(0,1)])
        for i in range(1,12):
            x,y=pts[i]; a,b=pts[i-1],pts[i+1]
            if y<min(a[1],b[1]):
                polygon(tuple(min(255,v+18) for v in col),[(x,y),(x,base+.05),a])
                if theme=='snow' and k==0: polygon((221,232,238),[(x,y),(x-.027,y+.075),(x,y+.052),(x+.035,y+.09)])
    if theme in ('coast','canyon','trail'):
        polygon((67,132,154) if theme=='coast' else (65,113,127),[(0,.67),(.70,.56),(1,.62),(1,1),(0,1)])
        for i in range(8):
            x=rng.uniform(.72,.96); y=rng.uniform(.62,.84); pygame.draw.line(canvas,(130,178,181),P(x,y),P(min(.99,x+.055),y),1)
    polygon(land,[(0,.73),(.31,.65),(.57,.66),(.78,.77),(1,.82),(1,1),(0,1)])
    polygon(road,[(.62,.62),(.64,.62),(.83,.76),(.72,.86),(.81,1),(.32,1),(.62,.85),(.73,.76)])
    pygame.draw.lines(canvas,(218,205,164),False,[P(.63,.62),P(.78,.76),P(.67,.85),P(.56,1)],max(1,int(h*.003)))
    if theme=='arena' and stage_id!='polygon':
        pygame.draw.ellipse(canvas,(220,166,78),(*P(.73,.35),int(w*.15),int(h*.34)),max(5,int(h*.018)))
        pygame.draw.ellipse(canvas,(90,97,105),(*P(.74,.36),int(w*.13),int(h*.32)),max(2,int(h*.009)))
        polygon((196,145,81),[(.49,.74),(.60,.61),(.67,.65),(.55,.77)])
    if stage_id=='polygon':
        for x,y in ((.63,.72),(.72,.76),(.62,.82),(.70,.87)):
            polygon((241,143,55),[(x,y-.04),(x-.012,y),(x+.012,y)])
    if stage_id == 'adriatic_gp':
        for x,y,size in ((.87,.70,.045),(.92,.73,.062),(.82,.67,.038)):
            polygon((222,204,171),[(x-size*.65,y),(x+size*.65,y),(x+size*.65,y-size),(x-size*.65,y-size)])
            polygon((169,80,55),[(x-size*.75,y-size),(x,y-size*1.45),(x+size*.75,y-size)])
    if stage_id=='skadar':
        for x in (.88,.91,.94):
            pygame.draw.lines(canvas,(78,100,62),False,[P(x-.012,.77),P(x,.72),P(x+.012,.77)],2)
    if theme=='trail':
        polygon((68,127,147),[(.61,.81),(.77,.81),(.75,.84),(.63,.84)])
        for x,y in ((.31,.87),(.87,.83),(.92,.91)):
            polygon((137,135,121),[(x-.025,y),(x-.01,y-.055),(x+.018,y-.044),(x+.034,y)])
    if theme=='canyon':
        polygon((122,119,111),[(.92,.33),(.85,.54),(.89,.72),(1,.83),(1,.37)])
        polygon((165,157,141),[(.92,.33),(.89,.72),(.96,.58),(1,.37)])
    for _ in range(30):
        x=rng.uniform(.03,.97); y=rng.uniform(.70,.98); r=rng.uniform(.025,.085)
        if .35<x<.86: continue
        pygame.draw.line(canvas,(87,75,59),P(x,y-r*.3),P(x,y),max(2,int(w*.003)))
        col=(67,94,88) if theme=='snow' else (43,76,57)
        polygon(col,[(x,y-r),(x-r*.34,y-r*.16),(x+r*.34,y-r*.16)])
        if theme=='snow': polygon((215,227,231),[(x,y-r),(x-r*.17,y-r*.55),(x+r*.19,y-r*.5)])
    return canvas

def draw_route_thumbnail(stage,w,h):
    canvas=pygame.Surface((w,h)).convert(); canvas.fill((20,29,37))
    paths,start,goal,_=overview(stage,w,h)
    for i,(points,closed) in reversed(list(enumerate(paths))):
        if len(points)>1:
            pygame.draw.lines(canvas,(79,96,105),closed,points,4)
            pygame.draw.lines(canvas,(230,194,113) if i==0 else (137,164,171),closed,points,2)
    pygame.draw.circle(canvas,(112,219,163),start,4)
    pygame.draw.circle(canvas,(244,242,224),goal,3,1)
    return canvas
