import bpy
from mathutils import Vector

OBJECT_NAME = 'Wheelchair_Platforms_AllTiers'
OFFSET = 0.5
obj = bpy.data.objects.get(OBJECT_NAME)
if obj is None or obj.type != 'MESH':
    raise RuntimeError(f'{OBJECT_NAME} mesh was not found')

matrix = obj.matrix_world.copy()
inverse = matrix.inverted()
original = [matrix @ vertex.co for vertex in obj.data.vertices]
if not original:
    raise RuntimeError(f'{OBJECT_NAME} has no vertices')

for vertex, point in zip(obj.data.vertices, original):
    radial = Vector((point.x, point.y, 0.0))
    if radial.length < 1e-6:
        raise RuntimeError('A wheelchair platform vertex is at the arena center')
    moved = point + radial.normalized() * OFFSET
    vertex.co = inverse @ moved

obj.data.update()
for vertex, before in zip(obj.data.vertices, original):
    after = matrix @ vertex.co
    moved_radius = Vector((after.x, after.y, 0.0)).length
    old_radius = Vector((before.x, before.y, 0.0)).length
    if abs((moved_radius - old_radius) - OFFSET) > 1e-5 or abs(after.z - before.z) > 1e-6:
        raise RuntimeError('Platform adjustment did not preserve shape height and requested offset')

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print(f'Moved all platform geometry in {OBJECT_NAME} outward by {OFFSET:.2f} m; '
      'preserved each vertex height and left wheelchair seat objects in place.')
