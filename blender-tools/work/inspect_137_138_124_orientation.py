import bpy,re
from mathutils import Vector

for name in ('Stand_Tier1_Shell','Stand_Aisle_and_Front_Handrails','Tier1_Gates_1_to_5_and_108Players'):
 o=bpy.data.objects.get(name)
 if o:
  p=[o.matrix_world@Vector(c) for c in o.bound_box]
  print('OBJ',name,'bounds',[(round(min(v[i] for v in p),2),round(max(v[i] for v in p),2)) for i in range(3)])

for block,rows in [('131',[14,15,24]),('136',[1,5,13,14,24]),('137',[1,5,13,14,24]),('138',[14,18,24]),('124',[14,18,24])]:
 for row in rows:
  ss=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith(f'{block}-{row}-')]
  ss.sort(key=lambda o:int(o.name.split('-')[2]))
  if not ss:continue
  a,b=ss[0],ss[-1]
  center=sum((o.location for o in ss),Vector())/len(ss)
  print('ROW',block,row,'n',len(ss),'first',a.name,tuple(round(x,3) for x in a.location),'last',b.name,tuple(round(x,3) for x in b.location),'center',tuple(round(x,3) for x in center),'yaw',round(a.rotation_euler.z,3),round(b.rotation_euler.z,3))
