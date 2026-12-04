import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
obj=bpy.data.objects['Tier1_Gates_1_to_5_and_108Players']; dg=bpy.context.evaluated_depsgraph_get(); tree=BVHTree.FromObject(obj,dg,epsilon=0)
for name in ['125-1-48','125-5-48','125-11-48','125-13-48','125-13-37','125-14-48','125-24-48']:
 o=bpy.data.objects[name]; r=tree.find_nearest(o.location)
 print(name,'loc',tuple(round(v,3) for v in o.location),'gate',tuple(round(v,3) for v in r[0]),'dist',round(r[3],3))
