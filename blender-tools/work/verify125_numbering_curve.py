import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
seats=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('125-')]
print('total',len(seats))
shell=bpy.data.objects['Stand_Tier1_Shell'];tree=BVHTree.FromObject(shell,bpy.context.evaluated_depsgraph_get(),epsilon=0)
for row in [1,13,14,24]:
 arr=sorted([o for o in seats if int(o.name.split('-')[1])==row],key=lambda o:o.location.x)
 gaps=[(b.location-a.location).length for a,b in zip(arr,arr[1:])]
 # midpoint departure from the endpoint chord, projected onto its perpendicular
 p0,p1=arr[0].location,arr[-1].location;u=(p1-p0).normalized();n=Vector((-u.y,u.x,0));mid=arr[len(arr)//2].location
 sag=(mid-(p0+p1)/2).dot(n)
 print('row',row,'count',len(arr),'left/right',arr[0].name,arr[-1].name,'pitch',round(min(gaps),4),round(max(gaps),4),'curve_mid_sag',round(sag,3),'rotation',round(math.degrees(arr[len(arr)//2].rotation_euler.z)%360,2))
 errs=[]
 for o in arr:
  foot=o.location.z-o.dimensions.z/2
  hit=tree.ray_cast(Vector((o.location.x,o.location.y,foot+15)),Vector((0,0,-1)),30)
  errs.append(abs(hit[0].z-foot) if hit[0] else 99)
 print('  max_tread_height_error',round(max(errs),5))
print('naming_error_rows',[r for r in range(1,25) if [int(o.name.split('-')[2]) for o in sorted((x for x in seats if int(x.name.split('-')[1])==r),key=lambda x:x.location.x)] != list(range(49-(12 if r<=5 else 13 if r<=11 else 14 if r<=13 else 28),49))])
