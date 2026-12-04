import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
shell=bpy.data.objects['Stand_Tier1_Shell']; dg=bpy.context.evaluated_depsgraph_get(); tree=BVHTree.FromObject(shell,dg,epsilon=0)
for row in [1,8,13,14,18,24]:
 arr=sorted([o for o in bpy.data.objects if o.name.startswith(f'125-{row}-')],key=lambda o:o.location.x)
 print('ROW',row)
 for idx in [0,len(arr)//4,len(arr)//2,3*len(arr)//4,len(arr)-1]:
  o=arr[idx]; p=o.location; hit=tree.ray_cast(Vector((p.x,p.y,20)),Vector((0,0,-1)),30)
  print(o.name,'xy',tuple(round(v,2) for v in p.xy),'base',round(p.z-.4118,3),'hit',tuple(round(v,3) for v in hit[0]) if hit[0] else None,'dist',round(hit[3],3) if hit[3] is not None else None)
