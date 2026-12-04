import bpy, math
from mathutils import Vector
for name in ['125-1-37','125-13-35','125-14-25','125-24-25','chair','Tier1_Gates_1_to_5_and_108Players','Stand_Aisle_and_Front_Handrails','Stand_Tier1_Shell']:
 o=bpy.data.objects.get(name)
 if not o:
  print('MISSING',name);continue
 pts=[o.matrix_world @ Vector(c) for c in o.bound_box]
 bounds=[(round(min(p[a] for p in pts),3),round(max(p[a] for p in pts),3)) for a in range(3)]
 print(name,'loc',tuple(round(v,3) for v in o.location),'rot',tuple(round(math.degrees(v),2) for v in o.rotation_euler),'dim',tuple(round(v,3) for v in o.dimensions),'bounds',bounds,'verts',len(o.data.vertices) if o.type=='MESH' else None)
