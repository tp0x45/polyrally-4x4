"""Build the actual route/bank geometry documentation figure (optional matplotlib)."""
import sys,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from world import get_all_stages
from matplotlib import pyplot as plt
from matplotlib.collections import LineCollection
s,p=get_all_stages()[:2]
fig=plt.figure(figsize=(12,8),facecolor='#f5f7f9',layout='constrained'); gs=fig.add_gridspec(2,2,height_ratios=[3,1.2]); colors={'asphalt':'#4c5964','gravel':'#bd985d','mud':'#987047'}
for ax,stage in [(fig.add_subplot(gs[0,0]),s),(fig.add_subplot(gs[0,1]),p)]:
 r=stage['roads'][0];pts=r['points'];banks=r.get('banks',[0.]*len(pts)); segs=[[(a[0],a[2]),(b[0],b[2])] for a,b in zip(pts,pts[1:]+pts[:1])];cs=['#267da0' if abs(banks[i])>.01 or abs(banks[(i+1)%len(pts)])>.01 else colors[r['seg_surfaces'][i]] for i in range(len(pts))]; ax.add_collection(LineCollection(segs,colors=cs,linewidths=6,capstyle='round'));ax.autoscale(); ax.set_aspect('equal');ax.margins(.15);ax.set_facecolor('#e7eee3');ax.set_title(stage['title'].replace('PODGORICA ',''),fontweight='bold',fontsize=13);ax.set_xlabel('X (m)');ax.set_ylabel('Z (m)');ax.grid(alpha=.18)
 for j,rp in enumerate(stage['ramps'],1):
  from stunts import stunt_world
  x,z=stunt_world(rp,rp['x'],(rp['z_start']+rp['z_end'])/2);ax.scatter(x,z,marker='^',s=70,c='#ce762b',edgecolors='white',zorder=3);ax.annotate(f'J{j}',(x,z),xytext=(10,0),textcoords='offset points',fontsize=9)
 for j,l in enumerate(stage['loops'],1):
  x,z=l['x'],l['z'];ax.scatter(x,z,marker='o',s=85,facecolors='none',edgecolors='#db542f',linewidths=2,zorder=3);ax.annotate(f'L{j}',(x,z),xytext=(10,0),textcoords='offset points',fontsize=9)
 ax.scatter(0,0,marker='s',c='#fff',edgecolors='#273542',s=70,zorder=3);ax.annotate('START',(0,0),xytext=(10,-8),textcoords='offset points',fontsize=9)
 for x,z,rad in stage.get('mud_zones',[]):ax.add_patch(plt.Circle((x,z),rad,color='#987047',alpha=.4))
ax=fig.add_subplot(gs[1,0]);r=s['roads'][0];distance=[0.];
for seg in r['_segments']:distance.append(distance[-1]+math.sqrt(seg[6]))
ax.plot(distance,[math.degrees(b) for b in r['banks']+[r['banks'][0]]],color='#267da0',lw=2);ax.fill_between(distance,[math.degrees(b) for b in r['banks']+[r['banks'][0]]],0,color='#267da0',alpha=.18);ax.set_ylim(-29,4);ax.set_ylabel('Crossfall (°)');ax.set_xlabel('Distance along Speedway (m)');ax.grid(alpha=.2);ax.set_title('Actual signed banking profile')
ax=fig.add_subplot(gs[1,1]);half=6.5;ang=math.radians(25);ax.plot([-half,half],[half*math.tan(ang),-half*math.tan(ang)],lw=8,color='#4c5964',solid_capstyle='butt');ax.axhline(0,color='#999',ls='--');ax.annotate('Outer edge (left)',(-half,half*math.tan(ang)),xytext=(-6,4),arrowprops={'arrowstyle':'->'});ax.annotate('Inner edge (right)',(half,-half*math.tan(ang)),xytext=(-1,-4),arrowprops={'arrowstyle':'->'});ax.set_xlim(-8,8);ax.set_ylim(-5,5);ax.set_aspect('equal');ax.set_title('13 m road • 25° • ~6.06 m edge difference');ax.set_xlabel('Lateral offset (m)');ax.set_ylabel('Height (m)');ax.grid(alpha=.2)
fig.suptitle('Poly Rally 4x4 v0.12.5 — two circuits, no crossings',fontweight='bold',fontsize=17);fig.text(.5,.005,'Blue = banked • grey = asphalt • ochre = gravel/mud • J = jump • L = loop | Derived from authored stage data, not a game screenshot',ha='center',fontsize=9)
for ext,folder in [('svg','diagrams'),('png','previews')]:fig.savefig(ROOT/'docs'/'images'/folder/f'banking_park_0125.{ext}',dpi=150,bbox_inches='tight')
