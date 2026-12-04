import bpy,collections
ss=[o for o in bpy.context.scene.objects if o.name.startswith('131-')]
for row in range(1,25):
 group=sorted([o for o in ss if int(o.name.split('-')[1])==row],key=lambda o:int(o.name.split('-')[2]))
 gaps=[group[i+1].location.y-group[i].location.y for i in range(len(group)-1)]
 if any(abs(g-0.45)>1e-6 for g in gaps): raise RuntimeError(f'Unequal spacing in row {row}: {gaps}')
print('COUNT',len(ss),'ROWS',collections.Counter(int(o.name.split('-')[1]) for o in ss))
print('SPACING',sorted(set(round(group[i+1].location.y-group[i].location.y,6) for row in range(1,25) for group in [sorted([o for o in ss if int(o.name.split('-')[1])==row],key=lambda o:int(o.name.split('-')[2]))] for i in range(len(group)-1))))
print('COMMON_MESH_DIMS',set(tuple(round(x,5) for x in o.dimensions) for o in ss))
print('Y_EXTENT',(min(o.location.y-min(v.co.y for v in o.data.vertices) for o in ss),max(o.location.y+max(v.co.y for v in o.data.vertices) for o in ss)))
print('NEIGHBOR_BOUNDS',[(n,tuple(round(min((bpy.data.objects[n].matrix_world @ __import__('mathutils').Vector(c)).y for c in bpy.data.objects[n].bound_box),3) for _ in [0]),tuple(round(max((bpy.data.objects[n].matrix_world @ __import__('mathutils').Vector(c)).y for c in bpy.data.objects[n].bound_box),3) for _ in [0])) for n in ['Seats_Tier1_130','Seats_Tier1_132']])
