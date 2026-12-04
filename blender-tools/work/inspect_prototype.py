import bpy
from mathutils import Vector
o=bpy.data.objects['chair']; b=o.bound_box
print('PROTO',tuple(o.dimensions),len(o.data.vertices),len(o.data.polygons),'bounds_local',[(round(min(p[i] for p in b),4),round(max(p[i] for p in b),4)) for i in range(3)],'mesh_center',tuple(round(v,4) for v in sum((v.co for v in o.data.vertices),Vector())/len(o.data.vertices)),'poly_mats',sorted(set(p.material_index for p in o.data.polygons)))
ss=[x for x in bpy.context.scene.objects if x.name.startswith('131-')]
print('SEAT_BOUNDS',[(x.name,tuple(round(v,3) for v in x.dimensions),tuple(round(v,3) for v in x.location),tuple(round(v,3) for v in sum((v.co for v in x.data.vertices),Vector())/len(x.data.vertices))) for x in ss[:16]])
print('COLLECTIONS',[(c.name,len(c.objects)) for c in bpy.data.collections])
