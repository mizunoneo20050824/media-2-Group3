import bpy, math
from mathutils import Vector

def kmeans(values,k):
    s=sorted(values); c=[s[round((i+.5)*len(s)/k)] for i in range(k)]
    for _ in range(100):
        groups=[[] for _ in c]
        for v in s: groups[min(range(k),key=lambda i:abs(v-c[i]))].append(v)
        n=[sum(g)/len(g) if g else c[i] for i,g in enumerate(groups)]
        if max(abs(a-b) for a,b in zip(c,n))<1e-7: c=n; break
        c=n
    return sorted(c)

for block,k in [('138',14),('135',24),('137',24),('139',24)]:
    o=bpy.data.objects[f'Seats_Tier1_{block}']; pts=[o.matrix_world@v.co for v in o.data.vertices]
    mx=sum(p.x for p in pts)/len(pts); my=sum(p.y for p in pts)/len(pts)
    xx=sum((p.x-mx)**2 for p in pts)/len(pts); yy=sum((p.y-my)**2 for p in pts)/len(pts); xy=sum((p.x-mx)*(p.y-my) for p in pts)/len(pts)
    a=.5*math.atan2(2*xy,xx-yy); major=Vector((math.cos(a),math.sin(a),0)); minor=Vector((-major.y,major.x,0))
    vals=[(p.x-mx)*minor.x+(p.y-my)*minor.y for p in pts]; centers=kmeans(vals,k)
    out=[]
    for c in centers:
        rp=[p for p,v in zip(pts,vals) if abs(v-c)<1e-5]
        if not rp: continue
        out.append((round(c,2), round(sum(p.x for p in rp)/len(rp),2),round(sum(p.y for p in rp)/len(rp),2),round(min(p.z for p in rp),2),round(max(p.z for p in rp),2),len(rp)))
    print('BLOCK',block,'var',round(xx+yy,2),'axis',tuple(round(v,2) for v in major),'rows',out)
