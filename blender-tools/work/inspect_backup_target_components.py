import bpy
from collections import Counter
from mathutils import Vector

TARGETS=('117','118','121','122','140','141','142','143','144','145','116','146','101','115')
for block in TARGETS:
    obj=bpy.data.objects.get(f'Seats_Tier1_{block}')
    if obj is None:
        print('MISSING',block); continue
    mesh=obj.data
    adj=[set() for _ in mesh.vertices]
    for edge in mesh.edges:
        a,b=edge.vertices
        adj[a].add(b); adj[b].add(a)
    seen=set(); comps=[]
    for start in range(len(mesh.vertices)):
        if start in seen: continue
        stack=[start]; seen.add(start); ids=[]
        while stack:
            v=stack.pop(); ids.append(v)
            for n in adj[v]:
                if n not in seen: seen.add(n); stack.append(n)
        coords=[obj.matrix_world@mesh.vertices[i].co for i in ids]
        comps.append((len(ids),sum(coords,Vector())/len(coords),min(p.z for p in coords),max(p.z for p in coords)))
    sizes=Counter(c[0] for c in comps)
    nontrivial=[c for c in comps if c[0]>=8]
    radial=sorted((round((c[1].x*c[1].x+c[1].y*c[1].y)**0.5,3),round(c[1].z,3),c[0]) for c in nontrivial)
    print('BLOCK',block,'verts',len(mesh.vertices),'components',len(comps),'sizeCounts',sizes.most_common(8),'nontrivial',len(nontrivial),'radialSample',radial[:8],radial[-8:])
