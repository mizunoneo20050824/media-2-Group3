import bpy
import re
from mathutils import Vector
from mathutils.bvhtree import BVHTree

depsgraph=bpy.context.evaluated_depsgraph_get()
refs={}
for name in ('Tier1_Gates_1_to_5_and_108Players','Stand_Aisle_and_Front_Handrails'):
 o=bpy.data.objects.get(name)
 refs[name]=(o,BVHTree.FromObject(o,depsgraph,epsilon=0.0))
block136=[o for o in bpy.context.scene.objects if o.type=='MESH' and re.fullmatch(r'136-\d+-\d+',o.name)]
c136=sum((o.location for o in block136),Vector())/len(block136)
print('136_CENTER',tuple(round(x,3) for x in c136))
for row in range(1,14):
 ss=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith(f'137-{row}-')]
 ss.sort(key=lambda o:int(o.name.split('-')[2]))
 left=ss[-1]
 toward=(c136-sum((o.location for o in ss),Vector())/len(ss));toward.z=0;toward.normalize()
 print('ROW',row,'left',left.name,tuple(round(x,3) for x in left.location),'dir136',tuple(round(x,3) for x in toward))
 for name,(obj,tree) in refs.items():
  local=obj.matrix_world.inverted()@left.location
  hit=tree.find_nearest(local)
  if hit[0] is not None:
   world=obj.matrix_world@hit[0]
   delta=world-left.location;delta.z=0
   print('  NEAR',name,'d',round((world-left.location).length,3),'xy',tuple(round(x,3) for x in world),'dir',tuple(round(x,3) for x in delta.normalized()) if delta.length else None)
