"""Low-cost authored scenery meshes in world coordinates; cached once per stage."""
import math

def box(x,y,z,w,h,d,col):
    a,b=x-w/2,x+w/2; c,e=z-d/2,z+d/2; t=y+h
    return [([(a,y,c),(a,t,c),(b,t,c),(b,y,c)],col), ([(b,y,e),(b,t,e),(a,t,e),(a,y,e)],col), ([(a,y,e),(a,t,e),(a,t,c),(a,y,c)],col), ([(b,y,c),(b,t,c),(b,t,e),(b,y,e)],col), ([(a,t,c),(a,t,e),(b,t,e),(b,t,c)],tuple(min(255,v+17) for v in col))]

def structure(x,z,faces,radius=35): return dict(type='structure',x=x,z=z,y=0,faces=faces,radius=radius)

def tunnel(x,z,y,width,length):
    # Open-ended shell: no front/rear face spanning the driveable opening.
    f=[]; half=width/2; height=6.6
    for k in range(4):
        zz=z-length/2+(k+.5)*length/4; d=length/4
        for sign in (-1,1): f+=box(x+sign*(half+.55),y-.1,zz,1.1,height,d,(103,107,110))
        f+=box(x,y+height-1,zz,width+2.2,1.0,d,(123,129,132))
    for zz in (z-length/2,z+length/2):
        for sign in (-1,1): f+=box(x+sign*(half+.7),y-.1,zz,1.45,height+0.4,1.5,(206,199,174))
        f+=box(x,y+height-1,zz,width+2.9,1.4,1.5,(206,199,174))
    return structure(x,z,f,length/2+10)

def grandstand(x,z,y,length=64):
    f=[]
    for i in range(4): f+=box(x+3*i,y,z,3.1,1.25+i*.95,length,(110+i*9,125+i*7,143+i*5))
    f+=box(x+4.5,y+5.0,z,14,.42,length+3,(207,82,62))
    for zz in (z-length/2,z,z+length/2): f+=box(x+10,y,zz,.35,5.2,.35,(190,196,202))
    return structure(x,z,f,length/2+15)

def bridge(x,z,y,length,width,pier_depth=8.):
    # X-oriented deck follows the main road; rails and piers are separate geometry.
    f=[]
    for xx in (x-length*.30,x+length*.30): f+=box(xx,y-pier_depth,z,2.5,pier_depth,width*.76,(131,137,139))
    f+=box(x,y-.75,z,length,.70,width,(111,115,117))[:4] # no top over the painted road
    for side in (-1,1):
        zz=z+side*(width/2+.25)
        f+=box(x,y+.85,zz,length,.20,.25,(216,220,220))
        for k in range(7): f+=box(x-length/2+k*length/6,y,zz,.20,.85,.25,(195,201,204))
    return dict(structure(x,z,f,length/2+10),bridge_spec=(x,z,y,length,width,pier_depth))

def roadside_rail(x,z,y,yaw,length=18):
    """One beam and two supports, oriented along the road tangent."""
    f=box(0,y+.75,0,.16,.26,length,(180,186,188))
    for zz in (-length*.38,length*.38): f+=box(0,y,zz,.19,.8,.19,(123,130,133))
    c,s=math.cos(yaw),math.sin(yaw)
    return dict(structure(x,z,[([(x+px*c+pz*s,py,z-px*s+pz*c) for px,py,pz in face],col) for face,col in f],length/2+2),roadside_rail=True)


def village_house(x,z,y,w=9,d=11,h=4.5,snow=False):
    f=box(x,y,z,w,h,d,(219,211,186) if not snow else (158,139,116))
    a,b=x-w/2-.35,x+w/2+.35; c,e=z-d/2-.35,z+d/2+.35; t=y+h; top=t+2
    roof=(221,230,237) if snow else (153,75,51)
    f += [([(a,t,c),(x,top,c),(x,top,e),(a,t,e)],roof), ([(x,top,c),(b,t,c),(b,t,e),(x,top,e)],tuple(int(v*.84) for v in roof)), ([(a,t,c),(b,t,c),(x,top,c)],(188,173,146)), ([(b,t,e),(a,t,e),(x,top,e)],(188,173,146))]
    for xx in (x-w*.27,x+w*.27):
        f.append(([(xx-.65,y+1.7,c-.01),(xx+.65,y+1.7,c-.01),(xx+.65,y+2.9,c-.01),(xx-.65,y+2.9,c-.01)],(58,83,96)))
    prop=structure(x,z,f,max(w,d)+3)
    prop["clearance_radius"]=math.hypot(w+.7,d+.7)/2
    return prop


def fit_bridge(prop,road):
    """Closed deck follows cached road edges, not an axis-aligned box.
    Top is rendered by the opaque road pass, leaving road markings intact.
    """
    x,z,y,length,width,depth=prop['bridge_spec']; pts=road['points']; edges=road['_edges']
    indices=[i for i in range(len(road['_segments'])) if abs((pts[i][0]+pts[(i+1)%len(pts)][0])/2-x)<=length/2 and abs((pts[i][2]+pts[(i+1)%len(pts)][2])/2-z)<width]
    road.setdefault('_bridge_segments',set()).update(indices)
    f=[]; shell=[]; piers=[]; tops=[]; solids=[]
    for xx in (x-length*.30,x+length*.30): piers+=box(xx,y-depth,z,2.5,max(.1,depth-.75),width*.76,(131,137,139))[:4]
    def edge(i,side,dy):
        px,py,pz=pts[i]; nx,nz=edges[i]; return (px+side*nx,py+dy,pz+side*nz)
    for i in indices:
        j=(i+1)%len(pts)
        top=[edge(i,-1,.04),edge(i,1,.04),edge(j,1,.04),edge(j,-1,.04)]
        bottom=[(a,b-.79,c) for a,b,c in top]
        tops.append((top,(64,68,74))); shell.append((bottom[::-1],(91,97,99)))
        for a,b in ((0,3),(1,2)):
            wall=[top[a],bottom[a],bottom[b],top[b]]
            shell.append((wall[::-1] if a==0 else wall,(115,120,123)))
            p,q=top[a],top[b]; h=.87
            f.append(([(p[0],p[1]+h,p[2]),(q[0],q[1]+h,q[2]),(q[0],q[1]+h+.20,q[2]),(p[0],p[1]+h+.20,p[2])],(215,220,221)))
            f+=box(p[0],p[1],p[2],.18,h,.18,(187,195,199))
            n=max(1,math.ceil(math.hypot(q[0]-p[0],q[2]-p[2])/1.3))
            for k in range(n):
                t=k/n; solids.append((p[0]+(q[0]-p[0])*t,p[2]+(q[2]-p[2])*t,.35,p[1]+(q[1]-p[1])*t-.10,1.25))
        for a,b,condition in ((0,1,i-1 not in indices),(3,2,j not in indices)):
            if condition:
                wall=[top[a],top[b],bottom[b],bottom[a]]
                shell.append((wall[::-1] if a==0 else wall,(115,120,123)))
    prop['faces']=f; prop['bridge_piers']=piers; prop['bridge_shell']=shell; prop['deck_tops']=tops; prop['bridge_solids']=solids
