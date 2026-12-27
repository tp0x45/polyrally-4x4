#!/usr/bin/env python3
"""Optional matplotlib: actual mountain revisions and clipped Lovcen corridor."""
import json, math, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from world import get_all_stages
from terrain import CELL, height_at, coarse_height_at, road_info
from render_perf import road_quad
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
old,new=[json.loads((root/f'docs/data/mountains_{v}.json').read_text()) for v in ('0117','0118')]
BG='#172730'; PANEL='#233943'; INK='#f2e7cf'; MUTED='#bdcbd0'
colors={'asphalt':'#b6c5cc','rain':'#76b8df','snow':'#e1edf2','gravel':'#e2bd7d'}
def style(a):
    a.set_facecolor(PANEL);a.tick_params(colors=MUTED,labelsize=8);a.grid(alpha=.16,color=MUTED);a.set_axisbelow(True)
    for sp in a.spines.values():sp.set_color('#455b65')
def profile(p):
    d=[0.]
    for a,b in zip(p,p[1:]):d.append(d[-1]+math.hypot(a[0]-b[0],a[2]-b[2]))
    return d,[a[1] for a in p]
def save(fig,name):
    fig.savefig(root/f'docs/images/diagrams/{name}.svg',facecolor=BG)
    fig.savefig(root/f'docs/images/previews/{name}.png',dpi=125,facecolor=BG);plt.close(fig)
fig,axs=plt.subplots(2,3,figsize=(15,9),gridspec_kw={'height_ratios':[2.3,1]});fig.patch.set_facecolor(BG)
fig.suptitle('POLY RALLY 4×4  /  MOUNTAIN RALLY REFINEMENT',color=INK,fontsize=20,fontweight='bold',y=.965)
for i,(k,title) in enumerate([('mountain','01 / Durmitor snow pass II'),('lovcen','02 / Lovćen hill climb II'),('moraca','03 / Morača canyon II')]):
    a,b=axs[:,i];style(a);style(b);r=new[k]['roads'][0];p=r['points'];o=old[k]['roads'][0]['points']; swap=k=='moraca'
    def plan(p):return (p[2],p[0]) if swap else (p[0],p[2])
    a.plot(*zip(*map(plan,o)),color='#84929b',ls='--',lw=1.5,zorder=2)
    a.add_collection(LineCollection([[plan(x),plan(y)] for x,y in zip(p,p[1:])],colors=[colors[c] for c in r['seg_surfaces'][:len(p)-1]],linewidths=3.3,capstyle='round',zorder=3))
    if k=='mountain':
        for rp in new[k]['ramps']:
            a.plot([rp['x']]*2,[rp['z_start'],rp['z_end']],lw=6,color='#f1d26e',zorder=5);a.annotate('Crest jump',(rp['x'],rp['z_end']),xytext=(7,-5),textcoords='offset points',color=INK,fontsize=8)
    if k=='moraca':
        for x,z,t in [(0,320,'T1'),(0,1380,'T2'),(130,2000,'Bridge')]:
            a.scatter([z],[x],s=36,c='#7bc6d6',marker='s',zorder=5);a.annotate(t,(z,x),xytext=(6,8),textcoords='offset points',color=INK,fontsize=8)
    a.scatter(*plan(p[0]),s=40,c='#8ddcc3',zorder=6);a.scatter(*plan(p[-1]),s=40,c='#e5a48a',marker='s',zorder=6)
    a.autoscale();a.margins(.15);a.set_aspect('auto' if swap else 'equal',adjustable='box');a.set_title(title,loc='left',color=INK,fontsize=12,fontweight='bold')
    a.set_xlabel('Z (m)' if swap else 'X (m)',color=MUTED);a.set_ylabel('X (m), expanded' if swap else 'Z (m)',color=MUTED)
    for pts,c,ls in [(o,'#84929b','--'),(p,'#e2bd7d','-')]:
        d,y=profile(pts);b.plot(d,y,color=c,ls=ls,lw=2)
    b.set_title(f'{profile(p)[0][-1]/1000:.2f} km  /  Δh {max(v[1] for v in p)-min(v[1] for v in p):.0f} m',loc='left',color=INK,fontsize=10)
    b.set_xlabel('Distance (m)',color=MUTED);b.set_ylabel('Elevation (m)',color=MUTED)
