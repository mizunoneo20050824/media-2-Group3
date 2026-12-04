import bpy
from mathutils import Vector
obj=bpy.data.objects['Seats_Tier1_125']; m=obj.data
print('CHUNKS',len(m.vertices)//64,'REMAINDER',len(m.vertices)%64,'POLY_REMAINDER',len(m.polygons)%32)
for k in range(12):
 ids=range(k*64,(k+1)*64)
 vv=[m.vertices[i].co for i in ids]
 dims=tuple(round(max(v[a] for v in vv)-min(v[a] for v in vv),4) for a in range(3))
 center=tuple(round((max(v[a] for v in vv)+min(v[a] for v in vv))/2,4) for a in range(3))
 polys=[p for p in m.polygons if all(k*64<=i<(k+1)*64 for i in p.vertices)]
 partial=sum(1 for p in m.polygons if any(k*64<=i<(k+1)*64 for i in p.vertices) and not all(k*64<=i<(k+1)*64 for i in p.vertices))
 print('CHUNK',k,'dims',dims,'center',center,'faces',len(polys),'partial_faces',partial)
