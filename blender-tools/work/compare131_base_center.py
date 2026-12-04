import bpy,math
from mathutils import Vector
obj=bpy.data.objects['Seats_Tier1_131'];m=obj.data;base=min(v.co.z for v in m.vertices)
for r in [0,1,2,23]:
 pts=[v.co for v in m.vertices if abs(v.co.z-(base+r*.345))<=.006]
 center=Vector(tuple(sum(p[i] for p in pts)/len(pts) for i in range(3)))
 arr=[o for o in bpy.data.objects if o.name.startswith(f'131-{r+1}-')]
 cur=sum((o.location for o in arr),Vector())/len(arr)
 print('row',r+1,'pts',len(pts),'basecenter',tuple(round(v,3) for v in center),'seatcenter',tuple(round(v,3) for v in cur),'delta',tuple(round(v,3) for v in cur-center))
