import bpy, math
from mathutils.bvhtree import BVHTree
seats=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('125-')]
print('seat_count',len(seats))
for nm in ['125-1-48','125-13-48','125-14-48','125-24-48']:
 o=bpy.data.objects[nm]; r=BVHTree.FromObject(bpy.data.objects['Tier1_Gates_1_to_5_and_108Players'],bpy.context.evaluated_depsgraph_get(),epsilon=0).find_nearest(o.location)
 print(nm,'location',tuple(round(v,3) for v in o.location),'rotation_deg',tuple(round(math.degrees(v),2) for v in o.rotation_euler),'gate_center_distance',round(r[3],3))
dg=bpy.context.evaluated_depsgraph_get()
for nm in ['Tier1_Gates_1_to_5_and_108Players','Seats_Tier1_124','Seats_Tier1_126','Stand_Aisle_and_Front_Handrails','Stand_Tier1_Shell']:
 other=bpy.data.objects[nm]; tree=BVHTree.FromObject(other,dg,epsilon=0); hits=[]
 for o in seats:
  if BVHTree.FromObject(o,dg,epsilon=0).overlap(tree):hits.append(o.name)
 print(nm,'overlaps',len(hits))
