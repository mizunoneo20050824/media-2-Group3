import bpy
import math
import re
from collections import defaultdict
from mathutils import Vector

MOVE_DISTANCE = 1.5
PITCH = 0.45
ROW_RANGE = range(14, 25)
seat_re = re.compile(r'^(123|124|125|131)-(\d+)-(\d+)$')
groups = defaultdict(list)
for obj in bpy.context.scene.objects:
    if obj.type != 'MESH':
        continue
    match = seat_re.fullmatch(obj.name)
    if match:
        block, row, number = match.groups()
        groups[block].append((int(row), int(number), obj))

seats124 = [obj for _, _, obj in groups['124']]
seats123 = [obj for _, _, obj in groups['123']]
seats125 = [obj for _, _, obj in groups['125']]
if len(seats124) != 154 or len(seats123) != 322 or not seats125:
    raise RuntimeError(f'Unexpected seat counts: 124={len(seats124)}, 123={len(seats123)}, 125={len(seats125)}')

nearest124, nearest125 = min(
    ((a, b) for a in seats124 for b in seats125),
    key=lambda pair: (pair[0].location - pair[1].location).length_squared,
)
reference_yaw = nearest125.rotation_euler.z
row_axis = Vector((-math.sin(reference_yaw), math.cos(reference_yaw), 0.0)).normalized()

center124 = sum((obj.location.copy() for obj in seats124), Vector()) / len(seats124)
center123 = sum((obj.location.copy() for obj in seats123), Vector()) / len(seats123)
shift = center123 - center124
shift.z = 0.0
if shift.length < 1e-6:
    raise RuntimeError('Could not determine the direction from block 124 to block 123')
shift.normalize()
shift *= MOVE_DISTANCE

row_heights = {}
for row in ROW_RANGE:
    peers = [obj for peer_row, _, obj in groups['131'] if peer_row == row]
    if not peers:
        raise RuntimeError(f'Block 131 row {row} is missing')
    row_heights[row] = sum(obj.location.z for obj in peers) / len(peers)

by_row = defaultdict(list)
for row, number, obj in groups['124']:
    by_row[row].append((number, obj))

for row in ROW_RANGE:
    numbered = sorted(by_row[row], key=lambda item: item[0])
    if len(numbered) != 14 or [number for number, _ in numbered] != list(range(1, 15)):
        raise RuntimeError(f'Block 124 row {row} does not contain seats 1-14')
    row_center = sum((obj.location.copy() for _, obj in numbered), Vector()) / len(numbered)
    row_center += shift
    row_center.z = row_heights[row]
    for number, obj in numbered:
        obj.location = row_center + row_axis * ((number - 7.5) * PITCH)
        obj.rotation_mode = 'XYZ'
        obj.rotation_euler = (0.0, 0.0, reference_yaw)

bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print(f'Moved block 124 {MOVE_DISTANCE:.2f} m toward block 123; aligned equal-number columns '
      f'with {PITCH:.2f} m pitch; matched rows 14-24 to block 131 heights; '
      f'orientation copied from nearest pair {nearest124.name}/{nearest125.name} (yaw={reference_yaw:.4f}).')
