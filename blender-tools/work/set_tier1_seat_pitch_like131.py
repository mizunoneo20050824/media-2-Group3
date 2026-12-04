import bpy
import re
from collections import defaultdict
from mathutils import Vector

TARGET_BLOCKS = ('132', '133', '134', '128', '129', '130')
PITCH = 0.45
NAME_RE = re.compile(r'^(132|133|134|128|129|130)-(\d+)-(\d+)$')
by_block_row = defaultdict(list)

for obj in bpy.context.scene.objects:
    if obj.type != 'MESH':
        continue
    match = NAME_RE.fullmatch(obj.name)
    if match:
        block, row, number = match.groups()
        by_block_row[(block, int(row))].append((int(number), obj))

for block in TARGET_BLOCKS:
    count = sum(len(items) for (b, _), items in by_block_row.items() if b == block)
    if count != 572:
        raise RuntimeError(f'Block {block}: expected 572 seats, found {count}')

for (block, row), numbered_seats in by_block_row.items():
    numbered_seats.sort(key=lambda item: item[0])
    seats = [obj for _, obj in numbered_seats]
    expected = 22 if row <= 2 else 24
    if len(seats) != expected:
        raise RuntimeError(f'Block {block}, row {row}: expected {expected} seats, found {len(seats)}')

    center = sum((obj.location.copy() for obj in seats), Vector()) / len(seats)
    direction = seats[-1].location - seats[0].location
    direction.z = 0.0
    if direction.length < 1e-6:
        raise RuntimeError(f'Cannot determine row direction for {block}, row {row}')
    direction.normalize()  # Increasing seat numbers run right to left.
    for index, obj in enumerate(seats):
        obj.location = center + direction * ((index - (len(seats) - 1) / 2.0) * PITCH)

bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Set blocks', TARGET_BLOCKS, 'to 0.45 m center spacing like block 131; seat counts and colors preserved.')
