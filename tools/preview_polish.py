#!/usr/bin/env python3
"""Optional matplotlib illustration from the paired static-start CPU measurements."""
import json, statistics
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Circle
from matplotlib.lines import Line2D
root=Path(__file__).resolve().parents[1]
rows=json.loads((root/'docs/data/performance_0119_stub.json').read_text())
BG='#172a33'; PANEL='#233b46'; INK='#f6ecd8'; MUTED='#b6c9d1'; GOLD='#d9b16e'; TEAL='#77c5b0'; OLD='#8096a2'
fig=plt.figure(figsize=(13,7.8),facecolor=BG); gs=fig.add_gridspec(2,2,height_ratios=[1.05,1],width_ratios=[1.03,1],left=.055,right=.96,top=.88,bottom=.16,hspace=.38,wspace=.31)
fig.suptitle('POLY RALLY 4×4  /  SINGLE-PLAYER PERFORMANCE POLISH',x=.055,ha='left',fontsize=19,fontweight='bold',color=INK,y=.966)
fig.text(.055,.917,'v0.11.9  •  Preserve the mountain corridor; remove redundant presentation work',color=MUTED,fontsize=11)
a=fig.add_subplot(gs[:,0]);a.set_facecolor(PANEL);a.set_xlim(0,10);a.set_ylim(0,11.5);a.axis('off')
def txt(x,y,t,size=10,color=INK,weight='normal',ha='left'):
    a.text(x,y,t,color=color,fontsize=size,fontweight=weight,ha=ha,va='center')
def panel(x,y,w,h,fill=PANEL,edge='#48636e'):
    a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.08,rounding_size=.15',facecolor=fill,edgecolor=edge,linewidth=1.1))
# cached local geometry and point projections, schematic
panel(.2,7.6,9.6,3.5);txt(.5,10.65,'01  /  STATIC GEOMETRY',12,weight='bold')
for k in range(5):
    a.plot([.65+k*.58,.65+k*.58],[8.05,9.85],color='#96b79e',lw=.9);a.plot([.65,2.97],[8.05+k*.45,8.05+k*.45],color='#96b79e',lw=.9)
for i in range(4):
    for j in range(4):a.plot([.65+i*.58,1.23+i*.58],[8.05+j*.45,8.5+j*.45],color='#6b9284',lw=.6)
for x,y in [(1.81,8.95),(2.39,9.4),(1.23,9.4)]:a.add_patch(Circle((x,y),.07,color=GOLD))
a.add_patch(Polygon([(3.75,8.1),(5.4,8.1),(4.58,9.9)],closed=True,facecolor='#639580',edgecolor=TEAL));a.plot([4.58,4.58],[8.1,7.9],color=GOLD,lw=2)
txt(6.05,9.6,'Load once',11,TEAL,'bold');txt(6.05,9.04,'Tree vertices + planes',9);txt(6.05,8.51,'Structural mesh bounds',9);txt(6.05,8.03,'Clipped ground stays intact',9)
# frustum and queue
panel(.2,4.0,9.6,3.15);txt(.5,6.72,'02  /  ONE CAMERA, ONE FRAME',12,weight='bold')
a.add_patch(Polygon([(2.2,4.32),(.65,6.1),(3.75,6.1)],closed=True,facecolor='#496e79',edgecolor='#8bb8c1',alpha=.9));a.add_patch(Circle((2.2,4.34),.10,color=GOLD))
for x,y in [(1.8,5.5),(2.75,5.76),(.5,5.4),(3.95,5.15)]:
    a.add_patch(Circle((x,y),.19,edgecolor=TEAL if .8<x<3.8 else '#d69778',facecolor='none',lw=1.5))
txt(4.35,5.97,'Frustum / near-plane test',10,weight='bold');txt(4.35,5.39,'Reuse vertex projections',10);txt(4.35,4.8,'Retain crossing polygons',10)
panel(.2,.50,9.6,3.05);txt(.5,3.12,'03  /  SHARED STATIC PAINTER',12,weight='bold')
for i,(name,color) in enumerate([('Terrain','#668c72'),('Road','#7b8e9c'),('Props','#a99165')]):
    panel(.55+i*3.12,2.12,2.85,.57,color,color);txt(1.98+i*3.12,2.40,name,10,INK,'bold','center');a.annotate('',xy=(5,1.4),xytext=(1.98+i*3.12,2.09),arrowprops=dict(arrowstyle='->',color=MUTED,lw=1))
panel(2.4,.85,5.2,.56,'#476e7a');txt(5,1.13,'Stable depth order → draw',10,INK,'bold','center');txt(5,.22,'Approximate painter; not a Z-buffer',8,MUTED,ha='center')
for idx,metric in enumerate(('median','p95')):
    ax=fig.add_subplot(gs[idx,1]);ax.set_facecolor(PANEL)
    names=['Speedway','Durmitor','Lovcen','Moraca']; y=list(range(4)); values={v:[statistics.median(r[metric] for r in rows if r['name']==name and r['version']==v and r['detail']=='HIGH') for name in names] for v in ('0118','0119')}
    for v,dy,col in [('0118',-.16,OLD),('0119',.16,TEAL)]:
        bars=ax.barh([i+dy for i in y],values[v],height=.29,color=col)
        ax.bar_label(bars,fmt='%.2f',padding=3,color=INK,fontsize=8)
    ax.set_yticks(y,names);ax.invert_yaxis();ax.set_xlim(0,max(max(v) for v in values.values())*1.23);ax.tick_params(colors=MUTED,labelsize=9);ax.set_axisbelow(True);ax.grid(axis='x',alpha=.16,color=MUTED)
    for sp in ax.spines.values():sp.set_color('#47616c')
    ax.set_title(('Median CPU time' if metric=='median' else 'P95 CPU time')+' / HIGH detail',loc='left',fontsize=12,color=INK,fontweight='bold',pad=8);ax.set_xlabel('ms per frame (lower is better)',color=MUTED,fontsize=9)
fig.legend(handles=[Line2D([0],[0],color=OLD,lw=7,label='v0.11.8'),Line2D([0],[0],color=TEAL,lw=7,label='v0.11.9')],loc='lower center',bbox_to_anchor=(.76,.051),ncol=2,facecolor=PANEL,edgecolor='#48636e',labelcolor=INK,fontsize=9)
fig.text(.055,.036,'Static initial scenes • 800 × 600 • 3 AI • simulated Pygame API • no SDL, actual FPS or live AI',fontsize=8,color=MUTED)
fig.savefig(root/'docs/images/diagrams/performance_polish_0119.svg',facecolor=BG);fig.savefig(root/'docs/images/previews/performance_polish_0119.png',dpi=130,facecolor=BG);plt.close(fig)
