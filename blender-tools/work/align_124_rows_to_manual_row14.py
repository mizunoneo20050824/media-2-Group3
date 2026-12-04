import bpy
import math
from collections import defaultdict
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROWS = range(15, 25)
SEATS_PER_ROW = 14
HALF_SEAT_HEIGHT = 0.8236 / 2.0
BASE_ROW14_CENTER = Vector((48.01696014404297, -76.30696868896484, 0.0))

by_row = defaultdict(dict)
for obj in bpy.context.scene.objects:
    if obj.type != 'MESH' or not obj.name.startswith('124-'):
        continue
    parts = obj.name.split('-')
    if len(parts) == 3 and parts[1].isdigit() and parts[2].isdigit():
        by_row[int(parts[1])][int(parts[2])] = obj

if len(by_row[14]) != SEATS_PER_ROW or set(by_row[14]) != set(range(1, 15)):
    raise RuntimeError('Block 124 row 14 must contain seats 1-14')
reference_center = sum((obj.location.copy() for obj in by_row[14].values()), Vector()) / SEATS_PER_ROW
column_offsets = {
    number: Vector((obj.location.x - reference_center.x, obj.location.y - reference_center.y, 0.0))
    for number, obj in by_row[14].items()
}

# Carry the hand-moved row-14 shift into the remaining rows while preserving
# their row-to-row tread progression.
manual_shift = reference_center - BASE_ROW14_CENTER
manual_shift.z = 0.0

shell = bpy.data.objects.get('Stand_Tier1_Shell')
if shell is None or shell.type != 'MESH':
    raise RuntimeError('Stand_Tier1_Shell is missing')
shell_mesh = shell.data
shell_matrix = shell.matrix_world
shell_tree = BVHTree.FromPolygons(
    [shell_matrix @ vertex.co for vertex in shell_mesh.vertices],
    [list(poly.vertices) for poly in shell_mesh.polygons],
    all_triangles=False,
    epsilon=0.0,
)

row_floor_z = {}
for row in range(14, 25):
    reference_seats = [obj for obj in bpy.context.scene.objects
                       if obj.type == 'MESH' and obj.name.startswith(f'125-{row}-')]
    if not reference_seats:
        raise RuntimeError(f'Missing block 125 row {row} height reference')
    row_floor_z[row] = (sum(obj.location.z for obj in reference_seats) / len(reference_seats)) - HALF_SEAT_HEIGHT

pending = []
for row in ROWS:
    if len(by_row[row]) != SEATS_PER_ROW or set(by_row[row]) != set(range(1, 15)):
        raise RuntimeError(f'Block 124 row {row} must contain seats 1-14')
    current_center = sum((obj.location.copy() for obj in by_row[row].values()), Vector()) / SEATS_PER_ROW
    target_center = current_center + manual_shift
    target_center.z = row_floor_z[row] + HALF_SEAT_HEIGHT
    positions = {}
    for number, obj in by_row[row].items():
        position = target_center + column_offsets[number]
        hit = shell_tree.ray_cast(Vector((position.x, position.y, row_floor_z[row] + 15.0)),
                                  Vector((0.0, 0.0, -1.0)), 30.0)
        if hit[0] is None or abs(hit[0].z - row_floor_z[row]) > 0.04:
            raise RuntimeError(f'{obj.name} would miss its matching tread at the row-14 column: {hit[0]}')
        positions[number] = Vector((position.x, position.y, hit[0].z + HALF_SEAT_HEIGHT))

    ordered = [positions[number] for number in range(1, 15)]
    for index, number in enumerate(range(1, 15)):
        before = ordered[max(0, index - 1)]
        after = ordered[min(SEATS_PER_ROW - 1, index + 1)]
        tangent = after - before
        tangent.z = 0.0
        if tangent.length < 1e-6:
            raise RuntimeError(f'Could not derive row tangent for block 124 row {row}, seat {number}')
        tangent.normalize()
        yaw = math.atan2(tangent.y, tangent.x) - math.pi / 2.0
        inward = Vector((-positions[number].x, -positions[number].y, 0.0)).normalized()
        front = Vector((-math.cos(yaw), -math.sin(yaw), 0.0))
        if front.dot(inward) < 0.0:
            yaw += math.pi
        pending.append((by_row[row][number], positions[number], yaw))

for obj, position, yaw in pending:
    obj.location = position
    obj.rotation_mode = 'XYZ'
    obj.rotation_euler = (0.0, 0.0, yaw)

bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Aligned block 124 rows 15-24 to the manually positioned row 14 columns; '
      'matched each tread height to block 125 and oriented each chair along its row toward the court. '
      'Row 14 was left as the reference.')
