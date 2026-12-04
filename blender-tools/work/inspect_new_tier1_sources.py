import bpy
from mathutils import Vector

for block in ('135','136','137','138','139','127','126','124','123'):
    obj = bpy.data.objects.get(f'Seats_Tier1_{block}')
    if obj is None:
        print('MISSING', block)
        continue
    points = [obj.matrix_world @ v.co for v in obj.data.vertices]
    zcounts = {}
    for p in points:
        z = round(p.z, 3)
        zcounts[z] = zcounts.get(z, 0) + 1
    levels = sorted(zcounts.items())
    base = min(p.z for p in points)
    print('BLOCK', block, 'verts', len(points), 'faces', len(obj.data.polygons),
          'bbox', tuple(round(min(p[i] for p in points), 3) for i in range(3)),
          tuple(round(max(p[i] for p in points), 3) for i in range(3)),
          'minz', round(base, 3), 'low levels', levels[:10], 'high levels', levels[-5:])
