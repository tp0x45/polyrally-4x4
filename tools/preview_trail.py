"""Optional matplotlib preview: actual technical trail geometry, not a screenshot."""
from pathlib import Path
import sys,math
root=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(root))
from world import get_all_stages
from rivals import Course
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
s=next(s for s in get_all_stages() if s.get('trail')); r=s['roads'][0]; pts=r['points']; c=Course(s,s['routes'][0]); colors={'gravel':'#d2bb82','mud':'#aa7551','water':'#63c9e1'}
fig,(a,b)=plt.subplots(1,2,figsize=(12,6.5),gridspec_kw={'width_ratios':[1,1.5]}); fig.patch.set_facecolor('#14232c'); fig.suptitle('POLY RALLY 4×4 / EXTREME TRAIL',fontsize=19,color='#f3e5c6',fontweight='bold',y=.97)
for ax in (a,b):
    ax.set_facecolor('#20333d'); ax.tick_params(colors='#c4d0d2',labelsize=9); ax.grid(alpha=.15,color='#c4d0d2'); ax.set_axisbelow(True)
    for sp in ax.spines.values(): sp.set_color('#455863')
segments=[[(p[0],p[2]),(q[0],q[2])] for p,q in zip(pts,pts[1:])]; cs=[colors[k] for k in r['seg_surfaces'][:-1]]
a.add_collection(LineCollection(segments,colors=cs,linewidths=4)); a.autoscale(); a.set_aspect('equal'); a.set_title('01 / Route plan',loc='left',color='#f3e5c6'); a.set_xlabel('X (m)',color='#bac9cd'); a.set_ylabel('Z (m)',color='#bac9cd'); a.set_xlim(-38,350); a.set_ylim(-32,760)
for i,label in [(0,'Start'),(42,'Ford'),(84,'Mud'),(108,'Climb'),(132,'Crossfall'),(155,'Mud descent'),(188,'Rock slalom'),(212,'Finish')]:
    x,y,z=pts[i]; a.scatter(x,z,s=19,color='#f7e2a9',zorder=4); a.annotate(label,(x,z),xytext=(6,0),textcoords='offset points',color='#f4e9d2',fontsize=8)
for prop in s['scenery']:
    if prop.get('trail_obstacle'): a.scatter(prop['x'],prop['z'],marker='s',s=14,color='#f1a78a',zorder=5)
for i in range(len(pts)-1): b.plot(c.dist[i:i+2],[pts[i][1],pts[i+1][1]],color=cs[i],lw=2.8)
b.axvspan(c.dist[24],c.dist[60],color=colors['water'],alpha=.12); b.axvspan(c.dist[120],c.dist[144],color='#98bfb2',alpha=.10); b.set_title('02 / Elevation and obstacles',loc='left',color='#f3e5c6'); b.set_xlabel('Horizontal distance (m)',color='#bac9cd'); b.set_ylabel('Elevation (m)',color='#bac9cd'); b.set_ylim(-3,45)
b.annotate('Ford: 0.65 m depth',(c.dist[42],-.65),xytext=(10,38),textcoords='offset points',color='#aee4ef',arrowprops=dict(arrowstyle='-',color='#aee4ef'),fontsize=9)
b.annotate('Peak climb 31.9%',(c.dist[108],pts[108][1]),xytext=(-110,48),textcoords='offset points',color='#f1d398',arrowprops=dict(arrowstyle='-',color='#f1d398'),fontsize=9)
b.annotate('Crossfall up to 11.5°',(c.dist[132],pts[132][1]),xytext=(10,-58),textcoords='offset points',color='#c5e4d6',arrowprops=dict(arrowstyle='-',color='#c5e4d6'),fontsize=9)
b.legend(handles=[Line2D([0],[0],color=col,lw=4,label=k.title()) for k,col in colors.items()],loc='upper left',facecolor='#20333d',labelcolor='#e4e9e8',fontsize=9)
fig.text(.06,.025,f'{c.finish:.0f} m to finish • 9 gates • sampled game coordinates, not geographic survey data or gameplay screenshots',color='#bac9cd',fontsize=9)
fig.subplots_adjust(left=.08,right=.96,top=.87,bottom=.14,wspace=.32)
out=root/'docs/images/diagrams/trail_geometry'; fig.savefig(str(out)+'.png',dpi=140,facecolor=fig.get_facecolor()); fig.savefig(str(out)+'.svg',facecolor=fig.get_facecolor()); plt.close(fig)
