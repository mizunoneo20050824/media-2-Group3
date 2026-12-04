import bpy, math, re
from mathutils import Vector
names=['132','130','129','133','128','134']
for block in names:
 o=bpy.data.objects.get('Seats_Tier1_'+block)
 print('BLOCK',block,'exists',bool(o),'type',o.type if o else None,'verts',len(o.data.vertices) if o and o.type=='MESH' else None,'polys',len(o.data.polygons) if o and o.type=='MESH' else None,'dims',tuple(round(v,3) for v in o.dimensions) if o else None)
 if o:
  print(' bounds',[(round(min((o.matrix_world@v.co)[i] for v in o.data.vertices),3),round(max((o.matrix_world@v.co)[i] for v in o.data.vertices),3)) for i in range(3)])
  zs=sorted(set(round(v.co.z,3) for v in o.data.vertices));print(' z_sample',zs[:8],zs[-5:])
for b in ['131','132','130','129','133','128','134']:
 seats=[o for o in bpy.data.objects if re.fullmatch(rf'{b}-\d+-\d+',o.name)]
 print('INDIV',b,len(seats))
 if seats:
  for row in [1,2,3,24]:
   r=sorted([o for o in seats if int(o.name.split('-')[1])==row],key=lambda o:int(o.name.split('-')[2]))
   if r: print(' row',row,'n',len(r),'name ends',r[0].name,r[-1].name,'loc endpoints',tuple(round(x,3) for x in r[0].location),tuple(round(x,3) for x in r[-1].location),'rot',tuple(round(math.degrees(v),2) for v in r[0].rotation_euler))
chair=bpy.data.objects.get('chair');print('CHAIR',bool(chair),tuple(chair.dimensions) if chair else None, tuple(round(math.degrees(v),2) for v in chair.rotation_euler) if chair else None)
