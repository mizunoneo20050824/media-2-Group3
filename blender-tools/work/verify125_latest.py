import bpy
from mathutils import Vector
for row in [1,13,14,24]:
 arr=sorted([o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith(f'125-{row}-')],key=lambda o:o.location.x)
 p0,p1=arr[0].location,arr[-1].location;u=(p1-p0).normalized();n=Vector((-u.y,u.x,0));mid=arr[len(arr)//2].location
 print(row,len(arr),arr[0].name,arr[-1].name,'mid_sag',round((mid-(p0+p1)/2).dot(n),3),'pitch',round((arr[1].location-arr[0].location).length,4))
