import bpy, math
from mathutils.bvhtree import BVHTree
row=sorted([o for o in bpy.data.objects if o.name.startswith('125-1-')],key=lambda o:o.location.x)
for o in row:o.rotation_euler.z+=math.pi
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
for a,b in zip(row,row[1:]):
 ta=BVHTree.FromObject(a,dg,epsilon=0); tb=BVHTree.FromObject(b,dg,epsilon=0)
 print(a.name,b.name,'center_distance',round((a.location-b.location).length,5),'dims',tuple(round(v,4) for v in a.dimensions),'hits0',len(ta.overlap(tb)),'hits_eps',len(BVHTree.FromObject(a,dg,epsilon=.0001).overlap(BVHTree.FromObject(b,dg,epsilon=.0001))))
