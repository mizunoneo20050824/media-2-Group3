import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

shell=bpy.data.objects['Stand_Tier1_Shell']; mesh=shell.data; mw=shell.matrix_world
verts=[mw@v.co for v in mesh.vertices]; faces=[list(p.vertices) for p in mesh.polygons]
tree=BVHTree.FromPolygons(verts,faces,all_triangles=False,epsilon=0.0)
for row in (14,15,18,21,24):
 target=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith(f'125-{row}-')]
 target_z=sum(o.location.z for o in target)/len(target)
 print('ROW',row,'target_z',round(target_z,4))
 for n in (1,3,7,14):
  obj=bpy.data.objects.get(f'124-{row}-{n}')
  if not obj:continue
  p=obj.location.copy(); hit=tree.ray_cast(Vector((p.x,p.y,target_z+15)),Vector((0,0,-1)),30)
  print(' seat',n,'xy',tuple(round(x,3) for x in p),'seat_z',round(p.z,4),'floor',round(hit[0].z,4) if hit[0] else None)
