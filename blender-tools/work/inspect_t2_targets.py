import bpy
bpy.ops.import_scene.gltf(filepath=r't2.glb')
for name in ['131-1-191','131-1-192','131-24-191','131-24-214']:
 o=bpy.data.objects.get(name)
 print(name,'FOUND',bool(o),'type',o.type if o else None,'location',tuple(round(v,4) for v in o.location) if o else None,'matrix_translation',tuple(round(v,4) for v in o.matrix_world.translation) if o else None,'dimensions',tuple(round(v,4) for v in o.dimensions) if o else None,'parent',o.parent.name if o and o.parent else None)
print('BLOCK_OBJECT_EXISTS',bpy.data.objects.get('Seats_Tier1_131') is not None)
