import bpy,collections
from mathutils import Vector
m=bpy.data.objects['Stand_Tier1_Shell'].data
near=[]; normals=collections.Counter(); zc=collections.Counter()
for p in m.polygons:
 c=sum((m.vertices[i].co for i in p.vertices),Vector())/len(p.vertices)
 if 45<c.x<60 and -80<c.y<-58:
  near.append((p,c));normals[round(p.normal.z,1)]+=1;zc[round(c.z,2)]+=1
print('near',len(near),'normals',normals.most_common(10),'z',zc.most_common(20))
for p,c in near[:10]:print('face',tuple(round(v,3) for v in c),tuple(round(v,3) for v in p.normal),len(p.vertices))
