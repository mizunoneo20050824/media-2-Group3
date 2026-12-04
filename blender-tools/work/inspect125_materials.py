import bpy,collections
m=bpy.data.objects['Seats_Tier1_125'].data
print('MATERIALS',[(i,x.name if x else None) for i,x in enumerate(m.materials)])
for matid in range(len(m.materials)):
 ps=[p for p in m.polygons if p.material_index==matid]
 print('MAT',matid,'faces',len(ps),'meanZ',round(sum(p.center.z for p in ps)/len(ps),3) if ps else None,'normZ>',sum(p.normal.z>.9 for p in ps),'normZ<',sum(p.normal.z<-.9 for p in ps))
# z min values for each quad disconnected island
bins=collections.Counter(round(v.co.z,2) for v in m.vertices)
print('Z_BINS',sorted(bins.items(),key=lambda item:-item[1])[:50])
