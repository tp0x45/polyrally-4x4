"""Shared stunt geometry and contact math. Metres, +Z travel, no SDL dependency."""
import math

def ramp_height(ramp,z):
    t=max(0.,min(1.,(z-ramp['z_start'])/(ramp['z_end']-ramp['z_start'])))
    # Quadratic lead-in, then constant slope; exact shared piecewise linear deck.
    n=12; k=min(n-1,int(t*n)); f=t*n-k
    def h(u): return u*u/(.4*1.6) if u<.4 else (u-.2)/.8
    a,b=h(k/n),h((k+1)/n)
    return ramp['y_base']+ramp['height']*(a+(b-a)*f)

def ramp_grade(ramp,z):
    length=ramp['z_end']-ramp['z_start']; n=12
    k=max(0,min(n-1,int((z-ramp['z_start'])/length*n)))
    a=ramp['z_start']+k*length/n; b=a+length/n
    return (ramp_height(ramp,b)-ramp_height(ramp,a))/(b-a)

def ramp_contains(r,x,z):
    return abs(x-r['x'])<=r['width']/2 and r['z_start']<=z<=r['z_end']

def ramp_faces(r):
    x,z0,z1,w,y=r['x'],r['z_start'],r['z_end'],r['width']/2,r['y_base']
    faces=[]; n=12
    # Rally crests retain the existing ramp physics but blend with gravel.
    deck_a,deck_b,side_col=( (146,127,98),(162,144,110),(118,103,78) ) if r.get('material')=='gravel' else ((209,170,85),(239,206,112),(132,104,65))
    for i in range(n):
        a=z0+(z1-z0)*i/n; b=z0+(z1-z0)*(i+1)/n
        ya,yb=ramp_height(r,a),ramp_height(r,b)
        l0,r0,l1,r1=(x-w,ya,a),(x+w,ya,a),(x-w,yb,b),(x+w,yb,b)
        faces.append(([l0,l1,r1,r0],deck_a if i%3 else deck_b))
        for side,pa,pb in ((-1,l0,l1),(1,r0,r1)):
            basea=(x+side*w,y-.18,a); baseb=(x+side*w,y-.18,b)
            poly=[basea,pa,pb,baseb]
            faces.append((poly[::-1] if side<0 else poly,side_col))
    top=ramp_height(r,z1)
    faces.append(([(x-w,y-.18,z1),(x+w,y-.18,z1),(x+w,top,z1),(x-w,top,z1)],(104,94,79)))
    faces.append(([(x-w,y-.18,z0),(x-w,y,z0),(x+w,y,z0),(x+w,y-.18,z0)],(104,94,79)))
    faces.append(([(x-w,y-.18,z0),(x+w,y-.18,z0),(x+w,y-.18,z1),(x-w,y-.18,z1)],(104,94,79)))
    return faces

# Split-lane loop: climb left, cross above the track to the right, descend
# right. A low return branch merges left only near the bottom for repeats.
# Mesh and guided vehicle share the exact same path.
BRANCH_ANGLE = 1.5*math.pi

def loop_lane(loop):
    return loop['width']*.25, loop['width']*.46

def _smooth_fraction(a,start,end):
    t=max(0.,min(1.,(a-start)/(end-start)))
    return t*t*(3.-2.*t)

def loop_pose(loop,a,offset=0.,exit_right=False):
    R=loop['radius']; lane,_=loop_lane(loop)
    shift=2*lane*_smooth_fraction(a,math.pi/2,BRANCH_ANGLE)
    if not exit_right:
        shift-=2*lane*_smooth_fraction(a,1.75*math.pi,math.tau)
    return (loop['x']-lane+offset+shift,loop['y_base']+R*(1-math.cos(a)),loop['z']+R*math.sin(a))

def loop_entry(loop,old,new,y,yaw,speed):
    if not old[1]<loop['z']<=new[1] or new[1]<=old[1] or math.cos(yaw)<.70 or abs(y-loop['y_base'])>1.1: return None
    t=(loop['z']-old[1])/(new[1]-old[1]); x=old[0]+(new[0]-old[0])*t
    lane,w=loop_lane(loop); offset=x-(loop['x']-lane)
    if abs(offset)>w/2: return None
    return max(-w/2+.85,min(w/2-.85,offset)), speed*3.6>=loop['min_kmh']

def loop_step(loop,a,velocity,entry_speed,throttle,brake,dt):
    R=loop['radius']; velocity+=(-7.0*math.sin(a)+2.0*throttle-5.5*brake)*dt
    velocity=max(max(8.,entry_speed*.40),min(entry_speed*1.25+3.,velocity))
    return min(math.tau,a+velocity*dt/R),velocity

