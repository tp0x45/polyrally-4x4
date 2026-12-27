"""Optional matplotlib: compare archived v0.10.5 and current road coordinates."""
import sys,json,math
from pathlib import Path
root=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(root))
from world import get_all_stages
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
old=json.loads((root/'docs/data/mountain_v0_10_5.json').read_text())
stages={s['id']:s for s in get_all_stages() if s['id'] in old}
fig,ax=plt.subplots(2,2,figsize=(12,8),gridspec_kw={'width_ratios':[1,1.65]})
fig.patch.set_facecolor('#14232c'); fig.suptitle('POLY RALLY 4×4  /  MOUNTAIN RALLY REDESIGN',color='#f3e5c6',fontsize=20,fontweight='bold',y=.975)
for row,(key,name) in enumerate([('mountain','DURMITOR'),('moraca','MORAČA CANYON')]):
    st=stages[key]; cur=st['roads'][0]['points']; before=old[key]
    for a in ax[row]:
        a.set_facecolor('#20333d'); a.tick_params(colors='#bac9cd',labelsize=8); a.grid(alpha=.15,color='#b7c9ce'); a.set_axisbelow(True)
        for sp in a.spines.values(): sp.set_color('#455863')
    a,b=ax[row]
    for pts,c,label,lw,style in [(before,'#98a5ab','v0.10.5',1.5,'--'),(cur,'#f1bb63','v0.10.6',2.5,'-')]:
        x,y,z=zip(*pts); d=[0.]
        for p,q in zip(pts,pts[1:]): d.append(d[-1]+math.hypot(q[0]-p[0],q[2]-p[2]))
        a.plot(z if key=='moraca' else x,x if key=='moraca' else z,color=c,label=label,lw=lw,ls=style); b.plot([v/1000 for v in d],y,color=c,label=label,lw=lw,ls=style)
    a.scatter([cur[0][2],cur[-1][2]] if key=='moraca' else [cur[0][0],cur[-1][0]],[cur[0][0],cur[-1][0]] if key=='moraca' else [cur[0][2],cur[-1][2]],color=['#73c6a0','#f1bb63'],s=24,zorder=5)
    if key=='moraca':
        a.scatter([320,1380,2000],[0,0,130],marker='s',s=20,color='#7bc6d6',zorder=5)
        for x,z,t in [(0,320,'T1'),(0,1380,'T2'),(130,2000,'Bridge')]: a.annotate(t,(z,x),xytext=(5,0),textcoords='offset points',color='#b0e4ed',fontsize=8)
    a.set_title(name+'  |  PLAN',color='#f3e5c6',fontsize=12,loc='left',fontweight='bold'); a.set_aspect('auto' if key=='moraca' else 'equal',adjustable='box'); a.set_xlabel('Z (m)' if key=='moraca' else 'X (m)',color='#bac9cd',fontsize=9); a.set_ylabel('X (m), expanded' if key=='moraca' else 'Z (m)',color='#bac9cd',fontsize=9)
    b.set_title(name+'  |  ELEVATION',color='#f3e5c6',fontsize=12,loc='left',fontweight='bold'); b.set_xlabel('Horizontal distance (km)',color='#bac9cd',fontsize=9); b.set_ylabel('Elevation (m)',color='#bac9cd',fontsize=9); b.legend(loc='upper left',facecolor='#20333d',labelcolor='#e4e9e8',edgecolor='#455863',fontsize=9)
fig.text(.05,.025,'Actual authored game coordinates • Morača plan has expanded lateral scale • not geographic survey data or gameplay screenshots',color='#bac9cd',fontsize=9)
fig.subplots_adjust(left=.08,right=.97,top=.90,bottom=.10,wspace=.25,hspace=.40)
out=root/'docs/images/diagrams/mountain_redesign'; fig.savefig(str(out)+'.svg',facecolor=fig.get_facecolor()); fig.savefig(str(out)+'.png',dpi=125,facecolor=fig.get_facecolor()); plt.close(fig)
