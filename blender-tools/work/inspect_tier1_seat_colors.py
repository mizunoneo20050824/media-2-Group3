import bpy, re
from collections import Counter

blocks = ('131', '134', '132', '133', '130', '129', '128')
for block in blocks:
    seats = [o for o in bpy.context.scene.objects if o.type == 'MESH'
             and re.fullmatch(rf'{block}-\d+-\d+', o.name)]
    dominant = Counter()
    for obj in seats:
        counts = Counter(poly.material_index for poly in obj.data.polygons)
        dominant[counts.most_common(1)[0][0] if counts else -1] += 1
    print('BLOCK', block, 'seats', len(seats), 'dominant material slots', dict(dominant))

for i, mat in enumerate(bpy.data.materials):
    if i < 12:
        print('MATERIAL', i, mat.name, 'diffuse', tuple(round(v, 3) for v in mat.diffuse_color))

for name in ('chair', '131-1-191', '134-1-281', '132-1-221'):
    obj = bpy.data.objects.get(name)
    if obj:
        print('OBJECT_MATERIALS', name, [(m.name if m else None,
              tuple(round(v, 3) for v in m.diffuse_color) if m else None)
              for m in obj.data.materials])
        print('POLY_MATERIAL_COUNTS', name, dict(Counter(p.material_index for p in obj.data.polygons)))
