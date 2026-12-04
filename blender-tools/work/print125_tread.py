import bpy
from mathutils import Vector
m=bpy.data.objects['Stand_Tier1_Shell'].data
row=14;base=1.45+.345*(row-1)
for p in m.polygons:
 c=sum((m.vertices[i].co for i in p.vertices),Vector())/len(p.vertices)
 if abs(p.normal.z)>.9 and abs(c.z-base)<.015:
  print(tuple(round(v,4) for v in c),tuple(round(v,2) for v in p.normal))
