import bpy, math
from collections import Counter
from mathutils import Vector
seats=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('125-')]
print('count',len(seats),'prototype',bpy.data.objects['chair'].name)
for row in [1,13,14,15,24]:
 arr=[o for o in seats if int(o.name.split('-')[1])==row]
 print('row',row,'n',len(arr),'xorder',[(o.name,tuple(round(v,2) for v in o.location)) for o in sorted(arr,key=lambda o:o.location.x)[:2]+sorted(arr,key=lambda o:o.location.x)[-2:]])
 print('rotation',tuple(round(math.degrees(v),2) for v in arr[0].rotation_euler))
 if len(arr)>1:
  v=(max(arr,key=lambda o:o.location.x).location-min(arr,key=lambda o:o.location.x).location).normalized()
  print('x+direction',tuple(round(x,4) for x in v),'center',tuple(round(x,3) for x in sum((o.location for o in arr),Vector())/len(arr)))
