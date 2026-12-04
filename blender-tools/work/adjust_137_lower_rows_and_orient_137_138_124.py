import bpy
import math
import re
from collections import defaultdict
from mathutils import Vector

PITCH = 0.45
MOVE_137_TOWARD_136 = 1.0
GROUP_RE = re.compile(r'^(137|138|124)-(\d+)-(\d+)$')
by_block_row = defaultdict(list)
for obj in bpy.context.scene.objects:
    if obj.type != 'MESH':
        continue
    match = GROUP_RE.fullmatch(obj.name)
    if match:
        block, row, number = match.groups()
        by_block_row[(block, int(row))].append((int(number), obj))

# Shift rows 1-13 of block 137 as one group toward the center of block 136.
front13 = [obj for (block, row), seats in by_block_row.items() if block == '137' and row <= 13
           for _, obj in seats]
block136 = [obj for obj in bpy.context.scene.objects
            if obj.type == 'MESH' and re.fullmatch(r'136-\d+-\d+', obj.name)]
if len(front13) != sum((12 if row <= 5 else 13 if row <= 11 else 14) for row in range(1, 14)):
    raise RuntimeError(f'Block 137 rows 1-13 have an unexpected seat count: {len(front13)}')
if not block136:
    raise RuntimeError('Could not find block 136 seats to set the movement direction')
front_center = sum((obj.location.copy() for obj in front13), Vector()) / len(front13)
neighbor_center = sum((obj.location.copy() for obj in block136), Vector()) / len(block136)
shift = neighbor_center - front_center
shift.z = 0.0
if shift.length < 1e-6:
    raise RuntimeError('Could not determine the direction from block 137 to block 136')
shift.normalize()
shift *= MOVE_137_TOWARD_136
for obj in front13:
    obj.location += shift

# Align each chair's local Y axis with the local row tangent. Choose the
# tangent sign that leaves the chair's local -X front facing the court center.
# This uses block 131's orientation (row tangent along local +Y, front along -X).
for (block, row), numbered_seats in by_block_row.items():
    if block == '137' and not 1 <= row <= 24:
        continue
    if block in ('138', '124') and not 14 <= row <= 24:
        continue
    numbered_seats.sort(key=lambda item: item[0])
    seats = [obj for _, obj in numbered_seats]
    for index, obj in enumerate(seats):
        before = seats[max(0, index - 1)].location
        after = seats[min(len(seats) - 1, index + 1)].location
        tangent = after - before
        tangent.z = 0.0
        if tangent.length < 1e-6:
            raise RuntimeError(f'Could not determine row tangent for {obj.name}')
        tangent.normalize()
        yaw = math.atan2(tangent.y, tangent.x) - math.pi / 2.0
        front = Vector((-math.cos(yaw), -math.sin(yaw), 0.0))
        inward = Vector((-obj.location.x, -obj.location.y, 0.0)).normalized()
        if front.dot(inward) < 0.0:
            yaw += math.pi
        obj.rotation_mode = 'XYZ'
        obj.rotation_euler = (0.0, 0.0, yaw)

bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Moved block 137 rows 1-13 toward block 136 by', round(MOVE_137_TOWARD_136, 2),
      'm, delta=', tuple(round(v, 3) for v in shift),
      '; aligned 137 rows 1-24 and 138/124 rows 14-24 to row tangents facing the court; heights and seat spacing unchanged.')
