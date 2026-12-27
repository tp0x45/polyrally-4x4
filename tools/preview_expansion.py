#!/usr/bin/env python3
"""Original offline plan from v0.11.6 world coordinates. Optional matplotlib only."""
import math,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from world import get_all_stages
from rivals import Course
from stunts import stunt_world
from trail import sector_pacing
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
stages=get_all_stages(); speedway,park=stages[:2]; trail=stages[-1]
fig,axes=plt.subplots(1,3,figsize=(15,7),gridspec_kw={'width_ratios':[1,1,1.6]}); fig.patch.set_facecolor('#172730')
fig.suptitle('POLY RALLY 4×4   /   STUNT & TRAIL EXPANSION',color='#f3e5c6',fontsize=20,fontweight='bold',y=.96)
for a in axes:
    a.set_facecolor('#233943');a.tick_params(colors='#c4d0d2',labelsize=8);a.grid(alpha=.16,color='#c4d0d2');a.set_axisbelow(True)
    for sp in a.spines.values():sp.set_color('#455b65')
colors={'asphalt':'#aebbc1','mud':'#bd865a','gravel':'#d6bd86','water':'#63c9df'}
def draw_roads(a,s):
    for r in s['roads']:
        pts=r['points'];n=len(pts) if r['loop'] else len(pts)-1
        segs=[[(pts[i][0],pts[i][2]),(pts[(i+1)%len(pts)][0],pts[(i+1)%len(pts)][2])] for i in range(n)]
        a.add_collection(LineCollection(segs,colors=[colors[k] for k in r['seg_surfaces'][:n]],linewidths=12 if r['width']>30 else 3.5,alpha=.85,capstyle='round'))
    for j,r in enumerate(s['ramps']):
        a0,b=stunt_world(r,r['x'],r['z_start']);c,d=stunt_world(r,r['x'],r['z_end']);a.plot([a0,c],[b,d],color='#f0c86d',lw=5,solid_capstyle='round',zorder=4)
        a.annotate(f'R{j+1}',((a0+c)/2,(b+d)/2),xytext=(8,0),textcoords='offset points',color='#f0dfb9',fontsize=8,weight='bold')
    for j,l in enumerate(s['loops']):
        a.scatter(l['x'],l['z'],s=90,facecolors='none',edgecolors='#94d8cc',linewidths=2,zorder=5);a.annotate(f'L{j+1}',(l['x'],l['z']),xytext=(8,0),textcoords='offset points',color='#bdece2',fontsize=8,weight='bold')
    a.autoscale();a.set_aspect('equal');a.margins(.16);a.set_xlabel('X (m)',color='#c4d0d2');a.set_ylabel('Z (m)',color='#c4d0d2')
a,b,c=axes
for ax,s,title in ((a,speedway,'01 / Speedway II'),(b,park,'02 / Stunt Park II')):
    draw_roads(ax,s);ax.set_title(title,loc='left',color='#f3e5c6',fontsize=13,fontweight='bold')
a.annotate('Chicane',(178,710),xytext=(25,15),textcoords='offset points',color='#f0e1bd',fontsize=8,arrowprops=dict(arrowstyle='-',color='#f0e1bd'))
a.annotate('Tunnel',(0,510),xytext=(10,0),textcoords='offset points',color='#d5e2e6',fontsize=8);a.annotate('Bridge',(200,-135),xytext=(0,-14),textcoords='offset points',ha='center',color='#d5e2e6',fontsize=8)
a.scatter([g[0] for g in speedway['routes'][0]['gates']],[g[1] for g in speedway['routes'][0]['gates']],s=9,color='#f2ecd4',zorder=3)
for x,z,label in [(150,260,'DRIFT\nPAD'),(278,260,'SKILLS'),(90,520,'JUMP'),(210,475,'LOOP')]:
    b.text(x,z,label,ha='center',va='center',fontsize=7,color='#f3e5c6',weight='bold',bbox=dict(facecolor='#233943',edgecolor='none',alpha=.8,pad=1.4))
for p in park['scenery']:
    if p['type'] in ('cone','rock'): b.scatter(p['x'],p['z'],s=7,color='#e6a479',marker='s')
for x,z,r in park['mud_zones']:b.add_patch(plt.Circle((x,z),r,color=colors['mud'],alpha=.45))
course=Course(trail,trail['routes'][0]); road=trail['roads'][0]; n=len(road['_segments']); x=course.dist[:n+1]
target=[sector_pacing(i,k)[1]*3.6 for i,k in enumerate(road['seg_surfaces'][:n])]
old=[11.88 if k=='water' else 24 for k in road['seg_surfaces'][:n]]
c.step(x,old+[old[-1]],where='post',color='#aab8c1',lw=1.6,linestyle='--',label='v0.11.5: gear ceiling')
c.step(x,target+[target[-1]],where='post',color='#f2c66e',lw=2.5,label='v0.11.6: sector target')
c.fill_between(x,target+[target[-1]],step='post',alpha=.1,color='#f2c66e');c.set_xlim(0,course.finish);c.set_ylim(0,50)
c.set_title('03 / Extreme Trail II',loc='left',color='#f3e5c6',fontsize=13,fontweight='bold');c.set_xlabel('Distance along route (m)',color='#c4d0d2');c.set_ylabel('Soft target / ceiling (km/h)',color='#c4d0d2')
for i,t in [(24,'Ford'),(72,'Mud'),(99,'Climb'),(130,'Bank'),(188,'Rocks')]:
    c.axvline(x[i],color='#8296a0',alpha=.45,ls=':');c.text(x[i]+5,46,t,color='#dce7e6',fontsize=8,rotation=90,va='top')
c.legend(loc='lower right',facecolor='#233943',edgecolor='#52636c',labelcolor='#e4e9e8',fontsize=8)
fig.text(.05,.08,'R = ramp  •  L = loop  •  white dots = checkpoints  •  tan/brown = gravel/mud',color='#d5e2e6',fontsize=10)
fig.text(.05,.045,'Actual authored game coordinates and programmed targets. Not gameplay screenshots or measured driving speeds.',color='#d5e2e6',fontsize=10)
fig.subplots_adjust(left=.055,right=.98,top=.88,bottom=.16,wspace=.34)
out=root/'docs/images/diagrams/expansion_layouts';fig.savefig(str(out)+'.svg',facecolor=fig.get_facecolor());fig.savefig(root/'docs/images/previews/expansion_layouts.png',dpi=140,facecolor=fig.get_facecolor());plt.close(fig)
