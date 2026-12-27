"""Cache visible-feature edge masks; suppress coplanar construction seams."""
import math

def normal(pts):
    a,b,c=pts[:3]; u=[b[i]-a[i] for i in range(3)]; v=[c[i]-a[i] for i in range(3)]
    n=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]); d=math.sqrt(sum(t*t for t in n))
    return tuple(t/d for t in n) if d>1e-9 else (0.,0.,0.)

def edge_masks(faces):
    # Exact shared edges; partial overlaps at T-junctions are retained.
    edges={}; normals=[normal(p) for p,m in faces]; masks=[set(range(len(p))) for p,m in faces]
    for i,(pts,mat) in enumerate(faces):
        for j,a in enumerate(pts):
            b=pts[(j+1)%len(pts)]; key=tuple(sorted((tuple(round(x,5) for x in a),tuple(round(x,5) for x in b))))
            edges.setdefault(key,[]).append((i,j,mat))
    for group in edges.values():
        if len(group)==2:
            (a,j,m),(b,k,n)=group
            if m==n and sum(x*y for x,y in zip(normals[a],normals[b]))>.88:
                masks[a].discard(j); masks[b].discard(k)
    return tuple(tuple(sorted(s)) for s in masks)
