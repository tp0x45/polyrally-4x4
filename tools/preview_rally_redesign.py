#!/usr/bin/env python3
"""Reproducible v0.11.6 / v0.11.7 route comparison (optional matplotlib)."""
import json, math, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from stunts import stunt_world
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Ellipse
old,new=[json.loads((root/f'docs/data/rally_{v}.json').read_text()) for v in ('0116','0117')]
colors={'asphalt':'#b6c5cc','gravel':'#e2c48a','mud':'#c38865'}
fig,axs=plt.subplots(2,2,figsize=(12,9),gridspec_kw={'height_ratios':[2.5,1]});fig.patch.set_facecolor('#172730')
fig.suptitle('POLY RALLY 4×4  /  MONTENEGRO RALLY REDESIGN',color='#f3e5c6',fontsize=20,fontweight='bold',y=.965)
for a in axs.flat:
    a.set_facecolor('#233943');a.tick_params(colors='#c4d0d2',labelsize=8);a.grid(alpha=.16,color='#c4d0d2');a.set_axisbelow(True)
    for sp in a.spines.values():sp.set_color('#455b65')
def segments(r):
    p=r['points'];n=len(p) if r['loop'] else len(p)-1
    return [[(p[i][0],p[i][2]),(p[(i+1)%len(p)][0],p[(i+1)%len(p)][2])] for i in range(n)]
def profile(r):
    p=r['points']+([r['points'][0]] if r['loop'] else []);d=[0.]
    for a,b in zip(p,p[1:]):d.append(d[-1]+math.hypot(a[0]-b[0],a[2]-b[2]))
    return d,[a[1] for a in p]
for i,(k,title) in enumerate([('polygon','01 / Rallycross Proving Ground'),('skadar','02 / Skadar Gravel Rally II')]):
    a,b=axs[:,i];s=new[k];o=old[k];r=s['roads'][0];p=r['points']
    if s.get('water_zone'):
        x,z,rx,rz=s['water_zone'];a.add_patch(Ellipse((x,z),rx*2,rz*2,facecolor='#438ca0',alpha=.5,edgecolor='#75bdca',zorder=1))
    if s.get('coast_shore'):
        shore=s['coast_shore'];zz=[v[0] for v in shore];xx=[v[1] for v in shore];a.fill_betweenx(zz,-125,xx,color='#438ca0',alpha=.44,zorder=1)
    oldp=o['roads'][0]['points']+([o['roads'][0]['points'][0]] if o['roads'][0]['loop'] else []);a.plot([p[0] for p in oldp],[p[2] for p in oldp],color='#84929b',ls='--',lw=1.5,alpha=.8,zorder=2)
    a.add_collection(LineCollection(segments(r),colors=[colors[c] for c in r['seg_surfaces'][:len(segments(r))]],linewidths=3.8,capstyle='round',zorder=3))
    for j,rp in enumerate(s['ramps']):
        x,z=stunt_world(rp,rp['x'],rp['z_start']);xx,zz=stunt_world(rp,rp['x'],rp['z_end']);a.plot([x,xx],[z,zz],color='#f1d26e',linewidth=6,zorder=5,solid_capstyle='round');a.annotate(f'J{j+1}',((x+xx)/2,(z+zz)/2),xytext=(7,-5),textcoords='offset points',color='#fae4a3',fontsize=9,weight='bold')
    a.scatter([s['routes'][0]['start'][0]],[s['routes'][0]['start'][2]],color='#8ddcc3',s=40,zorder=6,marker='o');a.scatter([s['routes'][0]['goal'][0]],[s['routes'][0]['goal'][2]],color='#e5a48a',s=40,zorder=6,marker='s')
    gates=s['routes'][0]['gates'];a.scatter([g[0] for g in gates],[g[1] for g in gates],s=8,color='#f5f2dc',zorder=4)
    a.autoscale();a.margins(.13);a.set_aspect('equal');a.set_title(title,loc='left',color='#f3e5c6',fontsize=12,fontweight='bold');a.set_xlabel('X (m)',color='#c4d0d2');a.set_ylabel('Z (m)',color='#c4d0d2')
    for data,col,ls in [(o,'#84929b','--'),(s,'#e2c48a','-')]:
        d,y=profile(data['roads'][0]);b.plot(d,y,color=col,ls=ls,lw=2)
    b.set_xlabel('Distance (m)',color='#c4d0d2');b.set_ylabel('Elevation (m)',color='#c4d0d2');b.set_title(f"{profile(o['roads'][0])[0][-1]/1000:.2f} → {profile(s['roads'][0])[0][-1]/1000:.2f} km",color='#f3e5c6',fontsize=11,loc='left')
legend=[Line2D([0],[0],color='#84929b',ls='--',label='v0.11.6'),Line2D([0],[0],color=colors['asphalt'],lw=3,label='Asphalt'),Line2D([0],[0],color=colors['gravel'],lw=3,label='Gravel'),Line2D([0],[0],color=colors['mud'],lw=3,label='Mud'),Line2D([0],[0],color='#f1d26e',lw=4,label='Jump'),Line2D([0],[0],color='#438ca0',lw=6,label='Water')]
fig.legend(handles=legend,loc='lower center',bbox_to_anchor=(.5,.063),ncol=6,facecolor='#233943',edgecolor='#455b65',labelcolor='#e2e8e7',fontsize=9)
fig.text(.5,.035,'Game coordinates only • white dots: gates • green circle: start • salmon square: finish • profiles exclude elevated ramp decks',ha='center',color='#d5e2e6',fontsize=9)
fig.subplots_adjust(left=.065,right=.975,top=.89,bottom=.16,wspace=.30,hspace=.38)
fig.savefig(root/'docs/images/diagrams/rally_redesign_0117.svg',facecolor=fig.get_facecolor());fig.savefig(root/'docs/images/previews/rally_redesign_0117.png',dpi=140,facecolor=fig.get_facecolor());plt.close(fig)
