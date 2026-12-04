import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
seats=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('125-')]
print('total',len(seats))
for row in [1,13,14,24]:
 arr=[o for o in seats if int(o.name.split('-')[1])==row]
 arr.sort(key=lambda o:o.location.x)
 print('row',row,'count',len(arr),'left/right names',arr[0].name,arr[-1].name,'pitch',round((arr[1].location-arr[0].location).length,4),'angle',round(math.degrees(arr[0].rotation_euler.z)%360,2))
# Verify every row name follows top-view left-to-right x order.
errors=[]
for row in range(1,25):
 arr=sorted((o for o in seats if int(o.name.split('-')[1])==row),key=lambda o:o.location.x)
 want=(12 if row<=5 else 13 if row<=11 else 14 if row<=13 else 28)
 if len(arr)!=want or [int(o.name.split('-')[2]) for o in arr]!=list(range(48,48-want,-1)):errors.append(row)
print('naming_errors',errors)
dg=bpy.context.evaluated_depsgraph_get()
for nm in ['Seats_Tier1_124','Seats_Tier1_126','Tier1_Gates_1_to_5_and_108Players','Stand_Aisle_and_Front_Handrails','Stand_Tier1_Shell']:
 other=bpy.data.objects.get(nm)
 if not other:continue
 tree=BVHTree.FromObject(other,dg,epsilon=.0001); hits=[]
 for o in seats:
  if BVHTree.FromObject(o,dg,epsilon=.0001).overlap(tree):hits.append(o.name)
 print(nm,'overlaps',len(hits),hits[:3])
