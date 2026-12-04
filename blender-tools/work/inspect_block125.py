import bpy
from mathutils import Vector
names=['Seats_Tier1_125','Seats_Tier1_124','Seats_Tier1_126','chair']
for name in names:
 o=bpy.data.objects.get(name)
 if not o:
  print('MISSING',name); continue
 pts=[o.matrix_world @ Vector(c) for c in o.bound_box]
 bounds=[(round(min(p[i] for p in pts),3),round(max(p[i] for p in pts),3)) for i in range(3)]
 print('OBJECT',name,'type',o.type,'dim',tuple(round(v,3) for v in o.dimensions),'loc',tuple(round(v,3) for v in o.location),'verts',len(o.data.vertices) if o.type=='MESH' else 0,'faces',len(o.data.polygons) if o.type=='MESH' else 0,'bounds',bounds)
