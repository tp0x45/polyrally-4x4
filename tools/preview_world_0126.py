"""Actual v0.12.6 route, surface and landmark preview; optional matplotlib."""
import sys, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
from world import get_all_stages
from rivals import Course
stages=get_all_stages();s=stages[4];r=s['roads'][0];p=r['points'];c=Course(s,s['routes'][0]); colors={'asphalt':'#45545e','gravel':'#c39d62'}
fig=plt.figure(figsize=(12,8),facecolor='#f2f5f6',layout='constrained');gs=fig.add_gridspec(2,2,width_ratios=[1.18,1],height_ratios=[2.4,1]);ax=fig.add_subplot(gs[:,0]);ax.set_facecolor('#e1e8d8')
shore=s['coast_shore'];ax.fill_betweenx([z for z,x in shore],-140,[x for z,x in shore],color='#81b4cc');ax.text(-100,350,'ADRIATIC SEA',rotation=90,ha='center',va='center',fontsize=12,color='#254b62',weight='bold')
x,z,rx,rz=s['bridge_channel'];ax.add_patch(Rectangle((x-rx,z-rz),2*rx,2*rz,color='#81b4cc',zorder=1))
segs=[[(a[0],a[2]),(b[0],b[2])] for a,b in zip(p,p[1:]+p[:1])];ax.add_collection(LineCollection(segs,colors=[colors[v] for v in r['seg_surfaces']],linewidths=5,capstyle='round',zorder=3))
for prop in s['scenery']:
 if not prop.get('landmark'):continue
 typ=prop['type'];col='#af6d45' if typ in ('villa','lighthouse') else '#718d5c' if typ in ('palm','pine') else '#87837b';ax.scatter(prop['x'],prop['z'],s=16 if typ not in ('villa','lighthouse') else 28,marker='s' if typ in ('villa','lighthouse') else '^' if typ in ('palm','pine') else 'o',c=col,zorder=4)
ax.plot([520,520],[310,390],color='#26343b',lw=9,alpha=.75,zorder=3);ax.plot([208,292],[760,760],color='#c2bba9',lw=6,zorder=3);ax.scatter(0,0,marker='s',c='white',edgecolor='#273745',s=70,zorder=5);ax.scatter([g[0] for g in s['routes'][0]['gates']],[g[1] for g in s['routes'][0]['gates']],s=8,c='#f5e9b6',zorder=4)
for label,xy,xytext in [('Start',(0,0),(55,-40)),('Promenade',(0,260),(80,240)),('Lighthouse',(-31,534),(35,570)),('Canal bridge',(250,760),(185,850)),('Tunnel',(520,350),(355,345)),('Village / gravel',(375,-180),(250,-115))]:
 ax.annotate(label,xy,xytext=xytext,arrowprops=dict(arrowstyle='-',color='#526875'),fontsize=10,weight='bold',color='#263a48')
ax.set_xlim(-140,610);ax.set_ylim(-270,900);ax.set_aspect('equal');ax.set_xlabel('X (m)');ax.set_ylabel('Z (m)');ax.set_title('01 / Adriatic Coastal GP — 2.68 km',loc='left',weight='bold');ax.grid(alpha=.15)
ax2=fig.add_subplot(gs[0,1]);ax2.set_facecolor('#f2f5f6');rows=[(t['title'].split(' II')[0].replace('ŽABLJAK & ','').replace('4x4 ','').replace('PROVING GROUND','').replace('GRAVEL RALLY','').replace('CANYON RALLY','CANYON').replace('HILL CLIMB','HILL CLIMB'),sum(q.get('landmark',False) for q in t['scenery'])) for t in stages if t['id'] not in ('stunt_circuit','stunts_arena','adriatic_gp')]; names,values=zip(*rows);bars=ax2.barh(range(len(names)),values,color='#69917a');ax2.set_yticks(range(len(names)),names,fontsize=9);ax2.invert_yaxis();ax2.set_xlim(0,max(values)+2);ax2.bar_label(bars,padding=4);ax2.set_xlabel('Added, clearance-checked landmark objects');ax2.set_title('02 / Other stages — focused scenery groups',loc='left',weight='bold');ax2.spines[['top','right','left']].set_visible(False);ax2.grid(axis='x',alpha=.2);ax2.set_axisbelow(True)
ax3=fig.add_subplot(gs[1,1]);ax3.plot(c.dist,[v[1] for v in p+[p[0]]],color='#4c7b93',lw=2);ax3.fill_between(c.dist,[v[1] for v in p+[p[0]]],0,color='#4c7b93',alpha=.13);ax3.set_ylim(0,15);ax3.set_ylabel('Elevation (m)');ax3.set_xlabel('Distance (m)');ax3.set_title('03 / Coastal circuit elevation',loc='left',weight='bold');ax3.grid(alpha=.2)
ax.legend(handles=[Line2D([0],[0],color=colors['asphalt'],lw=4,label='Asphalt'),Line2D([0],[0],color=colors['gravel'],lw=4,label='Gravel'),Line2D([0],[0],marker='s',linestyle='None',color='#af6d45',label='Building'),Line2D([0],[0],marker='^',linestyle='None',color='#718d5c',label='Tree')],loc='lower left',fontsize=8,ncol=2,framealpha=.9)
fig.suptitle('POLY RALLY 4×4  /  WORLD & TRACK EXPERIENCE  /  v0.12.6',fontsize=16,weight='bold',color='#263a48')
for ext,folder in [('svg','diagrams'),('png','previews')]:fig.savefig(ROOT/'docs/images'/folder/f'world_experience_0126.{ext}',dpi=150)
