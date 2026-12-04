import bpy
from mathutils import Vector
seats=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith('124-14-')]
c=sum((o.location for o in seats),Vector())/len(seats)
print('ROW14_CENTER_EXACT',tuple(c))
