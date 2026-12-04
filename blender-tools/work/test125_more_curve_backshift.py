import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
shell=bpy.data.objects['Stand_Tier1_Shell'];dg=bpy.context.evaluated_depsgraph_get();tree=BVHTree.FromObject(shell,dg,epsilon=0)
for factor in [2.0,2.5,3.0]:
 bad=[];gaps=[]
 for row in range(14,25):
  arr=sorted([o for o in bpy.data.objects if o.name.startswith(f'125-{row}-')],key=lambda o:o.location.x)
  p0,p1=arr[0].location.copy(),arr[-1].location.copy();u=(p1-p0).normalized();u.z=0;u.normalize();n=Vector((-u.y,u.x,0))
  rear=sum((Vector((__import__('math').cos(o.rotation_euler.z),__import__('math').sin(o.rotation_euler.z),0)) for o in arr),Vector())/len(arr);rear.normalize()
  pts=[]
  for o in arr:
   p=o.location.copy();t=(p-p0).dot(u);d=(p-(p0+u*t)).dot(n)
   pts.append(p0+u*t+n*d*factor+rear*.25)
  for o,q in zip(arr,pts):
   foot=o.location.z-o.dimensions.z/2;hit=tree.ray_cast(Vector((q.x,q.y,foot+15)),Vector((0,0,-1)),30)
   if hit[0] is None or abs(hit[0].z-foot)>.015:bad.append((o.name,round(hit[0].z-foot,3) if hit[0] else None))
  gaps.extend((pts[i+1]-pts[i]).length for i in range(len(pts)-1))
 print('factor',factor,'bad_tread',len(bad),bad[:6],'gap_range',round(min(gaps),4),round(max(gaps),4))
