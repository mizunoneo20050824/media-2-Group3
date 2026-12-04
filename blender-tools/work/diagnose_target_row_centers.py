import bpy, math
from mathutils import Vector

def kmeans_1d(vals, k):
    ordered=sorted(vals)
    centers=[ordered[min(len(ordered)-1, round((i+0.5)*len(ordered)/k))] for i in range(k)]
    for _ in range(50):
        sums=[0.0]*k; counts=[0]*k
        bounds=[(centers[i]+centers[i+1])*0.5 for i in range(k-1)]
        group=0
        for v in ordered:
            while group<k-1 and v>bounds[group]: group+=1
            sums[group]+=v; counts[group]+=1
        new=[sums[i]/counts[i] if counts[i] else centers[i] for i in range(k)]
        if max(abs(a-b) for a,b in zip(centers,new))<1e-7: centers=new; break
        centers=new
    return centers

for block, nrows in [('117',24),('118',24),('116',24),('146',24),('101',6),('115',6)]:
    obj=bpy.data.objects[f'Seats_Tier1_{block}']
    pts=[obj.matrix_world@v.co for v in obj.data.vertices]
    mx=sum(p.x for p in pts)/len(pts); my=sum(p.y for p in pts)/len(pts)
    xx=sum((p.x-mx)**2 for p in pts)/len(pts); yy=sum((p.y-my)**2 for p in pts)/len(pts)
    xy=sum((p.x-mx)*(p.y-my) for p in pts)/len(pts)
    ang=0.5*math.atan2(2*xy,xx-yy)
    major=Vector((math.cos(ang),math.sin(ang),0)); minor=Vector((-major.y,major.x,0))
    proj=[(p.x-mx)*minor.x+(p.y-my)*minor.y for p in pts]
    centers=kmeans_1d(proj,nrows); groups=[[] for _ in range(nrows)]
    for p,q in zip(pts,proj): groups[min(range(nrows),key=lambda i:abs(q-centers[i]))].append(p)
    mean=Vector((mx,my,0)); outward=mean.normalized()
    rowinfo=[]
    for g in groups:
        c=sum(g,Vector())/len(g)
        rowinfo.append((c.dot(outward),len(g),tuple(round(v,3) for v in c)))
    rowinfo.sort()
    print('BLOCK',block,'rows',[(n, c[2]) for _,n,c in rowinfo])

    radii=[math.hypot(p.x,p.y) for p in pts]
    rc=kmeans_1d(radii,nrows); rg=[[] for _ in range(nrows)]
    for p,r in zip(pts,radii): rg[min(range(nrows),key=lambda i:abs(r-rc[i]))].append(p)
    radial_info=[]
    for g in rg:
        c=sum(g,Vector())/len(g)
        radial_info.append((math.hypot(c.x,c.y),len(g),round(c.z,3),min(p.z for p in g),max(p.z for p in g)))
    radial_info.sort()
    print('RADIAL',block,[(round(r,2),n,z,round(z0,2),round(z1,2)) for r,n,z,z0,z1 in radial_info])
