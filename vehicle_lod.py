"""Low polygon silhouettes from the same authored vehicle stations."""
from bodywork import PROFILES
from mesh_edges import edge_masks


def simplified_body(key):
    stations,back,roofback,rooffront,nose=PROFILES[key]
    low=.31 if key in ('duster','defender','samurai','niva') else .23
    # Four rings preserve nose, tail, belt and roof proportions.
    rings=[stations[0],stations[1],stations[-2],stations[-1]]
    faces=[]
    def quad(p,mat): faces.append((p,mat))
    for (a,w,h),(b,v,j) in zip(rings,rings[1:]):
        quad([(-w,h,a),(-v,j,b),(v,j,b),(w,h,a)],'body')
        quad([(w,low,a),(w,h,a),(v,j,b),(v,low,b)],'body')
        quad([(-w,low,a),(-v,low,b),(-v,j,b),(-w,h,a)],'body')
    for z,w,h in (rings[0],rings[-1]):
        pts=[(-w,low,z),(w,low,z),(w,h,z),(-w,h,z)]
        quad(pts if z>0 else pts[::-1],'body')
        for s in (-1,1):
            a,b=sorted((s*w*.55,s*w*.9)); zz=z+(.02 if z>0 else -.02)
            pts=[(a,h*.65,zz),(b,h*.65,zz),(b,h*.9,zz),(a,h*.9,zz)]
            quad(pts if z>0 else pts[::-1],'headlight' if z>0 else 'taillight')
    def p(st,s): z,w,h=st; return s*w,h,z
    quad([p(roofback,-1),p(rooffront,-1),p(rooffront,1),p(roofback,1)],'roof')
    for s in (-1,1):
        pts=[p(back,s),p(roofback,s),p(rooffront,s),p(nose,s)]
        quad(pts if s>0 else pts[::-1],'glass')
    quad([p(nose,-1),p(nose,1),p(rooffront,1),p(rooffront,-1)],'glass')
    quad([p(back,1),p(back,-1),p(roofback,-1),p(roofback,1)],'glass')
    return faces,edge_masks(faces)
