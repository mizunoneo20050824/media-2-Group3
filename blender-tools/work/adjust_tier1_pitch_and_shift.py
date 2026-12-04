import bpy
import re
from collections import defaultdict
from mathutils import Vector

PITCH = 0.45
SHIFT_X = {
    '132': -1.0,
    '133': -1.0,
    '134': -1.0,
    '130': 1.0,
    '129': 1.0,
    '128': 1.0,
}
BLOCKS = ('132', '133', '134', '130', '129', '128')
NAME_RE = re.compile(r'^(132|133|134|130|129|128)-(\d+)-(\d+)$')

seats_by_block_row = defaultdict(list)
for obj in bpy.context.scene.objects:
    if obj.type != 'MESH':
        continue
    match = NAME_RE.fullmatch(obj.name)
    if match:
        block, row, number = match.groups()
        seats_by_block_row[(block, int(row))].append((int(number), obj))

for block in BLOCKS:
    block_seats = [obj for (b, _), row_seats in seats_by_block_row.items() if b == block
                   for _, obj in row_seats]
    if len(block_seats) != 572:
        raise RuntimeError(f'Block {block}: expected 572 independent seats, found {len(block_seats)}')

for (block, row), numbered_seats in seats_by_block_row.items():
    numbered_seats.sort(key=lambda item: item[0])
    objects = [obj for _, obj in numbered_seats]
    if len(objects) != (22 if row <= 2 else 24):
        raise RuntimeError(f'Block {block}, row {row}: unexpected count {len(objects)}')

    # Preserve each row's center and direction while restoring 0.45 m pitch.
    center = sum((obj.location.copy() for obj in objects), Vector()) / len(objects)
    direction = objects[-1].location - objects[0].location
    direction.z = 0.0
    if direction.length < 1e-6:
        raise RuntimeError(f'Block {block}, row {row}: could not determine seat-row direction')
    direction.normalize()  # IDs increase from right to left.
    for index, obj in enumerate(objects):
        obj.location = center + direction * ((index - (len(objects) - 1) / 2.0) * PITCH)

for block, delta_x in SHIFT_X.items():
    for (seat_block, _), numbered_seats in seats_by_block_row.items():
        if seat_block == block:
            for _, obj in numbered_seats:
                obj.location.x += delta_x

bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Restored 0.45 m pitch in blocks', list(BLOCKS),
      '; seat counts kept at 572 each; world X shifts (m)=', SHIFT_X,
      '; block 131 position left unchanged.')
