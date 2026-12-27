"""Hand-authored vehicle profiles. +Z forward, metres; no external mesh assets."""
import math

# Each model has its own lower body stations (z, half-width, belt height),
# cabin feet and roof endpoints (z, half-width, height), and front/rear treatment.
# Profiles are deliberately stylized rather than homologation drawings.
PROFILES = {
 'duster': ([( -2.17,.76,.91),(-1.93,.89,1.03),(-1.34,.92,1.07),(-.55,.87,1.04),(.55,.87,1.04),(1.34,.92,1.04),(1.88,.87,1.01),(2.17,.76,.91)],(-1.98,.78,1.035),(-1.67,.69,1.59),(.12,.68,1.59),(1.01,.77,1.025)),
 'panda': ([(-1.70,.69,.85),(-1.57,.73,.91),(.80,.73,.91),(1.53,.70,.84),(1.70,.67,.81)],(-1.59,.68,.91),(-1.48,.63,1.46),(.30,.61,1.46),(.81,.67,.91)),
 'niva': ([(-1.87,.77,.88),(-1.69,.81,.98),(-.35,.81,.98),(.73,.82,1.01),(1.69,.78,.98),(1.87,.74,.91)],(-1.71,.75,.98),(-1.43,.68,1.60),(.12,.64,1.60),(.72,.75,1.01)),
 'defender': ([(-1.94,.86,1.10),(-1.80,.89,1.13),(.77,.89,1.13),(1.83,.86,1.09),(1.94,.82,1.07)],(-1.86,.79,1.13),(-1.82,.77,1.91),(.53,.74,1.91),(.79,.79,1.13)),
 'yugo': ([(-1.745,.66,.72),(-1.49,.75,.84),(-.90,.77,.85),(.70,.76,.82),(1.53,.70,.75),(1.745,.65,.70)],(-1.56,.69,.84),(-1.32,.62,1.34),(-.10,.60,1.34),(.68,.68,.82)),
 'golf': ([(-1.995,.71,.83),(-1.73,.82,.90),(-.85,.83,.91),(.80,.82,.88),(1.73,.79,.84),(1.995,.72,.76)],(-1.86,.75,.90),(-1.69,.70,1.43),(.29,.67,1.43),(.93,.75,.88)),
 'samurai': ([(-1.72,.71,.94),(-1.56,.77,1.01),(.53,.77,1.01),(1.60,.72,.98),(1.72,.69,.95)],(-1.59,.68,1.01),(-1.57,.65,1.65),(.29,.63,1.65),(.54,.68,1.01)),
}

def lerp(a,b,t): return a+(b-a)*t

