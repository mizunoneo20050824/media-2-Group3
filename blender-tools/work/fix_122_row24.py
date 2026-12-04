import bpy
import re
from mathutils import Vector
from mathutils.bvhtree import BVHTree

BLOCK = '122'
ROW = 24
PITCH = 0.45
FLOOR_Z = 9.3798

def get_row(row_number):
    result = []
    pattern = re.compile(rf'{BLOCK}-{row_number}-(\d+)')
    for obj in bpy.context.scene.objects:
        match = pattern.fullmatch(obj.name)
        if obj.type == 'MESH' and match:
            result.append((int(match.group(1)), obj))
    return sorted(result)

row22 = get_row(22)
row23 = get_row(23)
row24 = get_row(24)
if tuple(len(row) for row in (row22, row23, row24)) != (28, 28, 28):
    raise RuntimeError(f'Expected 28 seats in rows 22–24; got {[len(row) for row in (row22, row23, row24)]}')
if [n for n, _ in row24] != list(range(171, 199)):
    raise RuntimeError('Row 24 seat names do not match 122-24-171 through 122-24-198')

def row_center(row):
    points = [obj.matrix_world.translation.copy() for _, obj in row]
    return sum(points, Vector()) / len(points)

center22 = row_center(row22)
center23 = row_center(row23)
center24 = center23 + (center23 - center22)
axis = (row23[-1][1].matrix_world.translation - row23[0][1].matrix_world.translation)
axis.z = 0.0
axis.normalize()  # increasing seat numbers run from right to left

shell = bpy.data.objects.get('Stand_Tier1_Shell')
if shell is None or shell.type != 'MESH':
    raise RuntimeError('Stand_Tier1_Shell is missing')
vertices = [shell.matrix_world @ vertex.co for vertex in shell.data.vertices]
faces = [list(poly.vertices) for poly in shell.data.polygons]
tree = BVHTree.FromPolygons(vertices, faces, all_triangles=False, epsilon=0.0)

targets = []
for index, (number, seat) in enumerate(row24):
    lateral = (index - (len(row24) - 1) / 2.0) * PITCH
    point = center24 + axis * lateral
    hit = tree.ray_cast(Vector((point.x, point.y, 100.0)), Vector((0.0, 0.0, -1.0)), 200.0)[0]
    if hit is None or abs(hit.z - FLOOR_Z) > 0.02:
        raise RuntimeError(f'Proposed position for {seat.name} is not over the row-24 tread: {hit.z if hit else None}')
    reference = row23[index][1]
    targets.append((seat, point, reference.rotation_euler.copy()))

bpy.context.view_layer.update()
for seat, point, rotation in targets:
    current_min_z = min((seat.matrix_world @ vertex.co).z for vertex in seat.data.vertices)
    seat.location.x = point.x
    seat.location.y = point.y
    seat.rotation_mode = 'XYZ'
    seat.rotation_euler = rotation
    seat.location.z += FLOOR_Z - current_min_z

bpy.context.view_layer.update()
for seat, _, _ in targets:
    minimum = min((seat.matrix_world @ vertex.co).z for vertex in seat.data.vertices)
    if abs(minimum - FLOOR_Z) > 0.002:
        raise RuntimeError(f'{seat.name} failed row-24 floor contact: {minimum:.4f}')

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print(f'Fixed {len(targets)} seats in block 122 row 24: aligned behind row 23, '
      f'0.45 m pitch, row-24 floor z={FLOOR_Z:.4f}; block position preserved.')
