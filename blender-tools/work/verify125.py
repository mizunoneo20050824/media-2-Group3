import bpy,collections
seats=[o for o in bpy.context.scene.objects if o.name.startswith('125-')]
rows=collections.Counter(int(o.name.split('-')[1]) for o in seats)
expected={**{i:12 for i in range(1,6)},**{i:13 for i in range(6,12)},**{i:14 for i in range(12,14)},**{i:24 for i in range(14,25)}}
assert len(seats)==430 and dict(rows)==expected,(len(seats),dict(rows))
for row in range(1,25):
 group=sorted([o for o in seats if int(o.name.split('-')[1])==row],key=lambda o:-int(o.name.split('-')[2]))
 gaps=[(group[i+1].location-group[i].location).length for i in range(len(group)-1)]
 assert all(abs(g-.45)<1e-5 for g in gaps),(row,gaps)
assert all(len(o.data.vertices)==64 and len(o.data.polygons)==32 for o in seats)
assert bpy.data.objects.get('Seats_Tier1_125') is None
print('SEATS',len(seats),'ROW_COUNTS',dict(sorted(rows.items())))
print('NAME_CHECK',[(n,bpy.data.objects.get(n) is not None) for n in ['125-1-48','125-1-37','125-6-48','125-6-36','125-12-48','125-12-35','125-13-35','125-14-48','125-24-25']])
print('SHAPE_DIMS',set(tuple(round(v,5) for v in o.dimensions) for o in seats))
print('SOURCE_EXISTS',bpy.data.objects.get('Seats_Tier1_125') is not None)
