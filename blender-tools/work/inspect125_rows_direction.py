import bpy, math
from mathutils import Vector
for row in (1,5,11,13,14,24):
 obs=[o for o in bpy.data.objects if o.name.startswith(f'125-{row}-')]
 obs.sort(key=lambda o:int(o.name.split('-')[2]))
 print(row,'left',obs[0].name,tuple(round(x,3) for x in obs[0].location),'right',obs[-1].name,tuple(round(x,3) for x in obs[-1].location))
 if len(obs)>1:
  d=obs[-1].location-obs[0].location
  print(' axis right',tuple(round(x,4) for x in d.normalized()),'length',round(d.length,3))
