import bpy,collections,re
ss=[o for o in bpy.context.scene.objects if re.fullmatch(r'131-\d+-\d+',o.name)]
counts=collections.Counter()
for o in ss:
 c=collections.Counter(p.material_index for p in o.data.polygons if p.material_index!=0)
 counts[c.most_common(1)[0][0] if c else -1]+=1
print('DOMINANT_MATERIALS',counts)
for o in ss[:24]:print(o.name,collections.Counter(p.material_index for p in o.data.polygons))
