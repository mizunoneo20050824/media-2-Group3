import bpy,collections
for b in ['132','130','129','133','128','134']:
 o=bpy.data.objects[f'Seats_Tier1_{b}'];m=o.data
 print(b,'mats',[x.name if x else None for x in m.materials],'poly_mats',collections.Counter(p.material_index for p in m.polygons))
c=bpy.data.objects['chair'];print('chair mats',[x.name if x else None for x in c.data.materials],'poly_mats',collections.Counter(p.material_index for p in c.data.polygons))
