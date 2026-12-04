import bpy
for o in bpy.data.objects:
 if 'Tier1' in o.name or '125' in o.name or 'Seats_Tier' in o.name:
  print(o.name,o.type,'loc',tuple(round(v,2) for v in o.location),'dim',tuple(round(v,2) for v in o.dimensions),'verts',len(o.data.vertices) if o.type=='MESH' else 0)
