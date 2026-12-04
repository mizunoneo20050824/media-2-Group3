import bpy
from collections import Counter
from mathutils import Vector

for block in ('138','124','135','139','123'):
    obj=bpy.data.objects[f'Seats_Tier1_{block}']; mesh=obj.data
    adj=[[] for _ in mesh.vertices]
    for e in mesh.edges:
        a,b=e.vertices; adj[a].append(b); adj[b].append(a)
    seen=set(); comps=[]
    for start in range(len(mesh.vertices)):
        if start in seen: continue
        stack=[start]; seen.add(start); comp=[]
        while stack:
            v=stack.pop(); comp.append(v)
            for n in adj[v]:
                if n not in seen: seen.add(n); stack.append(n)
        comps.append(comp)
    sizes=Counter(len(c) for c in comps)
    major=[]
    for c in comps:
        if len(c)>20:
            pts=[obj.matrix_world @ mesh.vertices[i].co for i in c]
            center=sum(pts,Vector())/len(pts)
            major.append((len(c),tuple(round(x,2) for x in center)))
    print('BLOCK',block,'components',len(comps),'sizes',sizes.most_common(12),'major sample',major[:8])