def loop_faces(loop,n=32):
    lane,width=loop_lane(loop); w=width/2; faces=[]
    # Round sample count so the low return branch shares section boundaries.
    n=max(8,(n//8)*8)
    def ribbon(A,B,i):
        for u,v,col in ((-w,-w+.32,(232,82,54) if i%2==0 else (235,230,208)),(-w+.32,w-.32,(78,91,101)),(w-.32,w,(232,82,54) if i%2==0 else (235,230,208))):
            # Slight visual deck lift at ground crossings, not a collision lip.
            faces.append(([(A[0]+u,A[1]+.065,A[2]),(B[0]+u,B[1]+.065,B[2]),(B[0]+v,B[1]+.065,B[2]),(A[0]+v,A[1]+.065,A[2])],col))
        # Structural side lips make the curved deck readable from either side.
        for side in (-w,w):
            faces.append(([(A[0]+side,A[1]+.065,A[2]),(B[0]+side,B[1]+.065,B[2]),(B[0]+side,B[1]-.16,B[2]),(A[0]+side,A[1]-.16,A[2])],(104,112,119)))
    for i in range(n):
        a,b=i*math.tau/n,(i+1)*math.tau/n
        ribbon(loop_pose(loop,a),loop_pose(loop,b),i)
        if i>=7*n//8:
            ribbon(loop_pose(loop,a,exit_right=True),loop_pose(loop,b,exit_right=True),i)
    # Painted left entry and right exit lanes connect to the bottom tangent.
    x,z,y=loop['x'],loop['z'],loop['y_base']+.07
    for center,za,zb,col in ((x-lane,z-22,z,(96,119,117)),(x+lane,z,z+22,(94,113,129))):
        faces.append(([(center-w,y,za),(center-w,y,zb),(center+w,y,zb),(center+w,y,za)],col))
        for k in range(3):
            zz=za+4+k*6
            faces.append(([(center-1,y+.015,zz-2),(center,y+.015,zz+.5),(center+1,y+.015,zz-2),(center,y+.015,zz-1)],(247,211,89)))
    return faces


def loop_wrong_entry(loop,old,new,y,yaw,speed):
    """Swept entrance-plane barrier for the non-entry part of a loop.
    The correct entry and the intended guided exit remain unobstructed.
    """
    if not old[1]<loop['z']<=new[1] or abs(y-loop['y_base'])>1.8: return False
    t=(loop['z']-old[1])/(new[1]-old[1]); x=old[0]+(new[0]-old[0])*t
    return abs(x-loop['x'])<=loop['width']/2+.6 and loop_entry(loop,old,new,y,yaw,speed) is None

# Local coordinate convention: legacy x/z fields remain the pivot. Positive yaw
# rotates +Z toward +X, matching vehicle heading. Existing data defaults to zero.
def stunt_yaw(s):
    return s.get('yaw',0.)


def stunt_local(s,x,z):
    ox,oz=s['x'],s.get('z_start',s.get('z',0.)); a=stunt_yaw(s)
    if not a: return x,z
    c,t=math.cos(a),math.sin(a); dx,dz=x-ox,z-oz
    return ox+c*dx-t*dz,oz+t*dx+c*dz


def stunt_world(s,x,z):
    ox,oz=s['x'],s.get('z_start',s.get('z',0.)); a=stunt_yaw(s)
    if not a: return x,z
    c,t=math.cos(a),math.sin(a); dx,dz=x-ox,z-oz
    return ox+c*dx+t*dz,oz-t*dx+c*dz


def stunt_velocity(s, vx,vz):
    a=stunt_yaw(s); c,t=math.cos(a),math.sin(a)
    return c*vx-t*vz,t*vx+c*vz


def stunt_forward(s,speed):
    a=stunt_yaw(s); return speed*math.sin(a),speed*math.cos(a)


def ramp_sample(s,x,z):
    lx,lz=stunt_local(s,x,z)
    if abs(lx-s['x'])<=s['width']/2 and s['z_start']<=lz<=s['z_end']:
        return ramp_height(s,lz),ramp_grade(s,lz)
    return None


def ramp_launch(s,old,new,y):
    a,b=stunt_local(s,*old),stunt_local(s,*new)
    if a[1]<=s['z_end']<b[1] and abs(a[0]-s['x'])<=s['width']/2 and y>=s['y_base']+s['height']-.5:
        return ramp_grade(s,s['z_end'])
    return None


def _rotate_faces(s,faces):
    if not stunt_yaw(s): return faces
    return [([(xx,y,zz) for x,y,z in pts for xx,zz in [stunt_world(s,x,z)]],col) for pts,col in faces]

# Keep all local mesh calculations local, rotate only once at the boundary.
_ramp_faces_local=ramp_faces
_loop_faces_local=loop_faces
_loop_pose_local=loop_pose
_loop_entry_local=loop_entry

def ramp_contains(r,x,z): return ramp_sample(r,x,z) is not None

def ramp_faces(r): return _rotate_faces(r,_ramp_faces_local(r))

def loop_pose(loop,a,offset=0.,exit_right=False):
    x,y,z=_loop_pose_local(loop,a,offset,exit_right)
    x,z=stunt_world(loop,x,z); return x,y,z

def loop_faces(loop,n=32):
    # The legacy mesh builder calls loop_pose; use zero-yaw data for its local mesh.
    return _rotate_faces(loop,_loop_faces_local(dict(loop,yaw=0.),n))

def loop_entry(loop,old,new,y,yaw,speed):
    return _loop_entry_local(loop,stunt_local(loop,*old),stunt_local(loop,*new),y,yaw-stunt_yaw(loop),speed)

def loop_wrong_entry(loop,old,new,y,yaw,speed):
    a,b=stunt_local(loop,*old),stunt_local(loop,*new)
    if not a[1]<loop['z']<=b[1] or abs(y-loop['y_base'])>1.8: return False
    t=(loop['z']-a[1])/(b[1]-a[1]); x=a[0]+(b[0]-a[0])*t
    return abs(x-loop['x'])<=loop['width']/2+.6 and loop_entry(loop,old,new,y,yaw,speed) is None


def approaching_loop(loop,x,z,yaw):
    """Driver-facing warning in loop coordinates, including rotated approaches."""
    a,b=stunt_local(loop,x,z)
    return 0<loop['z']-b<85 and abs(a-loop['x'])<loop['width']+4 and math.cos(yaw-stunt_yaw(loop))>.4


def mesh_bound(faces):
    """Conservative world-space bound, evaluated once on load."""
    points=[p for face,_ in faces for p in face]
    center=tuple((min(p[i] for p in points)+max(p[i] for p in points))*.5 for i in range(3))
    return center,max(math.dist(center,p) for p in points)+.1
