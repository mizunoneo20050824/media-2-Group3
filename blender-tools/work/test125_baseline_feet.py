import bpy, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
shell=bpy.data.objects['Stand_Tier1_Shell'];dg=bpy.context.evaluated_depsgraph_get();tree=BVHTree.FromObject(shell,dg,epsilon=0)
amp=1.0;back=0.0;missing=[];maxerr=0;worst=None
for row in range(14,25):
 arr=sorted([o for o in bpy.data.objects if o.name.startswith(f'125-{row}-')],key=lambda o:o.location.x)
 p0,p1=arr[0].location.copy(),arr[-1].location.copy();u=(p1-p0).normalized();u.z=0;u.normalize();n=Vector((-u.y,u.x,0))
 rear=sum((Vector((math.cos(o.rotation_euler.z),math.sin(o.rotation_euler.z),0)) for o in arr),Vector())/len(arr);rear.normalize(); qs=[]
 for o in arr:
  p=o.location.copy();t=(p-p0).dot(u);d=(p-(p0+u*t)).dot(n);qs.append(p0+u*t+n*d*amp+rear*back)
 for i,(o,q) in enumerate(zip(arr,qs)):
  tangent=(qs[min(i+1,len(qs)-1)]-qs[max(i-1,0)]).normalized();theta=math.atan2(tangent.y,tangent.x)-math.pi/2
  rot=Matrix.Rotation(theta,3,'Z');low=min(v.co.z for v in o.data.vertices);bottom=[v.co for v in o.data.vertices if v.co.z<=low+1e-5]
  for v in bottom:
   w=q+rot@Vector((v.x*o.scale.x,v.y*o.scale.y,v.z*o.scale.z));hit=tree.ray_cast(Vector((w.x,w.y,w.z+15)),Vector((0,0,-1)),30)
   if not hit[0] or abs(hit[0].z-w.z)>.015:missing.append((o.name,tuple(round(x,3) for x in w),tuple(round(x,3) for x in hit[0]) if hit[0] else None))
print('bottom_support_samples_failed',len(missing),missing[:5])
