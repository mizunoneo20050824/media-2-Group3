import bpy,collections
ss=[o for o in bpy.context.scene.objects if o.name.startswith('131-')]
proto=bpy.data.objects['chair']
print('COUNT',len(ss))
print('NAMES', [o.name for o in ss[:5]])
print('UNIQUE_DIMS',set(tuple(round(x,5) for x in o.dimensions) for o in ss))
print('PROTO_DIMS',tuple(round(x,5) for x in proto.dimensions))
print('MESH_COUNTS',set((len(o.data.vertices),len(o.data.polygons)) for o in ss))
print('ROWS',dict(sorted(collections.Counter(int(o.name.split('-')[1]) for o in ss).items())))
print('ORIGIN_SAMPLE',[(o.name,tuple(round(v,3) for v in o.location)) for o in ss[:5]])
print('COLORS',collections.Counter(next((p.material_index for p in o.data.polygons if p.material_index!=0),-1) for o in ss))
