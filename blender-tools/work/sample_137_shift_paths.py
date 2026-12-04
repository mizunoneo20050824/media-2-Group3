import bpy, re
from mathutils import Vector
from mathutils.bvhtree import BVHTree

depsgraph=bpy.context.evaluated_depsgraph_get()
gate=bpy.data.objects['Tier1_Gates_1_to_5_and_108Players']
tree=BVHTree.FromObject(gate,depsgraph,epsilon=0.0); inv=gate.matrix_world.inverted()
block136=[o for o in bpy.context.scene.objects if o.type=='MESH' and re.fullmatch(r'136-\d+-\d+',o.name)]
c136=sum((o.location for o in block136),Vector())/len(block136)
for row in range(1,14):
 seats=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith(f'137-{row}-')]
 seats.sort(key=lambda o:int(o.name.split('-')[2])); left=seats[-1]
 center=sum((o.location for o in seats),Vector())/len(seats)
 d=c136-center; d.z=0; d.normalize()
 values=[]
 for t in (0,0.5,1,2,3,4):
  p=left.location+d*t
  hit=tree.find_nearest(inv@p)
  values.append(round(hit[3],2) if hit[0] else None)
 print(row,left.name,tuple(round(v,2) for v in d),values)
