import bpy
from collections import Counter
from mathutils import Vector

for block in ('117','118','121','122','140','141','142','143','144','145','116','146','101','115'):
    obj = bpy.data.objects.get(f'Seats_Tier1_{block}')
    if obj is None:
        print('MISSING', block)
        continue
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    levels = Counter(round(p.z, 3) for p in pts)
    seat_names = [o.name for o in bpy.context.scene.objects
                  if o.type == 'MESH' and o.name.startswith(block + '-')]
    mats = Counter(p.material_index for p in obj.data.polygons)
    print('BLOCK', block, 'verts', len(pts), 'faces', len(obj.data.polygons),
          'zminmax', round(min(p.z for p in pts),3), round(max(p.z for p in pts),3),
          'zlevels', sorted(levels.items())[:8], '... high', sorted(levels.items())[-5:],
          'seatobjs', len(seat_names), 'materials', sorted(mats.items()),
          'collections', [c.name for c in obj.users_collection])

chair = bpy.data.objects.get('chair')
print('CHAIR', chair is not None, chair.type if chair else None,
      tuple(round(v,4) for v in chair.dimensions) if chair else None,
      tuple(round(v,4) for v in chair.scale) if chair else None,
      len(chair.data.vertices) if chair else None, len(chair.data.polygons) if chair else None)
