import bpy
from collections import Counter
from mathutils import Vector

for obj in bpy.context.scene.objects:
    if 'wheelchair' not in obj.name.lower() and 'platform' not in obj.name.lower():
        continue
    print('OBJECT',obj.name,obj.type,'loc',tuple(round(v,3) for v in obj.location),'dims',tuple(round(v,3) for v in obj.dimensions),'verts',len(obj.data.vertices) if obj.type=='MESH' else '-')
    if obj.type!='MESH':
        continue
    print(' MATERIALS',[(i, m.name if m else None) for i,m in enumerate(obj.data.materials)])
    print(' FACES BY MATERIAL',Counter(poly.material_index for poly in obj.data.polygons))
    print(' EDGES',len(obj.data.edges),'POLY SIZES',Counter(len(poly.vertices) for poly in obj.data.polygons))
    levels=Counter(round((obj.matrix_world@v.co).z,2) for v in obj.data.vertices)
    print(' Z LEVELS',levels.most_common(30))
    points=[obj.matrix_world@v.co for v in obj.data.vertices]
    print(' BOUNDS',tuple(round(min(p[i] for p in points),2) for i in range(3)),tuple(round(max(p[i] for p in points),2) for i in range(3)))
    adj=[[] for _ in obj.data.vertices]
    for edge in obj.data.edges:
        a,b=edge.vertices; adj[a].append(b); adj[b].append(a)
    seen=set(); comps=[]
    for start in range(len(adj)):
        if start in seen: continue
        stack=[start]; seen.add(start); ids=[]
        while stack:
            v=stack.pop(); ids.append(v)
            for n in adj[v]:
                if n not in seen: seen.add(n); stack.append(n)
        ps=[obj.matrix_world@obj.data.vertices[i].co for i in ids]
        c=sum(ps,Vector())/len(ps)
        if len(ids)>5:
            comps.append((len(ids),tuple(round(v,2) for v in c),round(min(p.z for p in ps),2),round(max(p.z for p in ps),2)))
    print(' COMPONENTS',len(comps),sorted(comps,key=lambda c:c[2])[:30])