legend=[Line2D([0],[0],color='#84929b',ls='--',label='v0.11.7'),*[Line2D([0],[0],color=c,lw=3,label=k.title()) for k,c in colors.items()],Line2D([0],[0],color='#f1d26e',lw=4,label='Low jump')]
fig.legend(handles=legend,loc='lower center',bbox_to_anchor=(.5,.055),ncol=6,facecolor=PANEL,edgecolor='#455b65',labelcolor=INK,fontsize=9)
fig.text(.5,.025,'Actual fictional game coordinates • ramp deck not included in elevation profile • not a gameplay screenshot',ha='center',color=MUTED,fontsize=9)
fig.subplots_adjust(left=.07,right=.97,top=.88,bottom=.16,wspace=.36,hspace=.38);save(fig,'mountain_refinement_0118')
# Actual cell geometry around a Lovcen switchback.
s=next(s for s in get_all_stages() if s['id']=='lovcen');r=s['roads'][0];p=r['points'];cx,_,cz=p[110];loX,hiX=cx-45,cx+45;loZ,hiZ=cz-45,cz+45
fig,axs=plt.subplots(1,2,figsize=(12.5,6));fig.patch.set_facecolor(BG);fig.suptitle('LOVĆEN  /  CONFORMED ROAD CORRIDOR',color=INK,fontsize=19,fontweight='bold',y=.97)
for a in axs:style(a);a.set_aspect('equal',adjustable='box');a.set_xlim(loX,hiX);a.set_ylim(loZ,hiZ);a.set_xlabel('X (m)',color=MUTED);a.set_ylabel('Z (m)',color=MUTED)
for i in range(math.floor(loX/CELL),math.floor(hiX/CELL)+1):
 for j in range(math.floor(loZ/CELL),math.floor(hiZ/CELL)+1):
    aa=(i*CELL,j*CELL);bb=((i+1)*CELL,j*CELL);cc=(i*CELL,(j+1)*CELL);dd=((i+1)*CELL,(j+1)*CELL)
    tris=[(aa,bb,cc),(dd,cc,bb)]
    axs[0].add_collection(PolyCollection(tris,facecolors=['#587851','#64845a'],edgecolors='#385345',linewidths=.6))
    faces=s['_corridor_cells'].get((i,j))
    polys=tris if faces is None else [[(x,z) for x,y,z in f] for f,t in faces]
    axs[1].add_collection(PolyCollection(polys,facecolors='#64845a',edgecolors='#385345',linewidths=.6))
for i in range(len(r['_segments'])):
    d=road_quad(p[i],p[i+1],r['_edges'][i],r['_edges'][i+1]);xy=[(x,z) for x,y,z in d]
    axs[0].add_collection(PolyCollection([xy],facecolors='none',edgecolors='#e6c17b',linewidths=.9))
    axs[1].add_collection(PolyCollection([[(x,z) for x,y,z in f] for f in s['_corridor_shoulders'][0,i]],facecolors='#a99670',edgecolors='#d4ba8d',linewidths=.4))
    axs[1].add_collection(PolyCollection([xy],facecolors='#64737c',edgecolors='#cdd6d7',linewidths=.4))
axs[0].set_title('BEFORE: independent coarse triangles',loc='left',color=INK,fontsize=11,fontweight='bold');axs[1].set_title('NOW: cached cut + shoulder ribbons + deck',loc='left',color=INK,fontsize=11,fontweight='bold')
fig.legend(handles=[Patch(facecolor='#64845a',label='Terrain'),Patch(facecolor='#a99670',label='Shoulder'),Patch(facecolor='#64737c',label='Road deck'),Patch(facecolor='none',edgecolor='#e6c17b',label='Road footprint (before)')],loc='lower center',bbox_to_anchor=(.5,.065),ncol=4,facecolor=PANEL,edgecolor='#455b65',labelcolor=INK,fontsize=9)
fig.text(.5,.027,'Actual v0.11.8 mesh at a switchback • load-time clipping, not a per-pixel Z-buffer • schematic top-down view',ha='center',color=MUTED,fontsize=9)
fig.subplots_adjust(left=.07,right=.97,top=.86,bottom=.19,wspace=.25);save(fig,'mountain_corridor_0118')