def build_body(key,car,box,front,rear,lamp):
    stations,back,roofback,rooffront,nose=PROFILES[key]
    end=stations[-1][0]; wb=car['wheelbase']/2; r=car['wheel_r']; arch=r+.075
    low=.31 if key in ('duster','defender','samurai','niva') else .23
    def dims(z):
        for (a,w,h),(b,W,H) in zip(stations,stations[1:]):
            if z<=b+1e-7:
                t=max(0,min(1,(z-a)/(b-a))); return lerp(w,W,t),lerp(h,H,t)
        return stations[-1][1:]
    def cut(z):
        value=low
        for c in (-wb,wb):
            d=abs(z-c)
            if d<=arch+1e-6: value=max(value,r+math.sqrt(max(0,arch*arch-d*d)))
        return value
    faces=[]; details=[]
    # Separate continuous upper shell from finely sampled side arches: no roof spiderweb.
    def ring(z):
        w,h=dims(z); return [(-w*.90,h),(w*.90,h),(w,h-.10),(-w,h-.10)]
    for (a,_,_),(b,_,_) in zip(stations,stations[1:]):
        A,B=ring(a),ring(b)
        for i,j in ((0,1),(1,2),(3,0)):
            faces.append(([(A[i][0],A[i][1],a),(B[i][0],B[i][1],b),(B[j][0],B[j][1],b),(A[j][0],A[j][1],a)],'body'))
    # Wheel arches: 6 segments each, vertical edges at the arch feet.
    zs=sorted(set([v[0] for v in stations]+[max(-end,min(end,c+arch*math.cos(k*math.pi/6))) for c in (-wb,wb) for k in range(7)]+[max(-end,min(end,c+s*(arch+.0001))) for c in (-wb,wb) for s in (-1,1)]))
    for a,b in zip(zs,zs[1:]):
        if b-a<.00001: continue
        wa,ha=dims(a); wB,hB=dims(b)
        for s in (-1,1):
            aa=min(ha-.12,cut(a)); bb=min(hB-.12,cut(b));
            # Lower black cladding is part of the body, not floating rectangular trim.
            da=min(ha-.105,aa+(.145 if key=='duster' else .085)); db=min(hB-.105,bb+(.145 if key=='duster' else .085))
            for ya,yb,ta,tb,mat in ((aa,bb,da,db,'trim' if key in ('duster','panda','samurai','defender') else 'body'),(da,db,ha-.10,hB-.10,'body')):
                pts=[(s*wa,ya,a),(s*wa,ta,a),(s*wB,tb,b),(s*wB,yb,b)]
                faces.append((pts if s>0 else pts[::-1],mat))
    # Front/rear fascia. Broad bumpers below body with model-specific height.
    for z,fn in ((-end,rear),(end,front)):
        w,h=dims(z); faces.append(fn(-w*.98,w*.98,low,h-.10,z,'body'))
        pts=[(-w,h-.10,z),(w,h-.10,z),(w*.90,h,z),(-w*.90,h,z)]
        faces.append((pts if z>0 else pts[::-1],'body'))
        faces.append(fn(-w,w,low,low+(.27 if key=='duster' else .17),z+(.018 if z>0 else -.018),'trim'))
    # Cabin is a model-specific set of actual planes, with body-coloured pillars
    # formed by the surrounding body panels and inset windows, not boxes on top.
    def side_point(s,foot,top,t):
        return (s*lerp(foot[1],top[1],t),lerp(foot[2],top[2],t),lerp(foot[0],top[0],t))
    for s in (-1,1):
        A=side_point(s,back,roofback,0); B=side_point(s,back,roofback,1)
        C=side_point(s,nose,rooffront,1); D=side_point(s,nose,rooffront,0)
        def panel(u0,u1,v0,v1,mat):
            def p(u,v):
                a=[lerp(A[k],D[k],u) for k in range(3)]; b=[lerp(B[k],C[k],u) for k in range(3)]
                return tuple(lerp(a[k],b[k],v) for k in range(3))
            pts=[p(u0,v0),p(u0,v1),p(u1,v1),p(u1,v0)]
            faces.append((pts if s>0 else pts[::-1],mat))
        cuts={'duster':(.055,.30,.345,.62,.66,.95),'panda':(.06,.48,.53,.95),'niva':(.06,.42,.48,.95),'defender':(.06,.50,.55,.95),'yugo':(.07,.49,.55,.95),'golf':(.06,.46,.51,.95),'samurai':(.06,.51,.58,.95)}[key]
        panel(0,1,0,.12,'body'); panel(0,1,.90,1,'body')
        bounds=(0,*cuts,1)
        for i,(u,v) in enumerate(zip(bounds,bounds[1:])): panel(u,v,.12,.90,'glass' if i%2 else 'body')
        # Compact mirrors, no extraneous bars.
        z=nose[0]-.12; w=nose[1]; y=nose[2]+.09
        a,b=sorted((s*w,s*(w+.12))); details+=box(a,b,y,y+.08,z-.07,z+.07,'trim',skip=('bottom',))
    # Roof, front and back glass with wide solid perimeter pillars.
    faces.append(([(-roofback[1],roofback[2],roofback[0]),(-rooffront[1],rooffront[2],rooffront[0]),(rooffront[1],rooffront[2],rooffront[0]),(roofback[1],roofback[2],roofback[0])],'roof'))
    for foot,top,isfront in ((nose,rooffront,True),(back,roofback,False)):
        def p(u,v): return (u*lerp(foot[1],top[1],v),lerp(foot[2],top[2],v),lerp(foot[0],top[0],v))
        for u0,u1,v0,v1,mat in ((-1,1,0,.12,'body'),(-1,1,.9,1,'body'),(-1,-.86,.12,.9,'body'),(.86,1,.12,.9,'body'),(-.86,.86,.12,.9,'glass')):
            pts=[p(u0,v0),p(u1,v0),p(u1,v1),p(u0,v1)]; faces.append((pts if isfront else pts[::-1],mat))
    w,h=dims(end); wr,hr=dims(-end)
    faces.append(front(-w*(.53 if key=='duster' else .49),w*(.53 if key=='duster' else .49),h*.68,h*.87,end+.025,'grille'))
    for s in (-1,1):
        a,b=sorted((s*w*.52,s*w*.91)); aa,bb=sorted((s*wr*.60,s*wr*.92))
        if key in ('niva','golf','defender','samurai'):
            faces+=lamp(s*w*.70,h*.79,end+.035,.105 if key=='golf' else .115,sides=8)
        else: faces.append(front(a,b,h*.70,h*.91,end+.029,'headlight'))
        if key=='duster':
            aa,bb=sorted((s*wr*.62,s*wr*.91)); faces.append(rear(aa,bb,hr*.70,hr*.91,-end-.028,'taillight'))
            mid=(aa+bb)/2; yy=hr*.79
            details.extend([rear(aa+.02,bb-.02,yy-.022,yy+.022,-end-.034,'reverse'),rear(mid-.022,mid+.022,hr*.72,hr*.89,-end-.035,'reverse')])
            a,b=sorted((s*.55,s*.63)); faces+=box(a,b,1.59,1.66,-1.43,.04,'trim',skip=('bottom',))
        elif key in ('panda','samurai','defender'): faces.append(rear(aa,bb,hr*.48,hr*.85,-end-.028,'taillight'))
        else: faces.append(rear(aa,bb,hr*.62,hr*.83,-end-.028,'taillight'))
    if key=='duster':
        for z,fn in ((end+.026,front),(-end-.026,rear)): faces.append(fn(-.49,.49,.32,.45,z,'metal'))
        for y in (.70,.77): details.append(front(-.38,.38,y,y+.018,end+.035,'metal'))
    if key=='golf':
        for s in (-1,1): faces+=lamp(s*w*.40,h*.79,end+.044,.079,sides=8)
    if key=='niva': details.append(front(-.36,.36,.76,.79,end+.04,'metal'))
    if key in ('samurai','defender'):
        for rad,mat,off in ((.34,'spare',.13),(.21,'metal',.14),(.07,'trim',.15)):
            faces+=lamp(0,1.02,-end-off,rad,mat,12,False)[1:]
    details.append(rear(-.20,.20,low+.19,low+.29,-end-.03,'plate'))
    return faces,details
