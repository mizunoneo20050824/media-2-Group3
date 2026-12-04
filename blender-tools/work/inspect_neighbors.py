import bpy
from mathutils import Vector
for name in ['Seats_Tier1_129','Seats_Tier1_130','Seats_Tier1_132','Seats_Tier1_133']:
 o=bpy.data.objects.get(name)
 if not o: continue
 pts=[o.matrix_world @ Vector(corner) for corner in o.bound_box]
 print(name,'bounds',[(round(min(p[i] for p in pts),2),round(max(p[i] for p in pts),2)) for i in range(3)])
