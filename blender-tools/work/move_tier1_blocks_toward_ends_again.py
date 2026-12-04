import bpy
import re
from collections import defaultdict
from mathutils import Vector

GROUPS = {
    '132': ('Seats_Tier1_135', 0.5),
    '133': ('Seats_Tier1_135', 1.0),
    '134': ('Seats_Tier1_135', 1.5),
    '130': ('Seats_Tier1_127', 0.5),
    '129': ('Seats_Tier1_127', 1.0),
    '128': ('Seats_Tier1_127', 1.5),
}
NAME_RE = re.compile(r'^(132|133|134|130|129|128)-(\d+)-(\d+)$')
by_block = defaultdict(list)
for obj in bpy.context.scene.objects:
    if obj.type == 'MESH':
        match = NAME_RE.fullmatch(obj.name)
        if match:
            by_block[match.group(1)].append(obj)

def bbox_center(obj):
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return sum(corners, Vector()) / len(corners)

for block, (target_name, distance) in GROUPS.items():
    seats = by_block[block]
    if len(seats) != 572:
        raise RuntimeError(f'Block {block}: expected 572 seats, found {len(seats)}')
    target = bpy.data.objects.get(target_name)
    if target is None:
        raise RuntimeError(f'Missing directional reference {target_name}')
    center = sum((obj.location.copy() for obj in seats), Vector()) / len(seats)
    direction = bbox_center(target) - center
    direction.z = 0.0
    if direction.length < 1e-6:
        raise RuntimeError(f'Cannot determine movement direction for block {block}')
    direction.normalize()
    delta = direction * distance
    delta.z = 0.0
    for seat in seats:
        seat.location += delta
    print(f'Block {block} toward {target_name}: additional {distance:.2f} m, '
          f'delta=({delta.x:.3f}, {delta.y:.3f}, 0.000) m')

bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Moved 6 blocks toward the track ends; seat count, spacing, and row heights preserved; block 131 unchanged.')
