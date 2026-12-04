import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
obj=bpy.data.objects['Tier1_Gates_1_to_5_and_108Players']
dg=bpy.context.evaluated_depsgraph_get(); tree=BVHTree.FromObject(obj,dg,epsilon=0.0)
for name in ['125-1-37','125-5-37','125-11-36','125-13-35','125-14-25','125-24-25']:
 seat=bpy.data.objects[name]
 p=seat.location
 result=tree.find_nearest(p)
 print(name,'seat',tuple(round(v,3) for v in p),'near',tuple(round(v,3) for v in result[0]) if result[0] else None,'dist',round(result[3],3) if result[3] is not None else None,'face',result[2])
