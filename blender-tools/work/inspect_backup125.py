import bpy
for name in ['Seats_Tier1_125','chair']:
 o=bpy.data.objects.get(name); print(name, bool(o), 'vertices',len(o.data.vertices) if o and o.type=='MESH' else None, 'polys',len(o.data.polygons) if o and o.type=='MESH' else None)
print('seat objects',len([o for o in bpy.data.objects if o.name.startswith('125-')]))
