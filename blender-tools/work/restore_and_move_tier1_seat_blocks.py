import bpy
import re
from collections import defaultdict
from mathutils import Vector

TARGET_FILE = bpy.data.filepath
PREVIOUS_STATE = TARGET_FILE + '.codex-backup-20261130-151836'
if bpy.data.filepath != TARGET_FILE:
    raise RuntimeError('Could not capture the runner target file path')

# Restore the exact state from before the previous 1 m left/right shifts.
bpy.ops.wm.open_mainfile(filepath=PREVIOUS_STATE)

GROUPS = {
    '132': ('Seats_Tier1_135', 0.5),
    '133': ('Seats_Tier1_135', 1.0),
    '134': ('Seats_Tier1_135', 1.5),
    '130': ('Seats_Tier1_127', 0.5),
    '129': ('Seats_Tier1_127', 1.0),
    '128': ('Seats_Tier1_127', 1.5),
}
NAME_RE = re.compile(r'^(132|133|134|130|129|128)-(\d+)-(\d+)$')
seats_by_block = defaultdict(list)
for obj in bpy.context.scene.objects:
    if obj.type == 'MESH':
        match = NAME_RE.fullmatch(obj.name)
        if match:
            seats_by_block[match.group(1)].append(obj)

def bbox_center(obj):
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return sum(corners, Vector()) / len(corners)

for block, (target_name, distance) in GROUPS.items():
    seats = seats_by_block[block]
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
    print(f'Moved block {block} toward {target_name}: distance={distance:.2f} m, '
          f'delta=({delta.x:.3f}, {delta.y:.3f}, 0.000) m')

bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=TARGET_FILE)
print('Restored the previous seat layout, moved 6 blocks with row heights and counts preserved; block 131 unchanged.')
