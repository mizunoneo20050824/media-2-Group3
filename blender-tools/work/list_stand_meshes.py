import bpy
for o in bpy.data.objects:
 if o.name.startswith('Stand_') or 'Aisle' in o.name or 'Tier1' in o.name and o.name not in ['Seats_Tier1_SHELL']:
  if o.type=='MESH': print(o.name,'verts',len(o.data.vertices),'polys',len(o.data.polygons),'bounds',[(round(min((o.matrix_world@v.co)[i] for v in o.data.vertices),1),round(max((o.matrix_world@v.co)[i] for v in o.data.vertices),1)) for i in range(3)])
